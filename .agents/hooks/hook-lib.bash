# Shared by the shell hooks in this directory; sourced, never run, and not
# listed in .agents/settings.json (the wiring test skips *.bash).
#
# require_jq <hook-name> <what was not checked>
#   No jq means the hook cannot read its input. Say so in a systemMessage
#   (built by hand, no jq) on every call instead of allowing silently, then
#   stop the calling hook with exit 0. Only the human sees a systemMessage,
#   so a hook that must also reach the model cannot do it from here.

require_jq() {
    command -v jq >/dev/null 2>&1 && return 0
    cat >/dev/null
    printf '%s\n' "{\"systemMessage\":\"$1: jq not on PATH, so $2 Install jq (packages-config/shell-apps/json-yaml-tools/jq.nix) to re-arm the hook.\"}"
    exit 0
}

# run_python_guard <module.py> <hook-name> <what was not checked>
#   A guard in Python decides; the hook is a shell file because Claude Code runs a call
#   when its hook fails. When Python is missing or stops with an error, this says that
#   nothing was checked.
run_python_guard() {
    local answer
    if answer=$(python3 -E -s -B "${BASH_SOURCE[0]%/*}/$1" 2>/dev/null); then
        [ -z "$answer" ] || printf '%s\n' "$answer"
    else
        cat >/dev/null
        printf '%s\n' "{\"systemMessage\":\"$2: python3 is missing or $1 failed, so $3 Install Python 3.9 or newer, or run $1 by hand to see its error.\"}"
    fi
    exit 0
}
