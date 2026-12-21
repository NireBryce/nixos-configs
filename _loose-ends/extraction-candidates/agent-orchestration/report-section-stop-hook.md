# Stop hook that reminds an agent of a required report section

_Last modified: 2026-12-15_

- **Source:** `.agents/hooks/choices-reminder-stop.py`, its fixtures
  (`ChoicesReminderStop` in `flake/scripts/tests/test_guards.py`) and its
  `Stop` entry in `.agents/settings.json`.
- **General kernel:** when the turn that is ending changed files or repo
  state and no assistant text in it contains a required heading, block the
  stop once with a one-line reminder; the second stop (`stop_hook_active`)
  passes, so the hook cannot loop.
- **Strip/replace:** the phrase ("Choices I made"), the list of Bash
  commands that count as changing state, and the reminder text.
- **Evidence:** none yet. The payload fields and the transcript shape are
  unverified in a live session (limits in `book/src/agent-checks-and-guards.md`).
- **Depends on:** none.
- **Recorded:** 2026-12-15
