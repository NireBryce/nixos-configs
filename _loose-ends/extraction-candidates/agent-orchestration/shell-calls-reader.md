# shell-calls-reader

_Last modified: 2026-12-27_

helen's git guard has a reader that splits a command as the shell does. Four guards here
use it through a module that adds what a guard about another program needs. helen could
offer that module to every repository that writes its own guard.

- **Source:** `.agents/hooks/shell_calls.py`, `.agents/hooks/secrets_guard.py`, `run_python_guard` in `.agents/hooks/hook-lib.bash`
- **General kernel:** one function gives each call of a command with its program, words, redirections, input and folder. It looks inside `$(...)`, `bash -c`, `find -exec` and a heredoc for a shell, and past `timeout`, `env` and assignments. A small shell file starts the guard, and says so when Python is missing. The secrets guard needs a setting for its paths.
- **Strip/replace:** the names of this repo's skills and recipes in the reasons, and `/run/secrets`.
- **Evidence:** the fixtures in `flake/scripts/tests/test_guards.py`. On 2026-12-27 the guards were compared with what bash did for over 5,000 generated commands, with programs that record how they are called.
- **Depends on:** `git_guard.py`, which helen writes.
- **Recorded:** 2026-12-27
