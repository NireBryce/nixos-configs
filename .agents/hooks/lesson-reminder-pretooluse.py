#!/usr/bin/env python3
"""PreToolUse hook (matchers `Bash` and `Edit|Write|MultiEdit`): puts the
one-line reminder for whatever .agents/lessons-map.toml topic the call
touches into the model's context, before the call runs (#460).

Most lessons in wiki/agent-lessons-learned.md had `Enforced: none` -- they reached
an agent only if it chose to read the right skill first, and §5 records
that writing a trap down does not stop anyone walking into it. This
delivers the trap at the moment it applies: an edit under a topic's
`paths`, or a Bash command matching its `command`.

Reminders, never decisions:
  - **model-only**: `additionalContext`, no `systemMessage` -- it's context
    for the agent, and the human doesn't need a banner per edit. (The
    impermanence guard, a warning the human should see too, stays its own
    hook; its topic sets `delivered_by` and is skipped here.)
  - **once per topic per session**: a topic is recorded as shown, keyed by
    the payload's session id (`session_id`, or ZCode's `sessionId`), once the
    call that carried it has run: this hook records it as pending under the
    call's `tool_use_id`, and lesson-reminder-posttooluse.py (PostToolUse and
    PostToolUseFailure) confirms it. A denied call never confirms, so the next
    matching call reminds again. A payload with no call id, or no session id,
    skips that: no id means recorded at once, no session means no dedup. The
    files and their location are in reminder_state.py.
  - **fail-open, visibly**: any error is one systemMessage and exit 0, never
    a blocked call. Two exceptions stay silent: a state-file error (it
    costs the dedup, not the reminder) and a python3 older than 3.11 (no
    tomllib; a banner on every call would be worse than no reminder --
    `factcheck lessons` fails loudly there instead).
  - **forgotten on compaction**: compaction summarizes a shown reminder away
    but keeps the session id, so without a reset the topic would never be
    shown again. session-start.sh runs this script with `--forget` when the
    SessionStart `source` is `compact`, which deletes the session's state
    files. The next matching edit or command then reminds again.

The map is read from the nearest ancestor of the edited file (or of the
Bash call's cwd) holding .agents/lessons-map.toml, so a worktree is matched
against its own map. Matching lives in lessons_map.py beside this file,
shared with `just agent lessons` and `factcheck lessons`.
"""
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def topics_for(payload, lessons_map):
    tool = payload.get('tool_name') or payload.get('toolName') or ''
    tin = payload.get('tool_input') or payload.get('toolInput') or {}
    if tool == 'Bash':
        command = tin.get('command') or ''
        if not isinstance(command, str):
            return []
        cwd = payload.get('cwd') or os.environ.get('CLAUDE_PROJECT_DIR') or '.'
        root = lessons_map.find_root(pathlib.Path(cwd).resolve())
        if not command or root is None:
            return []
        return lessons_map.match_command(lessons_map.load(root), command)
    file_path = tin.get('file_path') or tin.get('filePath') or ''
    if not file_path or not isinstance(file_path, str):
        return []
    path = pathlib.Path(file_path)
    if not path.is_absolute():
        base = payload.get('cwd') or os.environ.get('CLAUDE_PROJECT_DIR') or '.'
        path = pathlib.Path(base) / path
    path = pathlib.Path(os.path.normpath(path))
    root = lessons_map.find_root(path.parent)
    if root is None:
        return []
    rel = path.relative_to(root).as_posix()
    creating = tool == 'Write' and not path.exists()
    out = []
    for topic in lessons_map.match_path(lessons_map.load(root), rel):
        on = topic.get('remind_on', 'edit')
        if topic.get('delivered_by') or on == 'never':
            continue
        if on == 'create' and not creating:
            continue
        out.append(topic)
    return out


def main():
    if '--forget' in sys.argv[1:]:
        try:
            import reminder_state
            reminder_state.forget(json.load(sys.stdin))
        except Exception:  # noqa: BLE001 -- state is best-effort, never block
            pass
        return 0
    try:
        import lessons_map
        import reminder_state
        if lessons_map.tomllib is None:
            return 0  # Python < 3.11: no reminders, and no banner per call
        payload = json.load(sys.stdin)
        topics = [topic for topic in topics_for(payload, lessons_map) if topic.get('remind')]
        topics = reminder_state.unseen(topics, payload)
    except Exception as error:  # noqa: BLE001 -- fail open, but say so
        print(json.dumps({'systemMessage':
              f'lesson-reminder: {type(error).__name__}: {error} -- no lesson '
              f'reminders for this call (.agents/hooks/lessons_map.py)'}))
        return 0
    if not topics:
        return 0
    lines = [f"LESSON REMINDER ({topic['id']}): {topic['remind']} "
             f"Full rule: {lessons_map.pointers(topic)}." for topic in topics]
    print(json.dumps({'hookSpecificOutput': {
        'hookEventName': 'PreToolUse',
        'additionalContext': '\n'.join(lines)}}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
