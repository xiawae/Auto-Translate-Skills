#!/bin/bash
# Auto-Translate Skill Uninstaller
set -e

SKILL_DEST="$HOME/.claude/skills/auto-translate"
SETTINGS="$HOME/.claude/settings.json"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="$SCRIPT_DIR/.claude/skills/auto-translate"
HOOK_SCRIPT="$SKILL_DEST/hook.py"
DISPLAY_HOOK_SCRIPT="$SKILL_DEST/display_hook.py"
QUESTION_HOOK_SCRIPT="$SKILL_DEST/question_hook.py"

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

def references_script(command, script):
    # Matches the plain command and the "|| exit 0" form claude doctor writes.
    return script in (command or "").split()

for event, script in [("UserPromptSubmit", "$HOOK_SCRIPT"), ("MessageDisplay", "$DISPLAY_HOOK_SCRIPT"), ("PreToolUse", "$QUESTION_HOOK_SCRIPT")]:
    existing = hooks.get(event, [])
    filtered = []
    removed = False
    for group in existing:
        kept = [
            h for h in group.get("hooks", [])
            if not references_script(h.get("command", ""), script)
        ]
        if len(kept) != len(group.get("hooks", [])):
            removed = True
            if kept:
                group["hooks"] = kept
                filtered.append(group)
        else:
            filtered.append(group)
    if removed:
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
