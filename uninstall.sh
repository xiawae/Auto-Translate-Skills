#!/bin/bash
# Auto-Translate Skill Uninstaller
set -e

SKILL_DEST="$HOME/.claude/skills/auto-translate"
SETTINGS="$HOME/.claude/settings.json"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="$SCRIPT_DIR/.claude/skills/auto-translate"
HOOK_CMD="python3 $SKILL_DEST/hook.py"

echo "=== Auto-Translate Skill Uninstaller ==="
echo ""

# 1. Remove symlink
if [ -L "$SKILL_DEST" ]; then
    rm "$SKILL_DEST"
    echo "✓ Removed symlink ~/.claude/skills/auto-translate"
else
    echo "  No symlink found at $SKILL_DEST"
fi

# 2. Remove hook from settings.json
python3 - <<EOF
import json, os

settings_path = os.path.expanduser("$SETTINGS")
if not os.path.exists(settings_path):
    print("  No settings.json found, skipping.")
    exit()

with open(settings_path) as f:
    settings = json.load(f)

hooks = settings.get("hooks", {})
existing = hooks.get("UserPromptSubmit", [])
filtered = [
    e for e in existing
    if not any(h.get("command") == "$HOOK_CMD" for h in e.get("hooks", []))
]

if len(filtered) < len(existing):
    hooks["UserPromptSubmit"] = filtered
    if not filtered:
        del hooks["UserPromptSubmit"]
    with open(settings_path, "w") as f:
        json.dump(settings, f, indent=2)
        f.write("\n")
    print("✓ Hook removed from settings.json")
else:
    print("  Hook not found in settings.json, skipping.")
EOF

echo ""
echo "=== Uninstall complete. Restart Claude Code to apply. ==="
