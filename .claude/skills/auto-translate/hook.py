#!/usr/bin/env python3
"""
Auto-translate hook for Claude Code.
Supports multiple translation providers: anthropic, openai, gemini, deepl, google, baidu.
"""

import sys
import json
import os
import urllib.request
import urllib.error
import urllib.parse
import re
import hashlib
import random

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SKILL_DIR, "config.json")
LOG_PATH = "/tmp/auto-translate.log"


def log(msg):
    with open(LOG_PATH, "a") as f:
        f.write(msg + "\n")


def load_config():
    try:
        with open(CONFIG_PATH) as f:
            return json.load(f)
    except Exception as e:
        log(f"[ERROR] Failed to load config: {e}")
        return {"enabled": False}


def get_api_key(config, provider):
    """Get API key: config file first, then environment variable."""
    key_from_config = config.get("providers", {}).get(provider, {}).get("api_key", "")
    if key_from_config:
        return key_from_config
    env_map = {
        "anthropic": "ANTHROPIC_API_KEY",
        "openai": "OPENAI_API_KEY",
        "gemini": "GEMINI_API_KEY",
        "deepl": "DEEPL_API_KEY",
        "google": "GOOGLE_TRANSLATE_API_KEY",
    }
    return os.environ.get(env_map.get(provider, ""), "")


def get_timeout(config, provider):
    """Request timeout in seconds: per-provider first, then global, then default.

    Slow models (e.g. Gemini Pro) can be given a longer per-provider timeout
    in config without affecting the others.
    """
    provider_cfg = config.get("providers", {}).get(provider, {})
    if provider_cfg.get("timeout") is not None:
        return provider_cfg["timeout"]
    if config.get("timeout") is not None:
        return config["timeout"]
    return 15


def translation_system_prompt(source_lang, target_lang):
    return (
        f"You are a translator for software developers. "
        f"Translate from {source_lang} to {target_lang} using precise technical terminology. "
        f"Return ONLY the translated text, no explanations."
    )


# Providers backed by a general-purpose LLM. These support both translation
# and plain-language simplification via free-form instruction prompts.
LLM_PROVIDERS = ("anthropic", "openai", "gemini")

DEFAULT_MODELS = {
    "anthropic": "claude-haiku-4-5-20251001",
    "openai": "gpt-4o-mini",
    "gemini": "gemini-3.5-flash-lite",
}


def llm_instruct(instruction, text, config, provider):
    """Run a single instruction + text prompt against an LLM provider.

    Shared by translation and plain-language simplification so both features
    honor the same model, API key, and timeout configuration.
    """
    api_key = get_api_key(config, provider)
    if not api_key:
        return None, f"No {provider} API key configured"

    provider_cfg = config.get("providers", {}).get(provider, {})
    model = provider_cfg.get("model", DEFAULT_MODELS.get(provider, ""))
    timeout = get_timeout(config, provider)

    if provider == "anthropic":
        payload = {
            "model": model,
            "max_tokens": 2048,
            "messages": [
                {"role": "user", "content": f"{instruction}\n\n{text}"}
            ],
        }
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps(payload).encode(),
            headers={
                "x-api-key": api_key,
                "content-type": "application/json",
                "anthropic-version": "2023-06-01",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                result = json.loads(resp.read())
                return result["content"][0]["text"].strip(), None
        except Exception as e:
            return None, str(e)

    if provider == "openai":
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": instruction},
                {"role": "user", "content": text},
            ],
            "max_tokens": 2048,
        }
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(payload).encode(),
            headers={
                "Authorization": f"Bearer {api_key}",
                "content-type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                result = json.loads(resp.read())
                return result["choices"][0]["message"]["content"].strip(), None
        except Exception as e:
            return None, str(e)

    if provider == "gemini":
        payload = {
            "contents": [
                {"parts": [{"text": f"{instruction}\n\n{text}"}]}
            ],
        }
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            data=json.dumps(payload).encode(),
            headers={
                "x-goog-api-key": api_key,
                "content-type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                result = json.loads(resp.read())
                parts = result["candidates"][0]["content"]["parts"]
                text_out = "".join(p.get("text", "") for p in parts).strip()
                if not text_out:
                    return None, "Gemini returned an empty response"
                return text_out, None
        except urllib.error.HTTPError as e:
            try:
                detail = json.loads(e.read()).get("error", {}).get("message", "")
            except Exception:
                detail = ""
            return None, f"{e}: {detail}" if detail else str(e)
        except Exception as e:
            return None, str(e)

    return None, f"Provider {provider} does not support instruction prompts"


def translate_anthropic(text, source_lang, target_lang, config):
    return llm_instruct(
        translation_system_prompt(source_lang, target_lang), text, config, "anthropic"
    )


def translate_openai(text, source_lang, target_lang, config):
    return llm_instruct(
        translation_system_prompt(source_lang, target_lang), text, config, "openai"
    )


def translate_gemini(text, source_lang, target_lang, config):
    return llm_instruct(
        translation_system_prompt(source_lang, target_lang), text, config, "gemini"
    )


def translate_deepl(text, source_lang, target_lang, config):
    api_key = get_api_key(config, "deepl")
    if not api_key:
        return None, "No DeepL API key configured"

    if "Georgian" in (source_lang, target_lang):
        return None, "DeepL does not support Georgian; use anthropic, openai, or google"

    # DeepL language code mapping
    lang_code_map = {
        "Chinese": "ZH",
        "English": "EN-US",
        "Japanese": "JA",
        "Korean": "KO",
        "French": "FR",
        "German": "DE",
        "Spanish": "ES",
        "Italian": "IT",
        "Portuguese": "PT-BR",
        "Russian": "RU",
    }
    source_code = lang_code_map.get(source_lang, source_lang.upper()[:2])
    target_code = lang_code_map.get(target_lang, target_lang.upper()[:2])

    # Use free tier URL if key ends with :fx, else paid tier
    base_url = (
        "https://api-free.deepl.com/v2/translate"
        if api_key.endswith(":fx")
        else "https://api.deepl.com/v2/translate"
    )
    payload = urllib.parse.urlencode(
        {"text": text, "source_lang": source_code, "target_lang": target_code}
    ).encode()
    req = urllib.request.Request(
        base_url,
        data=payload,
        headers={
            "Authorization": f"DeepL-Auth-Key {api_key}",
            "content-type": "application/x-www-form-urlencoded",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=get_timeout(config, "deepl")) as resp:
            result = json.loads(resp.read())
            return result["translations"][0]["text"].strip(), None
    except Exception as e:
        return None, str(e)


def translate_google(text, source_lang, target_lang, config):
    api_key = get_api_key(config, "google")
    if not api_key:
        return None, "No Google API key configured"

    lang_code_map = {
        "Chinese": "zh",
        "English": "en",
        "Japanese": "ja",
        "Korean": "ko",
        "French": "fr",
        "German": "de",
        "Spanish": "es",
        "Italian": "it",
        "Portuguese": "pt",
        "Russian": "ru",
        "Georgian": "ka",
    }
    source_code = lang_code_map.get(source_lang, source_lang.lower()[:2])
    target_code = lang_code_map.get(target_lang, target_lang.lower()[:2])

    params = urllib.parse.urlencode(
        {"q": text, "source": source_code, "target": target_code, "key": api_key, "format": "text"}
    )
    url = f"https://translation.googleapis.com/language/translate/v2?{params}"
    req = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(req, timeout=get_timeout(config, "google")) as resp:
            result = json.loads(resp.read())
            return result["data"]["translations"][0]["translatedText"].strip(), None
    except Exception as e:
        return None, str(e)


def translate_baidu(text, source_lang, target_lang, config):
    baidu_cfg = config.get("providers", {}).get("baidu", {})
    app_id = baidu_cfg.get("app_id", "") or os.environ.get("BAIDU_TRANSLATE_APP_ID", "")
    secret_key = baidu_cfg.get("secret_key", "") or os.environ.get("BAIDU_TRANSLATE_SECRET_KEY", "")

    if not app_id or not secret_key:
        return None, "No Baidu app_id or secret_key configured"

    if "Georgian" in (source_lang, target_lang):
        return None, "Baidu does not support Georgian; use anthropic, openai, or google"

    lang_map = {
        "Chinese": "zh", "English": "en", "Japanese": "jp",
        "Korean": "kor", "French": "fra", "German": "de",
        "Spanish": "spa", "Italian": "it", "Portuguese": "pt", "Russian": "ru",
    }
    source_code = lang_map.get(source_lang, "zh")
    target_code = lang_map.get(target_lang, "en")

    salt = str(random.randint(1, 65536))
    # Sign formula: MD5(appid + q + salt + secret_key), q is raw text (not URL-encoded)
    sign = hashlib.md5((app_id + text + salt + secret_key).encode("utf-8")).hexdigest()

    # Use POST to avoid URL encoding issues with non-ASCII text
    payload = urllib.parse.urlencode({
        "q": text, "from": source_code, "to": target_code,
        "appid": app_id, "salt": salt, "sign": sign,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://fanyi-api.baidu.com/api/trans/vip/translate",
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=get_timeout(config, "baidu")) as resp:
            result = json.loads(resp.read())
            if "error_code" in result:
                return None, f"Baidu error {result['error_code']}: {result.get('error_msg', '')}"
            return result["trans_result"][0]["dst"].strip(), None
    except Exception as e:
        return None, str(e)


PROVIDERS = {
    "anthropic": translate_anthropic,
    "openai": translate_openai,
    "gemini": translate_gemini,
    "deepl": translate_deepl,
    "google": translate_google,
    "baidu": translate_baidu,
}


def translate(text, source_lang, target_lang, config):
    provider = config.get("provider", "anthropic")
    fn = PROVIDERS.get(provider)
    if not fn:
        return None, f"Unknown provider: {provider}"
    log(f"[HOOK] Using provider: {provider}")
    result, error = fn(text, source_lang, target_lang, config)
    if error:
        log(f"[HOOK] Provider error ({provider}): {error}")
    return result, error


TRANSLATION_MARKER = "===TRANSLATION==="
PLAIN_MARKER = "===PLAIN==="


def translate_with_plain(text, source_lang, target_lang, config):
    """Return (translation, plain_language_version, error) in a single request.

    Asking for both sections in one call matters: two sequential calls double
    the latency, which overruns the MessageDisplay hook timeout on slow models
    like Gemini Pro, killing the hook before it can print anything.

    plain is None for providers that are not LLM-backed (deepl, google, baidu),
    or if the response came back without the expected marker.
    """
    provider = config.get("provider", "anthropic")
    if provider not in LLM_PROVIDERS:
        translated, error = translate(text, source_lang, target_lang, config)
        return translated, None, error

    instruction = (
        f"You are helping a {target_lang}-speaking software developer read a "
        f"message written in {source_lang}. Output exactly two sections, "
        f"separated by the exact marker lines shown, and nothing else:\n"
        f"{TRANSLATION_MARKER}\n"
        f"A faithful, precise translation of the message into {target_lang}, "
        f"using correct technical terminology. Keep code, commands, file names, "
        f"and identifiers unchanged.\n"
        f"{PLAIN_MARKER}\n"
        f"A short, clear explanation of the same message in plain {target_lang} "
        f"that a non-technical reader can easily understand. Avoid jargon, but "
        f"still keep code, commands, and file names unchanged."
    )
    raw, error = llm_instruct(instruction, text, config, provider)
    if error:
        log(f"[HOOK] Combined translate error ({provider}): {error}")
        return None, None, error

    body = raw.split(TRANSLATION_MARKER, 1)[-1]
    if PLAIN_MARKER in body:
        translated, plain = body.split(PLAIN_MARKER, 1)
        return translated.strip(), plain.strip() or None, None

    log("[HOOK] Combined response missing plain-language marker")
    return body.strip(), None, None


def contains_cjk(text):
    return bool(re.search(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]", text))


def contains_georgian(text):
    # Mkhedruli + Asomtavruli (U+10A0-U+10FF), Mtavruli (U+1C90-U+1CBF),
    # Nuskhuri / Georgian Supplement (U+2D00-U+2D2F)
    return bool(re.search(r"[\u10a0-\u10ff\u1c90-\u1cbf\u2d00-\u2d2f]", text))


def needs_translation(text, ai_lang_code):
    """Check if text contains non-Latin script that needs translation."""
    has_cjk = contains_cjk(text)
    has_cyrillic = bool(re.search(r"[\u0400-\u04ff]", text))
    has_arabic = bool(re.search(r"[\u0600-\u06ff]", text))
    has_georgian = contains_georgian(text)
    non_latin = has_cjk or has_cyrillic or has_arabic or has_georgian

    if ai_lang_code == "en":
        ascii_letters = sum(1 for c in text if c.isascii() and c.isalpha())
        total_letters = sum(1 for c in text if c.isalpha())
        already_english = total_letters > 0 and ascii_letters / total_letters > 0.8
        return non_latin and not already_english

    return non_latin


def main():
    try:
        raw = sys.stdin.read()
        hook_input = json.loads(raw)
    except Exception as e:
        log(f"[ERROR] Failed to parse stdin: {e}")
        sys.exit(0)

    log(f"[HOOK] Triggered. prompt={repr(hook_input.get('prompt', ''))[:80]}")

    config = load_config()

    if not config.get("enabled", True):
        log("[HOOK] Disabled, skipping.")
        sys.exit(0)

    user_message = hook_input.get("prompt", "")
    if not user_message or not user_message.strip():
        sys.exit(0)

    user_lang = config.get("user_language", "Chinese")
    ai_lang = config.get("ai_language", "English")
    ai_lang_code = config.get("ai_language_code", "en")
    # "native": model responds in user_lang (default).
    # "bilingual": model responds in ai_lang; the MessageDisplay hook appends
    # a user_lang translation below the response.
    display_mode = config.get("display_mode", "native")

    if display_mode == "bilingual":
        language_instruction = (
            f"[Language setting: Please always respond in {ai_lang}. "
            f"Your response will be translated to {user_lang} automatically.]"
        )
    else:
        language_instruction = f"[Language setting: Please always respond in {user_lang}.]"

    if not needs_translation(user_message, ai_lang_code):
        log("[HOOK] No translation needed.")
        output = {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": language_instruction,
            }
        }
        print(json.dumps(output))
        sys.exit(0)

    translated, error = translate(user_message, user_lang, ai_lang, config)

    if translated:
        log(f"[HOOK] Translation succeeded: {repr(translated[:60])}")
        provider = config.get("provider", "anthropic")
        if display_mode == "bilingual":
            output = {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": (
                        f"[Auto-translate ({provider}): {user_lang}→{ai_lang}]\n"
                        f"{ai_lang} translation of user's message:\n---\n{translated}\n---\n"
                        f"Instructions:\n"
                        f"1. Process the {ai_lang} translation above as the actual request.\n"
                        f"2. Respond fully in {ai_lang}. Your response will be "
                        f"translated to {user_lang} automatically."
                    ),
                }
            }
        else:
            preview = translated[:80] + ("..." if len(translated) > 80 else "")
            output = {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": (
                        f"[Auto-translate ({provider}): {user_lang}→{ai_lang}]\n"
                        f"English translation of user's message:\n---\n{translated}\n---\n"
                        f"Instructions:\n"
                        f"1. Process the English translation above as the actual request.\n"
                        f"2. Start your response with: `> 🌐 Translated: {preview}`\n"
                        f"3. Then respond fully in {user_lang}."
                    ),
                }
            }
    else:
        log(f"[HOOK] All translation failed, falling back to language instruction.")
        fallback = (
            language_instruction
            if display_mode == "bilingual"
            else f"[Language setting: Please respond in {user_lang}.]"
        )
        output = {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": fallback,
            }
        }

    print(json.dumps(output))


if __name__ == "__main__":
    main()
