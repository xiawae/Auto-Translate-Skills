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
# claude doctor appends "|| exit 0" so a crashing hook does not fail the turn.
# Match by script path: a command that already ends with "|| exit 0" is the
# same hook, and a second install must not add another copy.
HOOK_SCRIPT="$SKILL_DEST/hook.py"
DISPLAY_HOOK_SCRIPT="$SKILL_DEST/display_hook.py"
QUESTION_HOOK_SCRIPT="$SKILL_DEST/question_hook.py"

python3 - <<EOF
import json, os

settings_path = os.path.expanduser("$SETTINGS")

if os.path.exists(settings_path):
    with open(settings_path) as f:
        settings = json.load(f)
else:
    settings = {}

hooks = settings.setdefault("hooks", {})
changed = False

def references_script(command, script):
    return script in (command or "").split()

def register(event, entry, script):
    global changed
    if not os.path.isfile(script):
        print(f"  {event} script not found, skipped: {script}")
        return
    existing = hooks.setdefault(event, [])
    command = f"python3 {script} || exit 0"
    entry["hooks"][0]["command"] = command
    for group in existing:
        for hook in group.get("hooks", []):
            if not references_script(hook.get("command", ""), script):
                continue
            if hook.get("command") != command:
                hook["command"] = command
                changed = True
                print(f"✓ {event} hook updated with '|| exit 0' (no duplicate added)")
            else:
                print(f"✓ {event} hook already registered (skipped)")
            return
    existing.append(entry)
    changed = True
    print(f"✓ {event} hook registered in settings.json")

# UserPromptSubmit: translate user input
register("UserPromptSubmit", {
    "matcher": "",
    "hooks": [{"type": "command", "command": ""}],
}, "$HOOK_SCRIPT")

# MessageDisplay: bilingual back-translation of responses.
# Default timeout for this event is 10s; translation API calls need more.
# An existing timeout (for example 120) is left as-is.
register("MessageDisplay", {
    "hooks": [{"type": "command", "command": "", "timeout": 30}],
}, "$DISPLAY_HOOK_SCRIPT")

# PreToolUse on AskUserQuestion, only when question_hook.py is present.
register("PreToolUse", {
    "matcher": "AskUserQuestion",
    "hooks": [{"type": "command", "command": "", "timeout": 30}],
}, "$QUESTION_HOOK_SCRIPT")

if changed:
    with open(settings_path, "w") as f:
        json.dump(settings, f, indent=2)
        f.write("\n")
else:
    print("✓ settings.json unchanged")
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
