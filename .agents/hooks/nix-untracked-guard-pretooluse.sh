#!/usr/bin/env bash
# PreToolUse hook (Bash matcher). Warns when a flake-evaluating command runs
# while untracked .nix files exist: flakes in a git repo ignore untracked
# files entirely, so a module written minutes ago silently does not exist
# from the evaluation's point of view -- AGENTS.md, "git add before nix
# eval". `just modules` catches this at preflight time; this catches it at
# the moment of the mistake instead, before the wrong result gets read.
#
# Warn-only systemMessage, never an ask: untracked .nix files are often
# deliberate (a scratch experiment, a not-yet-wanted module), and the worst
# case without the warning is one evaluation trusted too far -- no damage
# to undo. systemMessage rather than permissionDecision, so the warning is
# not a silent no-op under an auto permission mode (git-guard's header has
# the full mechanism).
#
# The warning is said once per session for the same set of untracked files
# (state under XDG_RUNTIME_DIR or /tmp, keyed by the payload's session id); a
# changed set says it again.
#
# Known limits: the match is a string pattern, so `echo nix eval` warns and
# a flake-ref form like `nix run nixpkgs#hello` warns though it never reads
# this repo -- over-warning is the safe direction here. `nix fmt` and
# `nix shell` are left out: they do not evaluate this repo's flake.
# `nix develop` IS watched -- it evaluates this flake's devShells, lower
# stakes than a system eval but the same invisibility. A command that
# evaluates through a script (rebuild.sh under `just build`) is caught via
# the `just <recipe>` shapes below, not by parsing the script. `just
# modules` is deliberately excluded: modules.py runs its own untracked
# check and would double-warn.
set -euo pipefail

. "${BASH_SOURCE[0]%/*}/hook-lib.bash"
require_jq nix-untracked-guard "this command was NOT checked for untracked .nix files."

input=$(cat)
command=$(jq -r '.tool_input.command // empty' <<<"$input")

# `nix` may carry options before its subcommand (`nix --option x y eval`), and
# `just` may carry `name=value` overrides before the recipe (`just
# host=nire-cube build`, the form AGENTS.md teaches).
nix_re='\bnix([[:space:]]+-[^[:space:]]+([[:space:]]+[^-[:space:]][^[:space:]]*){0,2})*[[:space:]]+(eval|build|run|develop|profile|flake)\b'
nh_re='\bnh[[:space:]]+(os|home|d)\b'
just_re='\bjust([[:space:]]+[A-Za-z_][A-Za-z0-9_-]*=[^[:space:]]*)*[[:space:]]+(build|boot|switch|check|update|diff|fingerprint|fingerprint-home)\b'
if ! grep -qE "$nix_re|$nh_re|$just_re" <<<"$command"; then
    exit 0
fi

# Evaluate against the repo the command would run in -- the tool's cwd, not
# the project dir, so this stays correct inside a git worktree (where the
# same untracked rule applies to the worktree's own files).
cwd=$(jq -r '.cwd // empty' <<<"$input")
[ -n "$cwd" ] || cwd="${CLAUDE_PROJECT_DIR:-.}"
root=$(git -C "$cwd" rev-parse --show-toplevel 2>/dev/null) || exit 0

untracked=$(git -C "$root" ls-files --others --exclude-standard -- '*.nix')

# Say it once per session for the same set of files: the warning repeated on
# every eval is noise once it has been read. The set changing (a file added or
# removed) says it again. No session id, no memory.
if [ -n "$untracked" ]; then
    session=$(jq -r '.session_id // empty' <<<"$input")
    session=${session//[^A-Za-z0-9_-]/}
    if [ -n "$session" ]; then
        state="${XDG_RUNTIME_DIR:-/tmp}/nix-untracked-guard-$session"
        fingerprint=$(cksum <<<"$untracked")
        if [ -f "$state" ] && [ "$(cat "$state")" = "$fingerprint" ]; then
            exit 0
        fi
        printf '%s\n' "$fingerprint" >"$state" 2>/dev/null || true
    fi
fi
if [ -n "$untracked" ]; then
    count=$(wc -l <<<"$untracked")
    # systemMessage reaches only the human (Claude Code's UI);
    # hookSpecificOutput.additionalContext is what reaches the model. Hence both.
    jq -n --arg count "$count" --arg first "$(head -n 1 <<<"$untracked")" \
        '("UNTRACKED .nix FILES (" + $count + ", e.g. " + $first + "): flakes ignore untracked files, so anything not git-added is invisible to this evaluation -- git add before trusting its result (AGENTS.md, \"git add before nix eval\").") as $m
         | { systemMessage: ("⚠️  " + $m),
             hookSpecificOutput: { hookEventName: "PreToolUse", additionalContext: $m } }'
fi
exit 0
