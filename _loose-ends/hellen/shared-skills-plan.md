# Shared skills in `NireBryce/hellen`: plan

_Last modified: 2026-12-14_

Written 2026-12-14. Delete this note when every plugin in "Plugin split" has
moved to `NireBryce/hellen` and this repo installs it from there, or when the
user drops the plan. Trackers: [nixos-configs#722](https://github.com/NireBryce/nixos-configs/issues/722)
and [hellen#1](https://github.com/NireBryce/hellen/issues/1). The state at the
end of the first session is in [`handoff-2026-12-14.md`](handoff-2026-12-14.md).

## What it is

Skills are developed here and copied by hand into other repos, generalizing
each copy. That duplicates the work and the copies drift. The plan is to make
`NireBryce/hellen` the home of the generic skills, published as a Claude Code
plugin marketplace, and to leave in each repo only the facts that repo owns.
`hellen` is public, so other people can install the plugins.

As of 2026-12-14 `hellen` holds only a `LICENSE`. Nothing has moved.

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

## Layering rule

A shared skill holds the mechanism and the order of steps. Its first step is
"read the repo layer", so an agent cannot skip it. The repo layer is
`AGENTS.md` plus a rule file, `.agents/rules/<topic>.md`, or a thin skill that
fills in the values (branch name, recipe names, paths).

Test for a line: if it stays true and useful in a repo that has never seen this
one, it is shared. If it records a failure that happened here, it stays here.

A shared skill without a repo layer must still work, with the generic default
and a one-line note that no local conventions were found.

## Plugin split

Sorted from skill names and descriptions only; no `SKILL.md` was re-read for
this. The user checks the sorting before anything moves.

| Plugin | Skills |
| --- | --- |
| `agent-workflow` | `use-a-worktree`, `ship`, `handoff`, `propose-issue`, `suggest-features`, `review`, `boyscouting`, `boyscouting-all`, `agent-scripts`, `guards-without-hooks`, `new-skill`, `fact-hygiene`, `investigate-bug` |
| `nix-flakes` | `new-flake-input`, `new-flake-module`, `home-manager-dotfiles`, `new-package`, `package-platform-support`, `impermanence-initrd`, `plasma-manager`, `comment-wrap`, plus the Nix traps in `.agents/rules/nix.md` |
| `docs-hygiene` | `wiki-sync`, `new-wiki-page`, `wiki-fact-check`, `wiki-concepts`, `wiki-history-sweep`, `docs-audit-all`, `book-fact-check`, `trim-docs`, `trim-history`, `explain-tricky-code`, `git-archaeology` |
| `secrets-sops` | `secrets-hygiene`, `low-side-secrets`, `triage-flagged-secrets` |
| stay here | `new-host-config`, `new-homelab-service`, `new-tailscale-service`, `maintenance-schedule`, `keybinding-cheatsheet`, `cod-completions` |

The `extract-agent-tooling*` and `extract-nix-tooling*` skills exist to find
what belongs in a shared repo. Once `hellen` exists they point at it, and
`_loose-ends/extraction-candidates/` becomes the migration list.

## The move skill

A new skill, provisionally `extract-skill-to-hellen`, does the move itself:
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

## Open design questions

1. **Delivery here.** Two options, neither tried: declare the marketplace in
   the project's Claude Code settings, or pin `hellen` as a flake input and
   link its skills into `.agents/skills/`. The flake input matches how
   `factcheck` and `polymorph` are consumed. Settings are simpler.
2. **Local iteration.** Skill development happens in this repo. The loop must
   let an edit here reach `hellen` without a manual copy, for example
   `--override-input hellen path:../hellen` while editing.
3. **Name collisions.** Check how a plugin skill and a repo skill of the same
   name resolve, and whether plugin skills get a `plugin:skill` prefix.
4. **Other harnesses.** `polymorph` generates skills and hooks across
   harnesses and is already a flake input here. Decide whether it consumes
   `hellen` or `hellen` replaces part of it.
5. **Checks.** Preflight and `new-skill` assume skills live under
   `.agents/skills/`. Find what breaks when some are absent, and whether
   `just wiki-lint` or `factcheck` read skill files that move.
6. **Scrubbing.** `hellen` is public. Each skill is checked before it moves for
   host names, account names and anything that belongs in the private
   `elly/infra-notes` repo, per `AGENTS.md`.

## To do

1. The user confirms or edits the plugin split above.
2. In `hellen`: scaffold `.claude-plugin/marketplace.json` and the
   `agent-workflow` plugin, with a README that says how to install it.
3. Pilot with `use-a-worktree`, the smallest procedure skill: shared version in
   `hellen`, repo layer here. Install it in a second repo and run it. Report
   the rung reached.
4. Pilot a second skill that carries tool-level traps, such as
   `new-flake-input`, in the `nix-flakes` plugin. Write down each
   shared-or-local decision as it is made.
5. Settle design questions 1 to 3 from the pilots and record the answers in
   this note.
6. Write the move skill (see "The move skill") from the pilot notes. Add a
   test case it should catch: a skill with a host name in it that the scrub
   step must flag.
7. Move the remaining skills one plugin per PR, using the move skill and fixing
   it when it gets something wrong. Each PR fixes the wiki pages, `AGENTS.md`
   pointers and `.agents/lessons-map.toml` entries that name a moved skill
   (skill `wiki-sync`).
8. Repoint the `extract-*` skills at the move skill, and
   `_loose-ends/extraction-candidates/` at `hellen`.
9. Keep the move skill here, or move it to `hellen` if it works in any repo.
   Delete this note, the `_loose-ends/README.md` row for `hellen/`, and the
   `wiki/meta/open-threads.md` section.

## Related

- `.agents/rules/agent-config.md`, `.agents/rules/nix.md`
- `_loose-ends/extraction-candidates/agent-orchestration/`
- `wiki/llm-aided-dev/skill-locations.md`
- [polymorph](https://github.com/NireBryce/polymorph)
