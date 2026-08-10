#!/usr/bin/env python3
"""
MessageDisplay hook for Claude Code (bilingual display mode).

Accumulates the assistant message as it streams; on the final batch,
translates the full message into the user's language via the configured
provider and appends the translation below the original text.

Display-only: the transcript and the model's context keep the original.
"""

import sys
import json
import os
import tempfile

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SKILL_DIR)

from hook import translate_with_plain, load_config, log  # noqa: E402


def state_path(session_id):
    safe_id = "".join(c for c in session_id if c.isalnum() or c in "-_")
    return os.path.join(tempfile.gettempdir(), f"auto-translate-display-{safe_id}.json")


def load_state(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(path, state):
    try:
        with open(path, "w") as f:
            json.dump(state, f)
    except Exception as e:
        log(f"[DISPLAY] Failed to save state: {e}")


def main():
    try:
        hook_input = json.loads(sys.stdin.read())
    except Exception as e:
        log(f"[DISPLAY][ERROR] Failed to parse stdin: {e}")
        sys.exit(0)

    config = load_config()
    if not config.get("enabled", True) or config.get("display_mode", "native") != "bilingual":
        sys.exit(0)

    session_id = hook_input.get("session_id", "unknown")
    message_id = hook_input.get("message_id", "unknown")
    delta = hook_input.get("delta", "")
    final = hook_input.get("final", False)

    path = state_path(session_id)
    state = load_state(path)

    if not final:
        state[message_id] = state.get(message_id, "") + delta
        save_state(path, state)
        sys.exit(0)

    # Final batch: assemble the full message. In -p/SDK mode the single call
    # carries the entire message in delta with no prior accumulated state.
    full_text = state.pop(message_id, "") + delta
    save_state(path, state)

    if not full_text.strip():
        sys.exit(0)

    user_lang = config.get("user_language", "Chinese")
    ai_lang = config.get("ai_language", "English")

    translated, plain, error = translate_with_plain(full_text, ai_lang, user_lang, config)
    if not translated:
        log(f"[DISPLAY] Translation failed, showing original: {error}")
        sys.exit(0)

    log(f"[DISPLAY] Translated message {message_id}: {repr(translated[:60])}")
    display = f"{delta}\n\n---\n🌐 {user_lang}:\n{translated}\n"

    if plain:
        log(f"[DISPLAY] Plain language {message_id}: {repr(plain[:60])}")
        plain_label = "მარტივი ენა" if user_lang == "Georgian" else "plain language"
        display += f"\n---\n💡 {user_lang} ({plain_label}):\n{plain}\n"
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "MessageDisplay",
            "displayContent": display,
        }
    }))


if __name__ == "__main__":
    main()
