# Conventions & workflow

_Last modified: 2026-12-29_

## Contents

- [Commands](#commands)
- [Landing changes on `experimental`](#landing-changes-on-experimental)
- [The GitHub repo was renamed; a checkout's `origin` doesn't follow](#the-github-repo-was-renamed-a-checkouts-origin-doesnt-follow)
- [Style](#style)
- [Fix snippets & one-offs](#fix-snippets--one-offs)

## Commands

`just` recipes (root `.justfile`, work from anywhere) — full list in
[`../../CLAUDE.md`](../../CLAUDE.md)'s Commands section. The ones worth knowing
exist: `just check`, `just modules` (the only static check that means
anything on darwin), `just wiki-lint` (checks this wiki's own "Imported by"
claims and generated category tables and counts against the real module tree — added
2026-08-27, as wiki/meta/scripts/check_docs.py; extracted 2026-10-30
into the factcheck flake input; part of `preflight` since 2026-09-28),
`just available <pkg>` / `--duplicates`, `just build`/`boot`/`switch`
(dispatch per host class via `scripts/rebuild.sh`), and the
hardware-only, read-only `just baseline` / `hm-collisions` /
`diff-deployed` / `root-drift` / `home-drift`.

`host` derives from `hostname`; override with `just host=<name> <recipe>`
(the override goes *before* the recipe name — `just build host=…` is parsed
as a second recipe, not a flag, and errors).

## Landing changes on `experimental`

Skill `ship` (`.agents/skills/ship/SKILL.md`, from helen, with
`.helen/skills/extensions/ship.md`) — branch → PR → one
confirmation covering both → merge → delete-branch (two asks until
2026-09-05). The mechanical steps are `just agent commit`, `just agent
preflight-each`, `just agent pr <body-file>`, `just agent ship-ready <pr>`
and `just agent ship-land <pr> --head <oid>`. Only for work
headed to `experimental`; pushing a topic branch is just a push. "Push" in
conversation means this flow, not a direct trunk push. Redirected from
`main` to `experimental` 2026-08-25; on 2026-09-03 `experimental` became
the default branch (the PR/check ruleset follows the default branch), and
`main` became the promoted known-good — it moves only via a PR from
`experimental` after hardware verification ("promote to main"). Naming a
branch outright means push directly there, except `main`.

## The GitHub repo was renamed; a checkout's `origin` doesn't follow

The repo is `NireBryce/nixos-configs` (renamed from `NireBryce/nixos`
before 2026-08-24). GitHub's redirect means `git push`/`pull`/`fetch` on the
old URL keep working silently forever — a checkout's `origin` can point at
the pre-rename URL with nothing erroring; the tell is `This repository
moved...` on every push (noticed here 2026-08-31).

Check with `git remote -v`. To fix it, write the full path of the checkout
into the command. Without the path, it changes the repository of whatever
folder the terminal is in, and the git guard denies it to an agent:

```sh
git -C /full/path/to/nixos-configs remote set-url origin https://github.com/NireBryce/nixos-configs.git
```

Nothing breaks by leaving it — courtesy, not a bug with consequences.

## Style

- **[module-style-guide.md](module-style-guide.md)**
  — the full conventions doc for `flake/modules/`.
- **Renames** — when a rename makes the old name ungreppable, say what it
  was on the declaration (`boot-durandal.nix`, `enable-home-manager.nix` are
  the worked examples).
- **Stranded comments** — a bug recorded in a comment stays in the file even
  after the fix lands; nobody reads `git log`, the comment is what the next
  editor sees. If a later change stands a comment (the code it described is
  gone, the name it explained has changed), move it to a `history` heading
  at the bottom rather than deleting it — written to stand alone (dates,
  mechanism, what was tried, outcome), but compressed like every other
  comment: facts kept, narration cut.
- **Don't bury Python inside bash** — a little Python in an otherwise-shell
  script goes in `flake/scripts/` as a real `.py` file; mostly-Python
  work is written as Python outright (`modules.py` is the precedent). Grew
  out of a package-availability checker that shipped both bugs this
  shape invites (env vars read where argv was expected, a mangled line
  nothing highlighted).
- **Agent scripts** — agents generalize command patterns they keep
  re-typing into scripts under `.agents/scripts/`, dispatched through the
  just module `.agents/scripts/agent.just` so `just agent` lists them apart
  from the main recipes (added 2026-09-29). Any language; the rule above
  doesn't bind there. Evidence that a pattern recurs comes from
  `just agent recurring`, which mines agent history (Claude Code
  and other agent harnesses) for command fragments agents re-type across sessions,
  merged across hosts through the private forge repo
  `elly/agent-command-log` (shapes and hashed session ids only; each host
  runs `just agent recurring export` at ship time, `setup` once). Skill
  `agent-scripts`. Extracted so far: `just agent show` (several
  files/ranges, a header each), `just agent preflight-brief` (preflight,
  steps concurrent, one line each), `preflight-each` (that, per commit;
  `--jobs N` for larger ranges, `just check` cached per `flake/` tree), ship's
  `commit`/`pr`/`ship-ready`/`ship-land`, `worktree new`/`prune`
  (skill `use-a-worktree`), and `where [<pr>]` (fetch, then branch,
  dirty paths, commits and diff stat against `origin/experimental`, and
  the PR). The report's JUST section counts sessions per recipe, so a
  helper's adoption is measurable; Claude Code's SessionStart hook lists
  the helper names.

## Fix snippets & one-offs

**[`../../flake/doc/notes-and-fixes.md`](<../../flake/doc/notes-and-fixes.md>)** —
a grab-bag, not organized by topic:

- `SteamTinkerLaunch` workarounds (external gist link).
- `programs.command-not-found.enable = lib.mkForce false;` — thought to be
  redundant now that `nix-index-database` is in the flake.
- A pure-vs-impure `nixos-rebuild dry-build -vvv` + `diff -y` trick for
  finding where a build depends on impure state.
- Several `boot.kernelPackages` / `musnix.kernel.packages` override
  patterns, pinning to specific kernel versions/sources.
- `environment.pathsToLink` note (what controls what lands in
  `/run/current-system/sw`).
- Stale command reminders from before `just` existed (`nh os switch`,
  `nh home switch` by hand) — corrected inline in the file: there's no
  separate `nh home switch` step now, HM applies as part of the system, use
  `just switch`.

See also [../meta/traps-and-skills.md](../meta/traps-and-skills.md) for the two traps
general enough to live inline in `CLAUDE.md` rather than in a skill.
