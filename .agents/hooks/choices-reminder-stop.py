#!/usr/bin/env python3
"""Stop hook. AGENTS.md ("Before calling it done") asks every report on a
task that changed something to end with a "Choices I made that you didn't ask
for" list, and to omit it when there were no choices. The omission is the
failure this hook catches: a report that left the section out because the
agent forgot it looks the same as one that left it out because there was
nothing to list.

When the turn that is ending edited a file or ran a command that changes
state (git commit or push, a switch, a PR or issue filing), and no assistant
text in that turn contains "Choices I made", the hook blocks the stop once
with a one-line reminder. The agent either adds the list or ends the turn
again unchanged: the second Stop arrives with `stop_hook_active` set, and
the hook lets it through. It never blocks twice in a row, so it cannot loop.

The turn is the transcript since the last user message that is not a tool
result. A transcript it cannot read, or one in a shape it does not know,
passes: this hook is a reminder, not a gate.

Fixture tests: flake/scripts/tests/test_guards.py.
"""
import json
import re
import sys

PHRASE = "choices i made"
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
CHANGING_COMMAND = re.compile(
    r"(^|[^\w-])(git\s+(-C\s+\S+\s+)?(commit|push|merge|rebase|cherry-pick)"
    r"|gh\s+(pr|issue)\s+(create|merge|close|comment|edit)"
    r"|just\s+(\w+=\S+\s+)*(switch|boot)|sed\s+-[a-zA-Z]*i\b|tee\s)")
REMINDER = (
    "This turn changed files or repo state, and the report has no 'Choices I "
    "made that you didn't ask for' section (AGENTS.md, \"Before calling it "
    "done\"). If you chose a default, added or dropped scope, or did "
    "something differently from the obvious way, end the report with that "
    "list, one line each with how to reverse it. If there were no such "
    "choices, finish again unchanged and omit the section.")


def load_entries(path):
    entries = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except ValueError:
                continue
    return entries


def content_blocks(entry):
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [block for block in content or [] if isinstance(block, dict)]


def is_user_prompt(entry):
    """A user entry that is not just tool results coming back."""
    if entry.get("type") != "user":
        return False
    blocks = content_blocks(entry)
    return bool(blocks) and any(block.get("type") == "text" for block in blocks)


def current_turn(entries):
    start = 0
    for index, entry in enumerate(entries):
        if is_user_prompt(entry):
            start = index + 1
    return entries[start:]


def turn_changed_something(turn):
    for entry in turn:
        if entry.get("type") != "assistant":
            continue
        for block in content_blocks(entry):
            if block.get("type") != "tool_use":
                continue
            if block.get("name") in EDIT_TOOLS:
                return True
            command = (block.get("input") or {}).get("command")
            if block.get("name") == "Bash" and isinstance(command, str) \
                    and CHANGING_COMMAND.search(command):
                return True
    return False


def turn_has_the_section(turn):
    for entry in turn:
        if entry.get("type") != "assistant":
            continue
        for block in content_blocks(entry):
            if block.get("type") == "text" \
                    and PHRASE in str(block.get("text", "")).lower():
                return True
    return False


def main():
    try:
        payload = json.load(sys.stdin)
        if payload.get("stop_hook_active"):
            return 0
        path = payload.get("transcript_path")
        if not path:
            return 0
        turn = current_turn(load_entries(path))
        if not turn_changed_something(turn) or turn_has_the_section(turn):
            return 0
    except Exception:  # noqa: BLE001 -- a reminder must never break the stop
        return 0
    print(json.dumps({"decision": "block", "reason": REMINDER}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
