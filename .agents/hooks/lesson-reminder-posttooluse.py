#!/usr/bin/env python3
"""PostToolUse and PostToolUseFailure hook: confirms the lesson reminders
that lesson-reminder-pretooluse.py attached to this call, so they count as
shown. A call that was denied never reaches this hook, so its reminder
stays unshown and comes again with the next matching call. Prints nothing.
State and rationale: reminder_state.py.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))


def main():
    try:
        import reminder_state
        reminder_state.confirm(json.load(sys.stdin))
    except Exception:  # noqa: BLE001 -- state is best-effort, never block
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
