#!/bin/bash
# Auto-Translate Skill Uninstaller
set -e

SKILL_DEST="$HOME/.claude/skills/auto-translate"
SETTINGS="$HOME/.claude/settings.json"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="$SCRIPT_DIR/.claude/skills/auto-translate"
HOOK_CMD="python3 $SKILL_DEST/hook.py"
DISPLAY_HOOK_CMD="python3 $SKILL_DEST/display_hook.py"
QUESTION_HOOK_CMD="python3 $SKILL_DEST/question_hook.py"

echo "=== Auto-Translate Skill Uninstaller ==="
echo ""

# 1. Remove symlink
if [ -L "$SKILL_DEST" ]; then
    rm "$SKILL_DEST"
    echo "✓ Removed symlink ~/.claude/skills/auto-translate"
else
    echo "  No symlink found at $SKILL_DEST"
fi

# 2. Remove hooks from settings.json
python3 - <<EOF
import json, os

settings_path = os.path.expanduser("$SETTINGS")
if not os.path.exists(settings_path):
    print("  No settings.json found, skipping.")
    exit()

with open(settings_path) as f:
    settings = json.load(f)

hooks = settings.get("hooks", {})
changed = False

for event, cmd in [("UserPromptSubmit", "$HOOK_CMD"), ("MessageDisplay", "$DISPLAY_HOOK_CMD"), ("PreToolUse", "$QUESTION_HOOK_CMD")]:
    existing = hooks.get(event, [])
    filtered = [
        e for e in existing
        if not any(h.get("command") == cmd for h in e.get("hooks", []))
    ]
    if len(filtered) < len(existing):
        hooks[event] = filtered
        if not filtered:
            del hooks[event]
        changed = True
        print(f"✓ {event} hook removed from settings.json")
    else:
        print(f"  {event} hook not found in settings.json, skipping.")

if changed:
    with open(settings_path, "w") as f:
        json.dump(settings, f, indent=2)
        f.write("\n")
EOF

echo ""
echo "=== Uninstall complete. Restart Claude Code to apply. ==="
