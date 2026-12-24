# Shared skills in `NireBryce/helen`: plan

_Last modified: 2026-12-24_

Written 2026-12-14. Delete this note when every plugin in "Plugin split" has
moved to `NireBryce/helen` and this repo installs it from there, or when the
user drops the plan. Trackers: [nixos-configs#722](https://github.com/NireBryce/nixos-configs/issues/722)
and [helen#1](https://github.com/NireBryce/helen/issues/1). The pick-up issue is
[nixos-configs#730](https://github.com/NireBryce/nixos-configs/issues/730).

## What it is

Skills are developed here and copied by hand into other repos, generalizing
each copy. That duplicates the work and the copies drift. The plan is to make
`NireBryce/helen` the home of the generic skills, published as a Claude Code
plugin marketplace, and to leave in each repo only the facts that repo owns.
`helen` is public, so other people can install the plugins.
It was named `hellen` until 2026-12-24; older commits and PRs use that name.

As of 2026-12-24 the `agent-workflow` plugin, `use-a-worktree` with its
script, and the sync tool are on `helen`'s `main`
([helen PR 2](https://github.com/NireBryce/helen/pull/2)). This repo uses
`use-a-worktree` from there, through `just helen sync`.

## Decisions already made

These came from the discussion that produced this note; do not reopen them
without the user.

- Skills are shared through a public repo, not through local files.
- **Tool-level traps move with the skill.** A trap that comes from how a tool
  works (flakes ignore untracked files, `${...}` interpolates inside `''`
  strings, `cmd | tail` hides a failing `cmd`) is true in every repo that uses
  the tool. The user's repos all use flakes and dev shells, so these stay as
  plain statements in the shared skill.
- **Repo-level facts stay here.** The landing branch, `just` recipe names and
  argument order, which hosts wipe `/root`, `just agent` helpers and the
  wiki and lesson cross-references describe this repo only.
- **Split by domain, not one bucket.** A repo installs only the plugins it
  uses.

- **`helen` is a base repo** (2026-12-24). The user starts agents in a `helen`
  checkout and they work on other repos from there. A sync command also copies
  chosen skills into a repo, for sessions that start in that repo.
- **Each repo has a config folder**, `.helen/` or `.agents/.helen/`
  (2026-12-24). It holds `config.toml`, `skills/remote/` (exact copies from
  `helen`), `skills/extensions/<name>.md` (this repo's additions to a shared
  skill) and `skills/local/` (skills only this repo has).
- **An extension is read when the skill runs** (2026-12-24). It is not merged
  into the copy, so a copy can be checked against its hash.
- **Scripts move with their skills** and are a core part of `helen`
  (2026-12-24), including ones an agent has to drive.

## Layering rule

A shared skill holds the mechanism and the order of steps. Its first step is
"read the target repo's extension", so an agent cannot skip it. The extension
fills in the values (branch name, recipe names, paths). A value a script needs
goes in the `[<skill name>]` table of `config.toml` instead.

Test for a line: if it stays true and useful in a repo that has never seen this
one, it is shared. If it records a failure that happened here, it stays here.

A shared skill without an extension must still work, with the generic default
and a one-line note that no local conventions were found.

## Plugin split

Confirmed by the user on 2026-12-24. Each `SKILL.md` is re-read before it
moves, and its place can change then.

| Plugin | Skills |
| --- | --- |
| `agent-workflow` | `use-a-worktree`, `ship`, `handoff`, `propose-issue`, `suggest-features`, `review`, `boyscouting`, `boyscouting-all`, `agent-scripts`, `guards-without-hooks`, `new-skill`, `fact-hygiene`, `investigate-bug`, `git-archaeology`, `planted-defects`, `task-report` |
| `nix-flakes` | `new-flake-input`, `home-manager-dotfiles`, `new-package`, `package-platform-support`, `impermanence-initrd`, `plasma-manager`, plus the Nix traps in `.agents/rules/nix.md` |
| `docs-hygiene` | `wiki-sync`, `new-wiki-page`, `wiki-fact-check`, `wiki-concepts`, `wiki-history-sweep`, `docs-audit-all`, `book-fact-check`, `trim-docs`, `trim-history`, `explain-tricky-code` |
| `secrets-sops` | `secrets-hygiene`, `low-side-secrets`, `triage-flagged-secrets` |
| stay here | `new-host-config`, `new-homelab-service`, `new-tailscale-service`, `maintenance-schedule`, `keybinding-cheatsheet`, `cod-completions`, `new-flake-module` (about dirs-as-categories and this repo's recipes), `comment-wrap` (wraps `just comment-wrap`) |

The `extract-agent-tooling*` and `extract-nix-tooling*` skills exist to find
what belongs in a shared repo. Once `helen` exists they point at it, and
`_loose-ends/extraction-candidates/` becomes the migration list.

## The move skill

A new skill, provisionally `extract-skill-to-helen`, does the move itself:
split a skill into its shared and repo layers, scrub it for a public repo,
write the thin repo layer, repoint references, and install it somewhere to
test. The `extract-*` skills find and record candidates; this one moves them,
so they end by pointing at it and it does not overlap them. It is a skill, not
a script, because the shared-or-local call on each line needs judgment.

It is written after two pilots, not before. The split rule is still untested:
it has been argued only in the abstract, and the open design questions below
(how a repo layer is declared, how same-name skills resolve) change what the
skill tells an agent to do. Its steps are the decisions made in the pilots,
plus a scrub checklist. It stays useful after the airlift, because skills keep
being developed here and each generic one needs the same move.

## What the pilots showed

These are the inputs for the move skill, from `use-a-worktree` and
`new-flake-input` (2026-12-24).

- The layering rule sorted every line of both skills. What stayed here was
  recipe names, file paths, one input's details, and lesson numbers.
- A step that reads the same thing every time became a script
  (`lock_changes.py`). A script needs its settings in `config.toml` and a
  recipe here, because the recipe is what a permission prompt shows.
- Running each claim about a tool before writing it into the shared skill found
  one trap the skill had missed: Nix only warns about a misspelled `follows`.
- Before moving a skill, compare the copies in the other repos. The two
  `worktree.py` versions each had something the other lacked.
- After syncing, grep this repo for the skill's name, its script's name and its
  test file's name. The checks find a missing path, and a lesson whose Home is
  the skill, but not prose that describes the old behavior.

## Design questions

1. **Delivery here: settled.** `helen.py sync` copies the skills in, and the
   copies are committed. Project settings alone do not work: on 2026-12-24, with
   Claude Code 2.1.357, a fresh config directory loaded no plugin from a repo's
   committed `enabledPlugins`, and the
   [plugin loading docs](https://code.claude.com/docs/en/plugins/loading) say a
   cloud session does not add a repo's marketplaces.
2. **Local iteration: settled.** `helen.py sync --from <helen checkout>`
   copies uncommitted edits, and `check` fails until they are committed.
3. **Name collisions: settled.** Both skills load. A plugin skill is listed as
   `plugin:skill` and a repo skill by its bare name (seen 2026-12-24). A synced
   skill has a bare name, so existing references to it keep working.
4. **polymorph: settled** (2026-12-24). `helen` owns which skills a repo has
   and where they come from. polymorph adapts whatever is in `.agents/` for
   other harnesses and stops storing skills, so `.polymorph/basecamp/` holds
   only `AGENTS.md`, mappings and decisions. Neither tool needs the other. The
   polymorph side is not built: `polymorph manage adopt` has to leave skills
   alone in a repo that uses `helen`, and polymorph's own skills move out of
   its basecamp when it adopts `helen`.
5. **Checks: settled** (2026-12-24). Checks that glob
   `.agents/skills/*/SKILL.md` read through the links, so the index and the
   cross-references keep working. Two things changed for a shared skill: the
   `skill-lessons` check also reads the extension, because a shared skill
   cannot cite this repo's lessons, and preflight runs `helen.py check`. When a
   script moves, its tests move to `helen` too.
6. **Scrubbing.** `helen` is public. Each skill is checked before it moves for
   host names, account names and anything that belongs in the private
   `elly/infra-notes` repo, per `AGENTS.md`.

## To do

1. Done 2026-12-24: the user confirmed the plugin split above.
2. Done 2026-12-24: the marketplace file, the
   `agent-workflow` plugin, the sync tool and a README.
3. Pilot `use-a-worktree`. Done on 2026-12-24: the shared version, and a run
   where an agent started in `helen` used it on a clone of this repo. This
   repo switched to the synced skill and script the same day. Left: do the same
   in factcheck, polymorph and dirs-as-categories, which each have a copy.
4. Done 2026-12-24: the pilot of a skill that carries tool-level traps,
   `new-flake-input` in the `nix-flakes` plugin. This repo uses the synced
   copy. The shared-or-local decisions are a table in
   [helen PR 4](https://github.com/NireBryce/helen/pull/4), and "What the
   pilots showed" below sums them up.
5. In polymorph: make the change design question 4 describes.
6. Write the move skill (see "The move skill") from the pilot notes. Add a
   test case it should catch: a skill with a host name in it that the scrub
   step must flag.
7. Move the remaining skills one plugin per PR, using the move skill and fixing
   it when it gets something wrong. Each PR fixes the wiki pages, `AGENTS.md`
   pointers and `.agents/lessons-map.toml` entries that name a moved skill
   (skill `wiki-sync`).
8. Repoint the `extract-*` skills at the move skill, and
   `_loose-ends/extraction-candidates/` at `helen`.
9. Keep the move skill here, or move it to `helen` if it works in any repo.
   Delete this note, the `_loose-ends/README.md` row for `helen/`, and the
   `wiki/meta/open-threads.md` section.

## Related

- `.agents/rules/agent-config.md`, `.agents/rules/nix.md`
- `_loose-ends/extraction-candidates/agent-orchestration/`
- `wiki/llm-aided-dev/skill-locations.md`
- [polymorph](https://github.com/NireBryce/polymorph)
