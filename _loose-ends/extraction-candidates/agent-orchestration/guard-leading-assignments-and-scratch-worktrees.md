# guard-leading-assignments-and-scratch-worktrees

_Last modified: 2026-12-24_

- **Source:** `.agents/hooks/shell_vars.py`, its call in `.agents/hooks/git-guard-pretooluse.sh`, `scratch`/`reset`/`drop` in `.hellen/skills/remote/use-a-worktree/scripts/worktree.py`, fixtures in `flake/scripts/tests/test_guards.py` (`ShellVars`) (hellen holds the `scratch` tests).
- **General kernel:** two ways to keep a command-string guard from asking on routine work without weakening it. First, substitute only the variables whose value is certain from the text (lowercase names assigned a plain literal at the very start of the command, never rebound later, never inside single quotes or a heredoc), and leave every other shape unchanged so the guard falls back to asking. Second, move a recurring destructive sequence (reset and remove a throwaway checkout) into a script that refuses any target it did not mark itself, so the guard never sees a raw destructive command for it.
- **Strip/replace:** the git guard's whitelist grammar, the `agent-scratch.json` marker in the worktree's admin dir, `just agent` as the entry point, and the scratchpad root.
- **Evidence:** 2026-12-21, a factcheck review session raised a git-guard ask on each `git -C $wt checkout -- .`, `clean -fd` and `worktree remove --force` it typed, and the user rejected a call over the number of prompts. After the change, `scratch`, `reset` and `drop` ran with no ask, and `drop` refused a worktree `new` had made.
- **Depends on:** a guard that reads the command string before the shell runs it; `git worktree`.
- **Recorded:** 2026-12-21
