---
name: auto-translate
description: Manage auto-translation settings for Claude Code. Configure translation provider, API keys, and languages. Use /auto-translate to view status or manage settings.
argument-hint: [status|on|off|provider|key|lang|mode]
disable-model-invocation: true
allowed-tools: Read Write
---

You are managing the auto-translate skill. Config file: ${CLAUDE_SKILL_DIR}/config.json

Always read the config file first before responding.

---

## Commands

### `/auto-translate` or `/auto-translate status`
Show a formatted status table:
- Enabled: yes/no
- Current provider (with a ✓ mark)
- User language → AI language
- Display mode: `native` or `bilingual`
- For each provider: show name, note, and whether API key is configured (show ✓ or ✗, never show the actual key)

Example output:
```
Auto-Translate Status
─────────────────────────────────────
Enabled:   ✓ yes
Languages: Chinese → English
Mode:      native
Provider:  anthropic ✓ (active)

Providers:
  ✓ anthropic  [key: ✓]  Claude Haiku, fast and accurate
  ✗ openai     [key: ✗]  OpenAI GPT-4o Mini, cost-effective
  ✗ gemini     [key: ✗]  Gemini Flash-Lite, fast and low-cost
  ✗ deepl      [key: ✗]  DeepL, best for European languages
  ✗ google     [key: ✗]  Google Cloud Translation
```

---

### `/auto-translate on` / `/auto-translate off`
Set `enabled` to true/false. Save and confirm.

---

### `/auto-translate provider`
List all available providers with their status (current, key configured or not).

### `/auto-translate provider <name>`
Switch active provider. Valid names: `anthropic`, `openai`, `gemini`, `deepl`, `google`, `baidu`
- Update `"provider"` field in config
- Warn if that provider has no API key configured
- Save and confirm

---

### `/auto-translate key <provider> <api-key>`
Set the API key for a specific provider.
- `$0` = provider name (e.g. `anthropic`)
- `$1` = the API key value
- Update `providers.<provider>.api_key` in config
- Save the file
- Confirm: "✓ API key set for [provider]" (do NOT echo the key back)

**Special case — Baidu** (requires two fields, not one):
`/auto-translate key baidu <app_id> <secret_key>`
- `$0` = `baidu`
- `$1` = AppID (the numeric app ID from Baidu console)
- `$2` = Secret Key
- Update `providers.baidu.app_id` and `providers.baidu.secret_key` in config
- Save the file
- Confirm: "✓ Baidu AppID and Secret Key set" (do NOT echo the values back)

### `/auto-translate key <provider>`
Show whether a key is configured for that provider (✓/✗), never reveal the actual value.
For baidu, show whether both `app_id` and `secret_key` are set.

---

### `/auto-translate lang`
Show current language settings.

### `/auto-translate lang <user-lang> <ai-lang>`
Update language settings.
- `$0` = user language (e.g. `Chinese`, `Japanese`, `French`)
- `$1` = AI processing language (e.g. `English`)
- Also infer and update language codes:
  Chinese→zh, English→en, Japanese→ja, Korean→ko,
  French→fr, German→de, Spanish→es, Italian→it,
  Portuguese→pt, Russian→ru, Georgian→ka
- Save and confirm
- If the user language is Georgian, warn when the active provider is
  `deepl` or `baidu` (neither supports Georgian; recommend `gemini`,
  `anthropic`, `openai`, or `google`)

---

### `/auto-translate mode`
Show the current display mode.

### `/auto-translate mode <native|bilingual>`
Update the `display_mode` field in config.
- `native`: Claude responds directly in the user language (default)
- `bilingual`: Claude responds in the AI language (English); the MessageDisplay
  hook then appends a translation in the user language below the response,
  so both languages are shown. When the active provider is an LLM
  (`anthropic`, `openai`, `gemini`), it also appends a plain-language
  ("simplified") version below the direct translation so the response is
  easier to understand
- Save and confirm

---

### `/auto-translate model <provider> <model>`
Update the model used by a provider (applies to anthropic, openai, and gemini only).
- `$0` = provider name
- `$1` = model name (e.g. `claude-haiku-4-5-20251001`, `gpt-4o-mini`, `gemini-3.1-pro-preview`)
- Save and confirm

---

### `/auto-translate timeout <seconds>` / `/auto-translate timeout <provider> <seconds>`
Set the request timeout (in seconds) used for translation API calls.
- With one argument: update the top-level `"timeout"` (applies to all providers
  unless overridden).
- With two arguments: update `providers.<provider>.timeout` (overrides the
  global value for that provider only).
- Resolution order per request: `providers.<provider>.timeout` → top-level
  `timeout` → built-in default (15s).
- Larger/slower models such as `gemini-3.1-pro-preview` benefit from a higher value
  (e.g. 120). Save and confirm.

---

## Config file format reference

```json
{
  "enabled": true,
  "user_language": "Chinese",
  "ai_language": "English",
  "user_language_code": "zh",
  "ai_language_code": "en",
  "display_mode": "native",
  "provider": "anthropic",
  "timeout": 15,
  "providers": {
    "anthropic": { "api_key": "", "model": "claude-haiku-4-5-20251001", "note": "..." },
    "openai":    { "api_key": "", "model": "gpt-4o-mini", "note": "..." },
    "gemini":    { "api_key": "", "model": "gemini-3.1-pro-preview", "timeout": 120, "note": "..." },
    "deepl":     { "api_key": "", "note": "..." },
    "google":    { "api_key": "", "note": "..." },
    "baidu":     { "app_id": "", "secret_key": "", "note": "..." }
  }
}
```

- `timeout` (optional): request timeout in seconds. May be set at the top level
  (applies to all providers) and/or per provider under
  `providers.<provider>.timeout` (overrides the global value). Defaults to 15s
  if unset.

Always pretty-print JSON with 2-space indentation when writing the config file.
