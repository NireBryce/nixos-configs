#!/usr/bin/env bash
# PreToolUse hook (Bash matcher). Keeps `.agents/settings.json`'s
# `Bash(just <recipe>)` allow rules meaning "this repo's recipe".
#
# `just` uses the first justfile it finds walking up from the current
# directory, and an allow rule matches the command text, not the justfile
# behind it. This hook resolves which justfile each `just` would use and,
# when it isn't the repo's own `.justfile` -- or can't be told, or a flag
# picks one explicitly -- returns `ask`. Ask, not deny: it only withholds the
# pre-approval, so the dev-shells justfiles and the like still run after a
# prompt.
#
# just_guard.py, beside this file, decides. It reads the command as the shell does
# (shell_calls.py), so prose that mentions just (a commit message, `grep just`) is no
# `just` call. Its first lines list what makes it ask: a `cd` that it cannot follow, an
# option that picks a justfile, directory, shell or dotenv, a JUST_* variable.
# Fixture tests: flake/scripts/tests/test_guards.py.
. "${BASH_SOURCE[0]%/*}/hook-lib.bash"
run_python_guard just_guard.py just-guard "this Bash command was NOT checked for a foreign justfile."
