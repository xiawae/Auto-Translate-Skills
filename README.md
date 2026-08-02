# Auto-Translate Skill for Claude Code

[English] | [中文](README.zh.md)

A Claude Code skill that automatically translates your native language input into English for Claude to process, then instructs Claude to respond in your language — so you can use Claude Code entirely in your native language.

## How it works

```
You type (e.g. Chinese) ──→ [Hook] translates to English ──→ Claude processes
                                                                      │
You read (Chinese)       ←── Claude responds in your language ←───────┘
```

The translation happens via a `UserPromptSubmit` hook before Claude sees your message. Claude then responds in your configured language automatically.

### Bilingual display mode

With `/auto-translate mode bilingual`, Claude instead responds in English (usually higher quality), and a `MessageDisplay` hook translates the finished response back into your language, showing **both** below each other:

```
You type (e.g. Georgian) ──→ [Hook] translates to English ──→ Claude processes
                                                                      │
You read English + Georgian ←── [Hook] appends translation ←── Claude responds in English
```

The back-translation is display-only: the session transcript and Claude's own context keep the English original. Switch back with `/auto-translate mode native`.

## Requirements

- [Claude Code](https://claude.ai/code) installed
- An API key from one of the supported translation providers (see below)
- Python 3 (pre-installed on macOS/Linux)

## Installation

```bash
git clone https://github.com/your-username/Trans-Sklls.git
cd Trans-Sklls
chmod +x install.sh
./install.sh
```

Then **restart Claude Code**.

## Get an API Key

Choose one provider and get a key:

| Provider | Free Tier | Sign Up |
|----------|-----------|---------|
| **Baidu** | 1M chars/month | https://fanyi-api.baidu.com → 通用翻译API |
| **DeepL** | 500,000 chars/month | https://www.deepl.com/pro (select "DeepL API Free") |
| **Gemini** | Free tier available | https://aistudio.google.com/apikey |
| **Google** | $300 free credit | https://console.cloud.google.com → Enable "Cloud Translation API" |
| **OpenAI** | Pay-as-you-go | https://platform.openai.com/api-keys |
| **Anthropic** | Pay-as-you-go | https://console.anthropic.com/settings/keys |

> **Recommended:** Baidu (best for Chinese, 1M chars/month free) or DeepL Free (best for European languages).

## Configuration

Run these commands inside Claude Code after installation:

### 1. Set your API key

```
/auto-translate key baidu    <AppID> <SecretKey>  ← Baidu needs two values
/auto-translate key deepl    your-key-here:fx     ← DeepL Free keys end with :fx
/auto-translate key anthropic sk-ant-xxxxxxxx
/auto-translate key openai   sk-xxxxxxxx
/auto-translate key gemini   AIzaxxxxxxxx     ← Gemini API key from Google AI Studio
/auto-translate key google   AIzaxxxxxxxx
```

### 2. Switch provider (if needed)

```
/auto-translate provider deepl
```

### 3. Change languages (default: Chinese → English)

```
/auto-translate lang Japanese English
/auto-translate lang Georgian English
/auto-translate lang French   English
```

### 4. Display mode (default: native)

```
/auto-translate mode bilingual   ← English response + translation below it
/auto-translate mode native      ← Claude responds directly in your language
```

### 5. View current settings

```
/auto-translate
```

### Enable / Disable

```
/auto-translate on
/auto-translate off
```

## Supported Languages

| Script Type | Languages | Auto-detection |
|-------------|-----------|----------------|
| CJK | Chinese, Japanese, Korean | ✓ Supported |
| Cyrillic | Russian, Ukrainian, etc. | ✓ Supported |
| Arabic | Arabic, Persian, etc. | ✓ Supported |
| Georgian | Georgian | ✓ Supported |
| Latin | French, German, Spanish, Italian, Portuguese, etc. | ✗ Not supported |

> **Note:** Latin-script languages (French, German, Spanish, etc.) share the same alphabet as English, so the hook cannot automatically detect them. Users of these languages can communicate with Claude in English directly.

> **Georgian:** DeepL and Baidu do not support Georgian. Use `gemini`, `anthropic`, `openai`, or `google` as the provider (`/auto-translate provider gemini`).

## Troubleshooting

**Translation has no visible effect**
→ Check the debug log: `cat /tmp/auto-translate.log`
→ Verify your API key is set: `/auto-translate`

**Hook not triggering**
→ Restart Claude Code after installation
→ Verify hook is in settings: `cat ~/.claude/settings.json`

**API key not working**
→ DeepL Free keys must end with `:fx`
→ Google keys must have "Cloud Translation API" enabled in your project
→ Gemini keys come from Google AI Studio (https://aistudio.google.com/apikey), not the Cloud Console
→ Try setting the key via environment variable instead: `export ANTHROPIC_API_KEY=...` in `~/.zshrc`

**Want to reset everything**
```bash
./uninstall.sh
./install.sh
```

## Uninstall

```bash
./uninstall.sh
```

## File Structure

```
Trans-Sklls/
├── README.md                               # This file (English)
├── README.zh.md                            # Chinese documentation
├── install.sh                              # One-command setup
├── uninstall.sh                            # Clean removal
├── .gitignore                              # Excludes config.json (API keys)
└── .claude/
    └── skills/
        └── auto-translate/
            ├── SKILL.md                    # /auto-translate command definition
            ├── hook.py                     # Input translation hook (UserPromptSubmit)
            ├── display_hook.py             # Bilingual response translation (MessageDisplay)
            └── config.example.json         # Config template
```

> `config.json` (containing your API keys) is created locally during install and is gitignored — it will never be committed.
