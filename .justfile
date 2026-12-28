# Recipes work from anywhere in the repo.
#
# This file is an interface, not a home for logic. Anything with a conditional,
# a pipeline or a reason worth explaining belongs in flake/scripts/ --
# where it can be run directly, and where the explanation sits next to the code
# it explains rather than in a recipe body nobody reads. Recipes should stay
# one line of dispatch plus the one-line summary `just --list` shows.
#
# `just` runs recipes from the directory holding this justfile, which is the
# repo root -- and the root has no flake.nix. Every recipe therefore has to
# point at flake explicitly; `.#` would resolve against the root and fail.
#
# Note that `just --list` shows only the LAST comment line above a recipe, so
# each one gets a single-line summary and any detail goes in the script.

flake   := justfile_directory() / "flake"
scripts := justfile_directory() / "flake" / "scripts"
user    := "elly"

# Default to the machine you are standing on, when that is one of the hosts.
#
# This used to be a flat "nire-durandal", which meant a plain `just build` on
# tenacity spent an hour building the wrong machine and said nothing about it.
#
# Derived from the host configs on disk rather than a hardcoded list of
# hostnames: `nire-tenacity` -> host-config/tenacity-configuration.nix. A third
# host is picked up by existing, with no edit here -- which matters, because
# the failure mode of forgetting is the silent wrong-machine build this exists
# to prevent. Anywhere with no matching config -- the darwin laptop, a
# container -- it falls back to durandal, as before.
#
# Overriding is unchanged and the assignment still goes BEFORE the recipe name:
#     just host=nire-durandal build
# `just build host=nire-durandal` is not a variant of that; just reads it as a
# second recipe name and errors.
host := `machine=$(hostname); [ -e "flake/modules/host-config/${machine#nire-}-configuration.nix" ] && echo "$machine" || echo nire-durandal`

_default:
    @just --list

# Agent-written helpers for recurring lookups: `just agent` lists them
mod agent '.agents/scripts/agent.just'

# What helen writes (github.com/NireBryce/helen): check | sync [--all] [--update].
# `sync --all --update` moves everything to helen's newest commit
helen *args:
    @python3 .helen/helen.py {{args}}

# What is due here: newer files in helen, old dates, open pull requests (skill repo-status; network, or `--offline`)
repo-status *args:
    @python3 .helen/skills/remote/repo-status/scripts/repo_status.py {{args}}

# `nix flake check --all-systems --no-build`; the script retries once on
# CI's known secrets.yaml store race and on nothing else (its header).
# Evaluate every output without building anything -- the real check
check:
    @{{scripts}}/flake-check.sh {{flake}}

# Checks the evaluation cannot report: untracked .nix
# files, option declarations outside a -options.nix file, and drift between the file-only reading wiki-lint uses and the
# evaluated graph (flake/scripts/modules.py says why each exists; orphans are `just check`).
modules:
    # Platform independent, so this is the one check that means anything on darwin.
    cd {{flake}} && python3 scripts/modules.py check modules

# Tests for modules.py: builds throwaway trees and documents with each kind
# of drift and an orphaned scaffold, and asserts each check fires.
# Pure stdlib; runs in preflight and CI
modules-test:
    python3 {{scripts}}/tests/test_modules.py

# Fail if ~/.ssh holds unencrypted private keys (the script header has the
# mechanism and the per-run suppression variable)
ssh-key-check *args:
    @{{scripts}}/ssh-key-check.sh {{args}}

# End to end: `nix flake check --no-build` fails on an orphan (checkOrphans = "eval")
orphan-gate-test:
    # Every other test here uses canned graphs or a stub nix, so none could
    # tell "build" (passes under --no-build) from "eval" (fails). This runs
    # the real flake check on a copy of the tree with an orphan added (no
    # control run: the test's header says why). Skips the nix half without
    # nix; runs in preflight and CI.
    python3 {{scripts}}/tests/test_orphan_gate.py

# Generates a real unencrypted keypair and a passphrase-protected one in a
# temp dir, then asserts the gate fails on one, passes the other, honors the
# suppression variable, and never prints key material. Skips without
# ssh-keygen; runs in preflight and CI.
ssh-key-check-test:
    python3 {{scripts}}/tests/test_ssh_key_check.py

# Comment width, the maintenance pass: pure `#` comment blocks wrap at 80
# columns plus the line's indent (rule, and what the autofix will not touch:
# wiki/config-structure/module-style-guide.md "Comment width", skill comment-wrap). No args
# reports over-limit blocks; --fix rewrites the safe subset; --diff previews
comment-wrap *args:
    python3 {{scripts}}/comment_wrap.py {{args}}

# Tests for comment_wrap.py: the lexer vs `''`-string shell comments and
# `${...}` interps, the moving limit, the exempt shapes, the hand classes.
# Pure stdlib; runs in preflight and CI
comment-wrap-test:
    python3 {{scripts}}/tests/test_comment_wrap.py

# Fails when a Python file has one-character variable names beyond its entry in
# short-names-baseline.json (none for a file not listed there). `list <file>`
# prints each site; `update` lowers the baseline after a cleanup. In preflight
# and CI. Rule: .agents/rules/scripts.md
short-names *args:
    python3 .agents/checks/short_names.py {{args}}

# Fails on the Python lint rules F401 F541 F841 E702 E731 (via ruff) and on
# trailing whitespace in tracked .nix and .py files. ruff comes from the dev
# shell. In preflight and CI. Rule: .agents/rules/scripts.md
py-style *args='check':
    python3 {{scripts}}/py_style.py {{args}}

# Fixture test for py_style.py: a case per rule it must flag, and a clean
# pass. Needs ruff (dev shell); runs in preflight and CI
py-style-test:
    python3 {{scripts}}/tests/test_py_style.py

# Every package in packages-config/ with its one-line description, name first:
# just package-summaries [words...] [--tsv] [--check]. Words keep matching rows;
# --tsv tab-separates; --check fails on a summary that breaks the standard
# (wiki/config-structure/module-style-guide.md "# summary:"). --check is in preflight and CI
package-summaries *args:
    python3 {{scripts}}/package_summaries.py {{args}}

# Fixture test for package_summaries.py: each way a summary can break the
# standard, the output shapes, and the real tree. Pure stdlib; runs in
# preflight and CI
package-summaries-test:
    python3 {{scripts}}/tests/test_package_summaries.py

# Fails when a tracked file has a kaomoji or text face; `message <file>` checks
# a commit message or PR body instead. Faces go in the chat transcript only
# (AGENTS.md, Conventions). In preflight and CI, and in .githooks/commit-msg
no-faces *args:
    python3 .agents/checks/no_faces.py {{args}}

# Fails when a Markdown file names a step of a skill that the skill does not have. From helen; in preflight and CI
step-refs:
    python3 .agents/checks/step_refs.py

# Fails when a skill of this repo changed and its version did not; `just skill-stamps update`
# sets the version and the date at its end. From helen; in preflight and CI
skill-stamps *args:
    python3 .agents/checks/skill_stamps.py --base origin/experimental {{args}}

# Draw the module tree: just module-graph tree|hosts|dot|html [--category X] [--depth N]
# [--categories-only] [--wrap N]. tree/hosts print Mermaid, dot prints Graphviz
# (`just module-graph dot --view hosts | nix shell nixpkgs#graphviz -c dot -Tsvg`).
# html prints the hosts view as an interactive page (`> modules.html`, open it).
# Draws flake.moduleGraph with the flake-module-graph input; where each area
# goes is flake/module-graph.toml.
module-graph cmd *args:
    cd {{flake}} && nix run .#module-graph -- {{cmd}} --flake 'path:.' --config module-graph.toml {{args}}

# Redraw the committed module-layout diagram on wiki/config-structure/architecture.md.
# No check draws it; rebuild.sh (just build/boot/switch) does this too, best-effort.
module-diagram:
    python3 wiki/meta/scripts/wiki_gen.py --diagram

# Scaffold a new module: just add-module <class> <category>/<subdir>/<name> ["one-line description"]
# Class is nixos/homeManager/darwin; the path is relative to flake/modules/
# and must sit inside a category (see skill new-flake-module for why).
# git-adds the file and runs the checks.
add-module class target *desc:
    cd {{flake}} && python3 scripts/modules.py add modules {{class}} {{target}} {{desc}}

# statix + deadnix + an oversized-file check, ratcheted against a committed baseline
lint:
    # Needs statix/deadnix, which live only in the dev shell (`nix develop
    # ./flake`, flake/modules/dev-shell.nix): with-nix-tools.sh re-runs this
    # inside it when they aren't on PATH.
    # A commit can lower the finding count but never raise it -- see
    # flake/scripts/lint.py's own header for why this is a ratchet and not a
    # plain pass/fail, and `just install-hooks` for enforcing it pre-commit.
    cd {{flake}} && scripts/with-nix-tools.sh . python3 scripts/lint.py check

# List the dev-shells/* flake templates `just dev-new` can deploy
dev-list:
    @{{scripts}}/dev-shell.sh {{justfile_directory()}}/dev-shells list

# [no-cd]: a relative <path> means relative to where you ran just, not the repo root.
# Deploy a dev-shells/<shell> flake into <path>: just dev-new rust ~/src/foo [--force]
[no-cd]
dev-new shell path *force:
    {{quote(scripts / "dev-shell.sh")}} {{quote(justfile_directory() / "dev-shells")}} new {{quote(shell)}} {{quote(path)}} {{force}}

# Checks import lists, categories/00-INDEX.md's Index table, hosts.md's host
# table, every `just <recipe>`/skill-name/markdown-link reference, and the
# .sops.yaml enrollment claim -- catches any of those going stale after a
# refactor, a rename, or a re-enrollment. Exits non-zero on a hard finding
# (MISSING/STALE/EXTRA/DIRECTORY/CLASSES/WIPES ROOT/UNKNOWN RECIPE/UNKNOWN
# SKILL/BROKEN LINK/no-Imported-by-section); a REVIEW-only result (heuristic,
# needs a human look -- see the script's own docstring) prints but exits 0.
# Uses patch-id, NOT `git branch --merged` -- this repo rebases on merge, so a
# landed branch's SHAs change and --merged calls it unmerged (which is why 11 of
# them piled up by 2026-09-11). A branch landed by a MERGE commit (#334, the
# ship skill's --merge default) has no commits ahead and no patch-id; it reads
# MERGED on the forge's PR record, never on ancestry alone. `prune` deletes
# the landed ones and never the
# others; args pass through (`just branches prune --yes`, `--no-pr`, `--depth N`).
# Which local branches are fully landed (deletable) vs still holding work
branches cmd="check" *args:
    @{{scripts}}/branches.py {{cmd}} {{args}}

# branches.py's classifier decides what `branches prune` force-deletes with
# `branch -D`; this is the fixture test issue #303 asked for -- the two #300
# misclassifications it covers would each have deleted a real branch, and
# nothing would have caught either. Builds every verdict state in a temp repo
# and asserts the verdicts plus exactly what prune deletes.
# Pure git in a temp repo -- no fleet state; runs in preflight and CI
branches-test:
    python3 {{scripts}}/tests/test_branches.py

# In CI (.github/workflows/check.yml) since 2026-09-09, in `preflight` since
# 2026-09-28 (issue #217's "once green a while"): until then a stale wiki
# count surfaced only as a red PR, minutes after an agent reported it green
# Static check: wiki/ and AGENTS.md claims vs the repo -- in preflight and CI.
# factcheck comes from the factcheck flake input; the wrapper finds it on
# PATH (dev shell), at $FACTCHECK_SRC, or through `nix develop` (its own
# header). The repo-specific checkers and regions: tools/docchecks/, wired
# by factcheck.toml
wiki-lint:
    flake/scripts/factcheck.sh check

# Runs factcheck's own fixture tests with the `factcheck-test` command the
# factcheck input installs (one process per test file). The repo-side plugins
# in tools/docchecks/ are covered by wiki-lint itself plus factcheck's parity
# work; this is the tool's own suite.
# factcheck's fixture tests from the flake input; in preflight and CI
factcheck-test:
    flake/scripts/factcheck-test.sh

# The wiki tables derivable from the repo (hosts.md's, categories/00-INDEX.md's,
# the module counts) live in `<!-- generated:... -->` regions; this rewrites
# them from source. `--check` only reports (wiki-lint's `generated` does the
# same). Details: wiki/meta/scripts/wiki_gen.py's docstring.
# positional-arguments + "$@": arguments reach the script as-is, never
# re-parsed by the recipe's shell line.
# Regenerate the wiki's derived tables; `--check` only reports, `--recent` does only the recent-pages tables
[positional-arguments]
wiki-gen *args:
    python3 wiki/meta/scripts/wiki_gen.py "$@"

# Fixture tests for wiki_gen.py and recent_pages.py; pure stdlib; runs in preflight and CI
wiki-gen-test:
    python3 wiki/meta/scripts/test_wiki_gen.py
    python3 wiki/meta/scripts/test_recent_pages.py

# The concept pages (wiki/concepts/): `rotate` moves the oldest entries of
# recent.md into the glossary once it passes the wiki's word cap; `review`
# and `suggest` are skill wiki-concepts' Haiku passes, which do nothing until
# the user has chosen a route (`--direct`, or `--prompt` for subagents) and
# never call a model in CI; `brief`, `checked` and `swept` prepare inputs and
# stamp dates. The script is helen's, and its docstring has the details;
# wiki-lint checks the pages.
# Rotate, review, suggest or stamp the wiki's concept entries
[positional-arguments]
wiki-concepts *args:
    python3 .helen/skills/remote/wiki-concepts/scripts/concepts.py "$@"

# Fixture tests for the wiki-lint check of the concept pages; pure stdlib; in preflight and CI
wiki-concepts-test:
    python3 wiki/meta/scripts/test_concepts.py

# Fixture tests for the skill-form wiki-lint check (the `**Form:**` line in each SKILL.md); pure stdlib; in preflight and CI
skill-form-test:
    python3 flake/scripts/tests/test_skill_form.py

# Fixture tests for the skill-lessons wiki-lint check (a skill named as a lesson's Home must cite it as §N); pure stdlib; in preflight and CI
skill-lessons-test:
    python3 flake/scripts/tests/test_skill_lessons.py

# Fixture tests for the line numbers in the findings of tools/docchecks/; needs $FACTCHECK_SRC (the dev shell), skips without it; in preflight and CI
docchecks-lines-test:
    python3 flake/scripts/tests/test_docchecks_lines.py

# Fixture tests for the skill-raw-gh wiki-lint check (a skill must not run a raw read of other accounts' text); pure stdlib; in preflight and CI
skill-raw-gh-test:
    python3 flake/scripts/tests/test_skill_raw_gh.py

# Spots a page turning into hand-maintained toil (a stale-prone claim nearby
# things keep forcing edits to) before it becomes another categories/
# 00-INDEX.md-Members-column situation (removed 2026-08-29). Pass args through,
# e.g. `just wiki-churn --top 5` or `just wiki-churn --since "3 weeks ago"`.
# Reporting only, never fails -- ranks wiki/ pages by git-log edit churn
wiki-churn *args:
    python3 wiki/meta/scripts/wiki_churn.py {{args}}

# Deliberately not a factcheck check and not in `wiki-lint`: most
# candidates are a deliberately-kept historical name, an upstream reference,
# or a style-guide-wiki.md example, not an actual bug -- read the script's own
# docstring before treating any hit as one.
# Reporting only, never fails -- backtick file/path mentions with no matching tracked file, heuristic
wiki-stale-refs:
    python3 wiki/meta/scripts/wiki_stale_refs.py

# Sections that read like resolved-incident narrative and may belong in a
# <name>-history.md companion (style-guide-wiki.md, Directory hierarchy).
# Deliberately not in wiki-lint and never fails: what qualifies is a
# judgement no regex makes -- mechanism explained through its discovery
# looks identical and must stay. Expect most hits to be wrong; read the
# skill `wiki-history-sweep` first, whose script this is (from helen). Issue #288.
# Reporting only, never fails -- ranked candidate sections, heuristic
wiki-history-candidates *args:
    python3 .helen/skills/remote/wiki-history-sweep/scripts/history_candidates.py {{args}}

# Where the same prose shows up in two of AGENTS.md / skills / wiki -- the
# mechanical half of "one pointer per fact". Deliberately not in wiki-lint:
# overlap between agent-lessons-learned.md and its agent-lessons-learned/ articles is by
# design, and a shared table may be a fact's one true home -- read the spans.
# Reporting only, never fails -- word-8-gram overlap across the doc layers
wiki-restatement *args:
    python3 wiki/meta/scripts/check_restatement.py {{args}}

# Point git at .githooks/: lint ratchet pre-commit, trailer fixup commit-msg
install-hooks:
    git config core.hooksPath .githooks
    @echo "==> git will now run .githooks/pre-commit and .githooks/commit-msg"

# Fixture tests for the guard hooks (.agents/hooks/ + .githooks/commit-msg):
# synthetic stdin through each, asserting what trips and what passes, plus
# `bash -n` over every hook and a wiring check against .agents/settings.json.
# The guards are pattern-matchers gating safety prompts -- each has already
# gone subtly wrong once in production (the 2>/dev/null sops miss, the jq
# tostring newline bug) and a guard that stops matching protects nothing.
# Fixture tests for the guard hooks; jq required, skips without it; in preflight and CI
guards-test:
    python3 {{scripts}}/tests/test_guards.py

# Named for what it replaced: until 2026-09-29 check.yml listed
# preflight's steps a second time, and this diffed the two lists. CI now
# runs `just preflight` itself, so this holds that in place instead:
# check.yml must call preflight and may run no check of its own beyond
# the CI-only ones, and preflight must keep its floor of anchor checks.
# Also fails when a `{{...}}` would reach a shell unsubstituted through
# preflight-brief.py or offline_checks.py, which CI cannot see.
# CI runs `just preflight`, not a copy of it, or this fails; pure stdlib; in preflight
preflight-mirror-test:
    python3 {{scripts}}/tests/test_preflight_mirror.py

# Every step in flake/scripts/preflight-steps.toml, concurrently, one line per
# step (.agents/scripts/preflight-brief.py). This recipe IS the CI check-set:
# check.yml runs `just preflight`, so a step added to the steps file gates PRs
# with no second edit. `check` forces every host's toplevel and home, darwin
# included (flake/modules/checks.nix). Limits for a small machine:
# PREFLIGHT_JOBS, PREFLIGHT_NIX_JOBS (the script's header lists them).
# wiki-lint + tests + check + modules + lint in one shot -- the ship skill's step 1
preflight:
    @python3 .agents/scripts/preflight-brief.py

# The steps of preflight that need neither nix nor `just`, for a machine where
# they cannot run (a cloud container); .githooks/pre-push runs this there
preflight-offline:
    python3 flake/scripts/offline_checks.py preflight

# Build this host, without activating it
build:
    # Runs on the host itself: no remote builder and no binfmt, so a NixOS host
    # cannot be built from the Mac. nire-lysithea IS the Mac, and builds here.
    # On NixOS it also prints the one-time `retire-old-ssh-sign` reminder.
    # build, boot and switch say when flake.lock last changed, and which inputs
    # moved since the last switch or boot here (lock_note.py). On NixOS they
    # also say whether the temporary devenv override can go (issue 874).
    @echo "==> building {{host}}   (override: just host=<other> build)"
    @{{scripts}}/rebuild.sh build {{flake}} {{host}}

# Build and make it the boot default, activating nothing now
boot:
    # Nothing changes until you reboot deliberately, and the running generation
    # stays in the systemd-boot menu as the fallback. Worth preferring over
    # `switch` for anything touching initrd, the bootloader or impermanence.
    # NixOS only -- nix-darwin has no boot generation; rebuild.sh says so.
    # Also prints the one-time `retire-old-ssh-sign` note while it applies.
    @echo "==> {{host}} will be the boot default on next reboot"
    @{{scripts}}/rebuild.sh boot {{flake}} {{host}}

# Build and activate, applying Home Manager too
switch:
    # HM is integrated on both classes here, so there is no separate
    # `nh home switch` on either. On NixOS it also prints the one-time
    # `retire-old-ssh-sign` note while the old signing script is still wired in.
    @echo "==> ACTIVATING {{host}} now, home-manager included"
    @{{scripts}}/rebuild.sh switch {{flake}} {{host}}

# SSH to another host by short name (durandal/tenacity/cube/lysithea),
# trying LAN mDNS then Tailscale then plain DNS. Each try is a real ssh
# auth probe and records the answered name's host key into ~/.ssh/known_hosts
# (--resolve included) -- see reach-host.sh's SIDE EFFECT note
reach *args:
    @{{scripts}}/reach-host.sh {{args}}

# Package-level diff between what is running and what would be installed
diff-deployed:
    @{{scripts}}/diff-deployed.sh {{host}}

# What this machine is really running -- capture BEFORE switching
baseline:
    # Everything it prints stops being recoverable once the new generation boots
    # and the store is collected. agent-lessons-learned.md §24 covers why that matters; run it
    # with sudo to include the btrfs subvolumes.
    @{{scripts}}/deployed-baseline.sh

# What's on / that no persistence entry covers -- needs sudo, or it says so and exits
root-drift:
    # Everything this lists gets deleted by the impermanence rollback on next
    # boot. Only meaningful on a host that imports `impermanence` -- see
    # CLAUDE.md, Safety.
    @{{scripts}}/root-drift.sh

# Durandal suspend hunt: N cycles of the kernel's pm_test=core descent -- needs sudo, see the hang page
pm-test-core cycles="50":
    @sudo {{scripts}}/pm-test-core.sh {{cycles}}

# Durandal suspend hunt: real S3 cycles at short fixed sleeps, logged to survive a hang: run [--wake rtc|key] | report
[positional-arguments]
debug-suspend-short-sleep *args:
    @{{scripts}}/debug-suspend-short-sleep.py "$@"

# What's in /home that neither /persist nor home-manager covers -- needs sudo
home-drift:
    # The pre-wipe audit for /home: /home is a plain persistent subvolume
    # today, and this lists the real content nothing is backing -- the list
    # to drive to zero (or into persistence entries) before ever wiping home.
    # Read-only, meaningful on every host.
    @{{scripts}}/home-drift.sh

# Which files home-manager will take over, and whether any would collide
hm-collisions:
    # Run before the first switch on a host. Classifies by where each path
    # resolves rather than by whether its leaf is a symlink, which is what makes
    # ~/.config/broot look like a conflict when it is not.
    @{{scripts}}/hm-collisions.sh {{host}} {{user}}

# drvPath of the host toplevel, for before/after comparison
fingerprint:
    # A differing hash does not prove breakage: reordering imports permutes
    # list-valued options like environment.systemPackages. Compare sets too.
    @cd {{flake}} && nix eval --raw \
        .#nixosConfigurations.{{host}}.config.system.build.toplevel.drvPath
    @echo

# What changed in the host's config vs a git ref: `just diff HEAD~1`
diff ref:
    # Says *what* differs when the drvPath moves, which a hash cannot. Evaluates
    # both sides in a throwaway worktree; builds nothing, so it works from darwin.
    @{{scripts}}/diff-config.sh {{ref}} {{host}}

# drvPath of the home activation package
fingerprint-home:
    @cd {{flake}} && nix eval --raw \
        '.#nixosConfigurations.{{host}}.config.home-manager.users.{{user}}.home.activationPackage.drvPath'
    @echo

# Every generated dotfile's attribute name -- run this before `just dotfile`
dotfiles:
    @{{scripts}}/dotfiles.sh {{host}} {{user}}

# A dotfile as home-manager actually generates it: `just dotfile ./.zshrc`
dotfile name:
    @{{scripts}}/dotfiles.sh {{host}} {{user}} '{{name}}'

# Can these packages build on a system, and does Homebrew already install them
# positional-arguments + "$@": arguments reach the script as-is, never
# re-parsed by the recipe's shell line.
[positional-arguments]
available *pkgs:
    # Platform independent, like `just modules`, and defaults to aarch64-darwin
    # because that is the system the answer is usually wanted for. `--all`
    # sweeps every home.packages entry; `--duplicates` reports only the ones a
    # homebrew cask ALSO installs, and says what to do about each. Answers by
    # reading meta.platforms a question that used to be settled by eye, wrongly.
    @{{scripts}}/pkg-availability.py "$@"

# Normalized keybinding cheat sheet per tool (kitty/zsh/bash), repo overrides on top
keybindings *args:
    # Reads the repo's own bindings out of the declaring modules (issue #371),
    # merges them over upstream defaults parsed from an optional input file
    # (pasted docs table, kitty definition.py, bindkey -L, ble-bind dump --
    # format auto-detected), normalizes chord notation, and renders markdown.
    # `just keybindings kitty`, or add an input: `just keybindings zsh dump.txt`.
    # The skill `keybinding-cheatsheet` walks through adding a new format.
    @{{scripts}}/keybinding-cheatsheet.py {{args}}

# Fixture tests for keybinding-cheatsheet.py's parsers and chord normalizer
keybindings-test:
    # A wrong parse reads exactly like a correct one -- the sheet is a claim
    # about what a key does on these hosts -- and the read_repo_* readers are
    # regex-coupled to the declaring modules' exact shapes. Pure stdlib; runs
    # in preflight and CI.
    python3 {{scripts}}/tests/test_keybinding_cheatsheet.py

# Draft / audit / check the cod completion descriptions table (cod-desc.tsv)
cod-desc *args:
    # `draft <cmd>...` runs each command's --help, parses flag descriptions,
    # and prints TSV rows for curation (review before adding to the table --
    # the draft is not authoritative). `audit` compares cod's learned
    # commands against the table (--used adds the atuin/carapace gap
    # analysis). `check` validates the committed table's shape. The whole
    # workflow: skill cod-completions.
    @{{scripts}}/cod-desc.py {{args}}

# Fixture tests for cod-desc.py's parsers, the committed table, and wiring
cod-desc-test:
    # A wrong parse reads exactly like a correct one -- draft rows land in
    # cod-desc.tsv looking authoritative -- and the wiring checks are
    # regex-coupled to blesh.nix's and cod-desc.bash's exact shapes. Pure
    # stdlib; runs in preflight and CI.
    python3 {{scripts}}/tests/test_cod_desc.py

# Live Tab-completion checks (ble.sh + carapace + cod, via terminal-puppeteer)
completion-live-test:
    # Not in preflight: needs an installed ble.sh, cod's per-user daemon,
    # carapace and terminal-puppeteer, and takes ~30s. Each missing
    # prerequisite skips with the fix. Header of the test: why it exists,
    # how it differs from the real shell, COMPLETION_LIVE_DIR.
    python3 {{scripts}}/tests/test_completion_live.py -v

# The safe answer to "which secrets exist?" -- reads the committed
# ciphertext (names are plaintext, values are ENC[...]) and never decrypts,
# so it cannot print a value. This question leaked twice when answered
# with `sops -d | grep` instead (2026-08-26, 2026-09-09). Optional arg: a
# different sops-encrypted file to list.
# List sops secret key NAMES without decrypting: just read-sops-names
read-sops-names *args:
    @{{scripts}}/sops-names.sh {{args}}

# A host's sops recipient key: bare for this machine, a hostname to scan it
# remotely, --pubkey-file <path>, or --updatekeys to re-encrypt secrets.yaml
init-age-key *args:
    # Only ever reads a public key and prints -- does not edit .sops.yaml.
    # See flake/scripts/host-age-key.sh for why, and for the enrollment steps
    # it prints after the key.
    @{{scripts}}/host-age-key.sh {{args}}

# The private-key half of enrolling a USER key as a sops recipient (see
# skill `low-side-secrets`): converts your own SSH key to a native age
# identity at ~/.config/sops/age/keys.txt, the path sops actually reads
# from. Default key: ~/.ssh/id_ed25519. -i <path> for a different one,
# --force to overwrite an existing keys.txt.
init-sops-user-identity *args:
    @{{scripts}}/sops-user-identity.sh {{args}}

# New-machine step: recreate the YubiKey's FIDO2 SSH handle file at
# ~/.ssh/id_ed25519_sk, installing only the credential ssh.nix authorizes
# (not every resident key `ssh-keygen -K` finds). --force to overwrite,
# --fingerprint SHA256:... to pick a different key.
init-ssh-handle *args:
    @{{scripts}}/init-ssh-handle.sh {{args}}

# Fixtures with a stand-in ssh-keygen for the hardware download: only the
# matching credential is installed, nothing is clobbered without --force.
# Skips without ssh-keygen; runs in preflight and CI
init-ssh-handle-test:
    python3 {{scripts}}/tests/test_init_ssh_handle.py

# One-time cleanup: remove the repo-local `gpg.ssh.program` that keeps the old
# hand-made ~/.config/git/ssh-sign in use over the store-path script from
# elly-git.nix. Dry run unless --apply; --remove-script also deletes the old
# script. Repos default to this one; worktrees share a repo's config
retire-old-ssh-sign *args:
    @{{scripts}}/retire-old-ssh-sign.sh {{args}}

# Fixtures in a throwaway HOME and repo: nothing changes without --apply, only
# the old script's path is unset, other values stay. Runs in preflight and CI
retire-old-ssh-sign-test:
    python3 {{scripts}}/tests/test_retire_old_ssh_sign.py

# How tailscale-acl.py reads its API token: as the user first, then `sudo sops`
# with an interactive prompt, never without a terminal. subprocess is mocked;
# pure stdlib; runs in preflight and CI
tailscale-acl-token-test:
    python3 {{scripts}}/tests/test_tailscale_acl_token.py

# Has this already been seen? GitHub issues + wiki/ + agent-lessons-learned.md
# positional-arguments + "$@": arguments reach the script as-is, never
# re-parsed by the recipe's shell line.
[positional-arguments]
threads *term:
    @{{scripts}}/threads.sh "$@"

# Line number of a .nix module's history section -- read only above it when
# browsing for something; editing the module is when the history gets read.
# No history section: silent exit 1. See skill `trim-history`.
# positional-arguments + "$@": arguments reach the script as-is, never
# re-parsed by the recipe's shell line.
[positional-arguments]
history-line file:
    @{{scripts}}/history-line.sh "$@"

# A `# ── title ───…` comment heading at the house width (78):
# just ruled-heading history   /   just ruled-heading --indent 8 "Home Manager"
# positional-arguments: `{{args}}` would be pasted into the shell line
# unquoted, so a title like "aren't" breaks the recipe; "$@" passes it intact.
[positional-arguments]
ruled-heading *args:
    @python3 {{scripts}}/ruled-heading.py "$@"

# After merging a PR whose body says Fixes/Closes/Resolves #N, close any of
# those issues GitHub's keyword silently left open (the #177 failure).
# Refuses to touch anything unless the PR is actually merged.
# Close issues a merged PR's closing keywords missed: just close-fixed <PR#>
close-fixed pr:
    @{{scripts}}/close-fixed.sh {{pr}}

# Deliberately bare -- for findings that need no template, not a replacement
# for the issue templates. --repo is pinned so a fork or renamed remote can
# never file it anywhere but this repo (AGENTS.md's filing rule). desc
# defaults to title itself (just's own default-parameter expression, not a
# bash fallback) so an omitted --desc= just repeats the title as before.
# title and desc are each quoted separately ({{quote()}} per parameter,
# never a raw {{args}} splice) -- an unquoted variadic splice here would
# let a desc containing `$(...)` execute, verified against the fix in
# `just issue`'s own history.
# Open a bare GitHub issue: just issue "title" [--desc="body text"]
issue title desc=title:
    #!/usr/bin/env bash
    set -euo pipefail
    title={{quote(title)}}
    desc={{quote(desc)}}
    body="$desc"
    if [ "$desc" != "$title" ]; then
        case "$desc" in
            --desc=*) body="${desc#--desc=}" ;;
            *)
                echo 'just issue: second argument must be --desc="..."' >&2
                exit 1
                ;;
        esac
    fi
    gh issue create --repo NireBryce/nixos-configs \
        --title "$title" --body "$body"

# Tailnet policy file via API instead of the admin console: get/diff/apply
tailscale-acl cmd *args:
    # Needs tailscale_api_token in secrets.yaml (sops), read with sudo on
    # hosts whose key is the SSH host key: run it from a terminal. See the
    # script's own header. `diff`/`apply` take a local HuJSON file to compare against.
    @{{scripts}}/tailscale-acl.py {{cmd}} {{args}}

# Update inputs, then re-check
update:
    cd {{flake}} && nix flake update
    @just check

# Update inputs, then stage them for next boot -- never a live switch
update-boot:
    # An input update is what moves glibc, and switching across a glibc
    # change breaks login/unlock for running sessions (glibc-guard.sh).
    cd {{flake}} && nix flake update
    @just host={{host}} boot
