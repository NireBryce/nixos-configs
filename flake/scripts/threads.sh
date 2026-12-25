#! /usr/bin/env bash
# Has this already been seen? One command instead of three greps and a
# `gh` invocation someone has to remember to run.
#
#   threads.sh <term> [<term> ...]
#
# Checks, in order: GitHub issues, open and closed (this repo only -- see the
# `repo:` in the query below), then `wiki/` (which includes
# `wiki/agent-lessons-learned.md` -- it moved in from `claude cave/` 2026-09-02,
# so it no longer needs its own separate search path) and the repo-root
# `_loose-ends/bugs-pending-submission/` for the same term.
#
# Exists because a ble.sh/carapace completion bug got independently
# rediscovered from scratch on 2026-08-24, at real cost, two days after it
# was first diagnosed and written up in wiki/config-structure/categories/shell-config/blesh.md
# -- findable in one grep, never run. See `wiki/agent-lessons-learned.md`
# #39 and issue #72. Run this before reproducing or diagnosing anything a
# user reports as a symptom, not just before filing something new -- see
# the `investigate-bug` skill.
#
# Exit status: 0; 1 when the issues could not be searched, since that is not
# the same as finding none; 2 on usage.
set -euo pipefail

if (($# == 0)); then
    echo "usage: threads.sh <term> [<term> ...]" >&2
    exit 2
fi

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
# wiki/ and _loose-ends/ both live at the true repo root, one level
# above flake/ -- this script sits in flake/scripts/, so that's two
# dirname calls up from here, not one.
repo_root=$(dirname -- "$(dirname -- "$script_dir")")
cd "$repo_root"

term=$*
search_failed=0

echo "=== GitHub issues (NireBryce/nixos-configs) ==="
if command -v gh > /dev/null; then
    # Issue titles are written by whoever can file or comment, and this output
    # reaches an agent's context through a pre-approved recipe, so it goes
    # through the sanitise-and-fence filter (.agents/scripts/untrusted.py).
    # Titles only: no bodies are asked for. `gh api`, because a cloud session
    # refuses `gh issue` (issue #830).
    row='"\(.number)\t\(.state | ascii_upcase)\t\(.title)\t\([.labels[].name] | join(", "))\t\(.updated_at)"'
    if found=$(gh api -X GET search/issues -f per_page=30 \
        -f "q=repo:NireBryce/nixos-configs is:issue $term" \
        --jq ".items[] | $row" 2>&1); then
        if [[ -n "$found" ]]; then
            printf '%s\n' "$found" \
                | python3 "$repo_root/.agents/scripts/untrusted.py" --source github-issues
        else
            echo "(no matching issues)"
        fi
    else
        search_failed=1
        echo "ISSUES NOT SEARCHED, so one can exist all the same. gh said:"
        printf '%s\n' "$found" \
            | python3 "$repo_root/.agents/scripts/untrusted.py" --source gh-error
    fi
else
    search_failed=1
    echo "ISSUES NOT SEARCHED: gh is not installed"
fi

echo
echo "=== wiki/, _loose-ends/bugs-pending-submission/ ==="
# Built from paths that actually exist rather than hardcoded: grep (ugrep on
# some systems) exits non-zero on a missing path even when other paths in
# the same invocation matched, which under `set -e` silently ate every real
# hit the one time this repo's own path assumption was wrong.
search_paths=(wiki)
bugs=_loose-ends/bugs-pending-submission
[[ -d "$bugs" ]] && search_paths+=("$bugs")
if ! grep -rlin --include='*.md' -e "$term" "${search_paths[@]}" 2> /dev/null; then
    echo "(no matches)"
fi

exit "$search_failed"
