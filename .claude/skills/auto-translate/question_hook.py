#!/usr/bin/env python3
"""
PreToolUse hook for AskUserQuestion (bilingual display mode).

Translates the question text, headers, and option labels/descriptions
into the user's language before the question is shown, so questions
asked via the AskUserQuestion tool are not left untranslated.
"""

import sys
import json
import os

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SKILL_DIR)

from hook import translate, load_config, log  # noqa: E402


def main():
    try:
        hook_input = json.loads(sys.stdin.read())
    except Exception as e:
        log(f"[QUESTION][ERROR] Failed to parse stdin: {e}")
        sys.exit(0)

    config = load_config()
    if not config.get("enabled", True) or config.get("display_mode", "native") != "bilingual":
        sys.exit(0)

    tool_input = hook_input.get("tool_input", {})
    questions = tool_input.get("questions", [])
    if not questions:
        sys.exit(0)

    user_lang = config.get("user_language", "Chinese")
    ai_lang = config.get("ai_language", "English")

    def tr(text):
        if not text or not text.strip():
            return text
        translated, error = translate(text, ai_lang, user_lang, config)
        if not translated:
            log(f"[QUESTION] Translation failed, keeping original: {error}")
            return text
        return translated

    for q in questions:
        q["question"] = tr(q.get("question", ""))
        if q.get("header"):
            q["header"] = tr(q["header"])
        for opt in q.get("options", []):
            opt["label"] = tr(opt.get("label", ""))
            if opt.get("description"):
                opt["description"] = tr(opt["description"])

    log(f"[QUESTION] Translated AskUserQuestion input into {user_lang}")
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "updatedInput": tool_input,
        }
    }))


if __name__ == "__main__":
    main()
