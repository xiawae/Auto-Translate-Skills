#!/bin/bash
# Auto-Translate Skill Installer for Claude Code
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="$SCRIPT_DIR/.claude/skills/auto-translate"
SKILL_DEST="$HOME/.claude/skills/auto-translate"
SETTINGS="$HOME/.claude/settings.json"

echo "=== Auto-Translate Skill Installer ==="
echo ""

# 1. Create ~/.claude/skills/ if needed
mkdir -p "$HOME/.claude/skills"

# 2. Symlink project skill directory to ~/.claude/skills/
if [ -L "$SKILL_DEST" ]; then
    rm "$SKILL_DEST"
    echo "✓ Removed old symlink"
elif [ -d "$SKILL_DEST" ]; then
    echo "⚠ Found existing skill directory at $SKILL_DEST"
    echo "  Backing up to ${SKILL_DEST}.bak"
    mv "$SKILL_DEST" "${SKILL_DEST}.bak"
fi
ln -s "$SKILL_SRC" "$SKILL_DEST"
echo "✓ Linked: ~/.claude/skills/auto-translate → $SKILL_SRC"

# 3. Create personal config.json from example (if not exists)
CONFIG="$SKILL_SRC/config.json"
if [ ! -f "$CONFIG" ]; then
    cp "$SKILL_SRC/config.example.json" "$CONFIG"
    echo "✓ Created config.json from template"
else
    echo "✓ config.json already exists (skipped)"
fi

# 4. Register hooks in ~/.claude/settings.json
HOOK_CMD="python3 $SKILL_DEST/hook.py"
DISPLAY_HOOK_CMD="python3 $SKILL_DEST/display_hook.py"
QUESTION_HOOK_CMD="python3 $SKILL_DEST/question_hook.py"

python3 - <<EOF
import json, os, sys

settings_path = os.path.expanduser("$SETTINGS")

# Load existing settings
if os.path.exists(settings_path):
    with open(settings_path) as f:
        settings = json.load(f)
else:
    settings = {}

hooks = settings.setdefault("hooks", {})

def register(event, entry, cmd):
    existing = hooks.setdefault(event, [])
    already_registered = any(
        any(h.get("command") == cmd for h in e.get("hooks", []))
        for e in existing
    )
    if not already_registered:
        existing.append(entry)
        print(f"✓ {event} hook registered in settings.json")
    else:
        print(f"✓ {event} hook already registered (skipped)")

# UserPromptSubmit: translate user input
register("UserPromptSubmit", {
    "matcher": "",
    "hooks": [{"type": "command", "command": "$HOOK_CMD"}]
}, "$HOOK_CMD")

# MessageDisplay: bilingual back-translation of responses.
# Default timeout for this event is 10s; translation API calls need more.
register("MessageDisplay", {
    "hooks": [{"type": "command", "command": "$DISPLAY_HOOK_CMD", "timeout": 30}]
}, "$DISPLAY_HOOK_CMD")

# PreToolUse on AskUserQuestion: translate question text and options
# (bilingual mode), since tool input bypasses the MessageDisplay hook.
register("PreToolUse", {
    "matcher": "AskUserQuestion",
    "hooks": [{"type": "command", "command": "$QUESTION_HOOK_CMD", "timeout": 30}]
}, "$QUESTION_HOOK_CMD")

with open(settings_path, "w") as f:
    json.dump(settings, f, indent=2)
    f.write("\n")
EOF

echo ""
echo "=== Installation complete! ==="
echo ""
echo "Next steps:"
echo "  1. Restart Claude Code"
echo "  2. Run: /auto-translate key <provider> <your-api-key>"
echo "     e.g.: /auto-translate key anthropic sk-ant-xxxxxx"
echo "     e.g.: /auto-translate key deepl xxxxxxxx:fx"
echo "  3. Run: /auto-translate  (to verify settings)"
echo ""
echo "Supported providers: anthropic | openai | gemini | deepl | google | baidu"
