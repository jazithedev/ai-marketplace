#!/usr/bin/env python3
"""Stop hook: blocks a final chat reply that is over the say-less ceiling.

The reminders in session-start.sh and prompt-reminder.sh only ask for short replies;
nothing measured them, so long replies went out unnoticed. This hook counts the prose
words of the last reply (the text after the last tool result or prompt) and, when it is
over the ceiling, asks Claude for a rewrite. It runs after the reply is shown, so it
corrects the next message, not the one already on screen.

Code blocks and inline code are not counted, as in the skill's budgets. Table cells and
list items are. The ceiling is the walkthrough budget, 120 words, and can be changed
with SAY_LESS_REPLY_CAP. It is a backstop, not a hard cap: a reply that is over only
because of must-have facts may stay, as the skill allows. Honours the same off switch as the other hooks, and blocks at
most once per reply (stop_hook_active) so it can never loop.
"""

import json
import os
import re
import sys

DEFAULT_CAP = 120

FENCED_CODE = re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.MULTILINE | re.DOTALL)
INLINE_CODE = re.compile(r"`[^`\n]+`")
TABLE_RULE = re.compile(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", re.MULTILINE)
WORD = re.compile(r"[^\W_]", re.UNICODE)


def cap() -> int:
    try:
        return max(1, int(os.environ.get("SAY_LESS_REPLY_CAP", DEFAULT_CAP)))
    except ValueError:
        return DEFAULT_CAP


def last_reply(transcript_path: str) -> str:
    reply: list[str] = []
    with open(transcript_path, encoding="utf-8") as transcript:
        for line in transcript:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            kind = entry.get("type")
            if kind == "user":
                reply = []
            elif kind == "assistant":
                content = (entry.get("message") or {}).get("content")
                if isinstance(content, list):
                    reply += [b.get("text", "") for b in content if b.get("type") == "text"]
    return "\n".join(reply)


def prose_words(text: str) -> int:
    text = FENCED_CODE.sub(" ", text)
    text = INLINE_CODE.sub(" ", text)
    text = TABLE_RULE.sub(" ", text)
    return sum(1 for token in text.split() if WORD.search(token))


def main() -> int:
    if os.path.isfile(os.path.join(os.path.expanduser("~"), ".claude", "say-less", "off")):
        return 0
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    if event.get("stop_hook_active"):
        return 0
    transcript_path = event.get("transcript_path") or ""
    if not os.path.isfile(transcript_path):
        return 0

    words = prose_words(last_reply(transcript_path))
    limit = cap()
    if words <= limit:
        return 0

    print(json.dumps({
        "decision": "block",
        "reason": (
            f"say-less: your last reply had {words} prose words; the ceiling for a chat reply is {limit}. "
            "Send a rewrite that fits its budget (answer 40, report 60, walkthrough 120). "
            "First line is the answer; keep risks, decisions and next steps; move the rest behind "
            "\"N more: say if you want them\". Do not apologise or mention this check. "
            "If the reply went over only to keep must-have facts, the skill allows it: "
            "end your turn without writing anything."
        ),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
