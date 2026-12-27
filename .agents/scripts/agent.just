# Agent-written helpers: `just agent <recipe>`, listed alone by `just agent`.
#
# Scripts that generalize a command pattern agents kept re-typing. Same
# contract as the root .justfile -- one line of dispatch plus a one-line
# summary per recipe; logic lives in the script beside this file. Any
# language, unlike flake/scripts/ -- see AGENTS.md "Before you start".
#
# Recipes in a module run from this directory, not the caller's: a script
# that takes paths gets `cd "{{invocation_directory()}}"` first. `repo`
# points at the root. Positional arguments keep `"a b"` as one argument
# (use "$@" in the recipe line, not {{args}}).

set positional-arguments

repo    := justfile_directory()
scripts := source_directory()

_default:
    @just --list agent

# Command patterns agents re-type across sessions and hosts: `export`, `setup`
recurring *args:
    @{{scripts}}/recurring.py {{args}}

# Run a command string through the Bash guard hooks by hand (harnesses without them): guard-check -- '<cmd>'
guard-check *args:
    @cd "{{invocation_directory()}}" && "{{repo}}/.helen/skills/remote/guards-without-hooks/scripts/guard_check.py" "$@"

# Several files/ranges/dirs in one call, a header each: show [-n] path[:A-B]...
show *specs:
    @cd "{{invocation_directory()}}" && "{{scripts}}/show.sh" "$@"

# Rename Python variables by syntax tree; find keyword callers of renamed parameters: rename-names list|rename|callers
rename-names *args:
    @cd "{{invocation_directory()}}" && "{{scripts}}/rename_names.py" "$@"

# `just preflight`, steps run concurrently, one line each; a failing step's tail
preflight-brief:
    @"{{scripts}}/preflight-brief.py"

# Wait for CI, check that a PR can land, and print the ask: ship-ready <pr> [--feedback KEY]
# (script from helen, settings in .helen/config.toml; it changes nothing)
ship-ready pr *args:
    @cd "{{invocation_directory()}}" && python3 "{{repo}}/.helen/skills/remote/ship/scripts/ship.py" ready "$@"

# On a yes only: check again, merge the head ship-ready showed, clean up: ship-land <pr> --head <commit>
ship-land pr *args:
    @cd "{{invocation_directory()}}" && python3 "{{repo}}/.helen/skills/remote/ship/scripts/ship.py" land "$@"

# Mechanical checks of the mdBook (links, anchors, SUMMARY, stale dates and counts): check | prose
book-lint *args:
    @"{{scripts}}/book_lint.py" "$@"

# A built mdBook as one self-contained HTML file: book-render <mdbook-output-dir> <dest.html>
book-render *args:
    @"{{scripts}}/book_render.py" "$@"

# Docs that cite files changed after their date, ranked (helen's doc_drift.py): stale-cites [--top N] [--json]
stale-cites *args:
    @cd "{{invocation_directory()}}" && python3 "{{repo}}/.helen/skills/remote/docs-audit-all/scripts/doc_drift.py" "$@"

# A PR's or issue's text with other accounts' words fenced as untrusted: gh-text pr|issue <n> [--max N]
gh-text *args:
    @cd "{{invocation_directory()}}" && "{{scripts}}/gh_text.py" "$@"

# After `git mv`: rewrite links and path mentions repo-wide; REVIEW lines = code to read
move-refs *args:
    @cd "{{invocation_directory()}}" && "{{scripts}}/move_refs.py" "$@"

# Commit exactly these paths, message on stdin, trailer: commit [--agent X] -- paths
commit *args:
    @cd "{{invocation_directory()}}" && "{{scripts}}/ship.py" commit "$@"

# Open the PR for this branch (push -u if needed): pr <body-file> [--title T] [--edit N]
pr *args:
    @cd "{{invocation_directory()}}" && "{{scripts}}/ship.py" pr "$@"

# Per-task worktrees: new <branch> [<base>] [--root D] | prune [--yes] [--root D]
# (script from helen, settings in .helen/config.toml; --repo R goes before the command)
# Throwaway detached worktrees: scratch <ref> [--root D] [--name N] | reset <path> | drop <path>
worktree *args:
    @cd "{{invocation_directory()}}" && python3 "{{repo}}/.helen/skills/remote/use-a-worktree/scripts/worktree.py" "$@"

# Which flake inputs moved since HEAD; fails if any but <input> did: lock-changes <input> [--from REF]
# (script from helen, settings in .helen/config.toml)
lock-changes *args:
    @cd "{{invocation_directory()}}" && python3 "{{repo}}/.helen/skills/remote/new-flake-input/scripts/lock_changes.py" "$@"

# Every commit that added or removed a piece of text, through renames: find-change '<text>'
# (script from helen)
find-change *args:
    @cd "{{invocation_directory()}}" && python3 "{{repo}}/.helen/skills/remote/git-archaeology/scripts/find_change.py" "$@"

# Check that a handoff leaves nothing behind: check-handoff --title T [--leave PATH] <note-file>
# (script from helen, settings in .helen/config.toml; it pushes and opens nothing)
check-handoff *args:
    @cd "{{invocation_directory()}}" && python3 "{{repo}}/.helen/skills/remote/handoff/scripts/check_handoff.py" "$@"

# Check a drafted issue and print the command that files it: check-draft --title T [--label L] <body-file>
# (script from helen, settings in .helen/config.toml; it files nothing)
check-draft *args:
    @cd "{{invocation_directory()}}" && python3 "{{repo}}/.helen/skills/remote/propose-issue/scripts/check_draft.py" "$@"

# preflight-brief on each commit, throwaway worktrees: preflight-each [--jobs N] [<range>]
preflight-each *args:
    @cd "{{invocation_directory()}}" && "{{scripts}}/preflight-each.py" "$@"

# Fetch, then branch/dirty/commits/diff-stat vs origin/experimental and the PR: where [<pr>]
where *args:
    @cd "{{invocation_directory()}}" && "{{scripts}}/where.py" "$@"

# What applies to these paths (default: this branch's diff): lessons [<path>...] [--command C]
lessons *args:
    @cd "{{invocation_directory()}}" && "{{scripts}}/lessons.py" "$@"

# durandal suspend cycles whose drive power-cycle delta marks a hang: debug-suspend-hangs [--dir D] [--all]
debug-suspend-hangs *args:
    @"{{scripts}}/debug_suspend_hangs.py" "$@"

# Fence third-party text (strip hidden chars, cap, label as data): cmd | untrusted --source NAME
untrusted *args:
    @"{{scripts}}/untrusted.py" "$@"

# Journal for named units, fenced as third-party text, no unfiltered reads: journal --unit U | --kernel [--since/--until T] [--grep P] [--lines N]
journal *args:
    @"{{scripts}}/journal.py" "$@"

# Docs ranked by commits to the paths they cite since their date: doc-drift [--top N]
# (script from helen, settings in .helen/config.toml)
doc-drift *args:
    @cd "{{invocation_directory()}}" && python3 "{{repo}}/.helen/skills/remote/docs-audit-all/scripts/doc_drift.py" "$@"

# Split every doc into N balanced groups, siblings together; exit 1 if any lost: doc-partition [--agents N]
# (script from helen, settings in .helen/config.toml)
doc-partition *args:
    @cd "{{invocation_directory()}}" && python3 "{{repo}}/.helen/skills/remote/docs-audit-all/scripts/doc_partition.py" "$@"
