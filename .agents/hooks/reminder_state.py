"""Shown-topic record for the lesson-reminder hooks, beside the hooks that
import it (`lesson-reminder-pretooluse.py` and `lesson-reminder-posttooluse.py`
and session-start-extra through `--forget`). Not a hook itself.

Two files per session and agent, both under $LESSON_REMINDER_STATE_DIR, else
$XDG_RUNTIME_DIR, else the temp dir, named from a hash of the session id and, in a subagent, its `agent_id`. A
subagent has the session id of the session that started it and a context of its
own, so a reminder shown to one is not shown to the other:

  lesson-reminders-<hash>          shown topic ids, one per line
  lesson-reminders-<hash>.pending  `<tool_use_id> <topic id>` lines: emitted
                                   by a PreToolUse hook, not yet confirmed

A topic is *shown* once the call that carried its reminder has run
(PostToolUse or PostToolUseFailure confirms it). A call that was denied
never confirms, so its topic stays unshown and the next matching call
reminds again. Without a tool-call id there is nothing to confirm against,
so the topic is recorded as shown when emitted (the earlier behavior).
Every function is best-effort: an unreadable or unwritable file costs the
dedup, never the reminder or the call.
"""
import hashlib
import os
import pathlib
import tempfile

# Pending lines are never removed for a denied call, so cap the file.
PENDING_LIMIT = 200


def session_id(payload):
    return payload.get('session_id')


def context_id(payload):
    """What stands for one context: the session, or a subagent in it."""
    agent = payload.get('agent_id')
    return f'{session_id(payload)}\n{agent}' if agent else str(session_id(payload))


def tool_use_id(payload):
    return payload.get('tool_use_id') or payload.get('toolUseId')


def shown_file(payload):
    if not session_id(payload):
        return None
    base = (os.environ.get('LESSON_REMINDER_STATE_DIR')
            or os.environ.get('XDG_RUNTIME_DIR') or tempfile.gettempdir())
    digest = hashlib.sha256(context_id(payload).encode()).hexdigest()[:16]
    return pathlib.Path(base) / f'lesson-reminders-{digest}'


def pending_file(payload):
    path = shown_file(payload)
    return None if path is None else path.with_name(path.name + '.pending')


def _read_lines(path):
    try:
        return path.read_text().splitlines()
    except OSError:
        return []


def _append(path, lines):
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'a') as handle:
            handle.write(''.join(line + '\n' for line in lines))
    except OSError:
        pass


def unseen(topics, payload):
    """Topics not yet shown this session. Records the ones returned: as
    pending under the call's tool_use_id, or straight as shown when the
    payload has no id."""
    path = shown_file(payload)
    if path is None:
        return topics
    shown = set(_read_lines(path))
    fresh = [topic for topic in topics if topic['id'] not in shown]
    if not fresh:
        return fresh
    call_id = tool_use_id(payload)
    if call_id:
        _append(pending_file(payload),
                [f"{call_id} {topic['id']}" for topic in fresh])
    else:
        _append(path, [topic['id'] for topic in fresh])
    return fresh


def confirm(payload):
    """The call ran: move its pending topics to shown."""
    call_id = tool_use_id(payload)
    pending = pending_file(payload)
    if not call_id or pending is None:
        return
    lines = _read_lines(pending)
    mine = [line.split(' ', 1)[1] for line in lines
            if line.startswith(call_id + ' ')]
    if not mine:
        return
    _append(shown_file(payload), mine)
    rest = [line for line in lines if not line.startswith(call_id + ' ')]
    try:
        pending.write_text(''.join(line + '\n'
                                   for line in rest[-PENDING_LIMIT:]))
    except OSError:
        pass


def forget(payload):
    """Drop both records, after compaction: a shown reminder was summarized
    away but the session id is unchanged. Only a SessionStart payload whose
    `source` is `compact` clears them: `resume`, `startup` and `clear` carry
    their own context rules."""
    if payload.get('source') != 'compact':
        return
    for path in (shown_file(payload), pending_file(payload)):
        if path is not None:
            path.unlink(missing_ok=True)
