# Open threads, for agents

_Last modified: 2026-12-14_

Condensed from [open-threads.md](open-threads.md).

Not a tracker since 2026-10-01; this repo's GitHub issues are.

- **Before investigating any symptom: `just threads "<keywords>"`** —
  issues + `wiki/` + `_loose-ends/bugs-pending-submission/` at once. Skill
  `investigate-bug`.
- `gh issue list --repo NireBryce/nixos-configs [--label <l>]`. Labels:
  `upstream` (bug in a third-party project), `question` (undecided, the
  user's call), `pending-setup` (one-time step on a live service —
  [../homelab/pending-setup-for-agents.md](../homelab/pending-setup-for-agents.md)),
  plus `bug`/`enhancement`/`documentation`.
- Held notes: `ls _loose-ends/`. Preflight and CI time (#703):
  [`../../_loose-ends/2026-12-11-preflight-time-handoff.md`](<../../_loose-ends/2026-12-11-preflight-time-handoff.md>);
  the issue stays the tracker.
- **`upstream` issues and `_loose-ends/bugs-pending-submission/` write-ups
  are never filed upstream** without the user saying so explicitly, in
  those words, for that specific report. Tracking ≠ working.
- New loose end → skill `propose-issue`, not a line here.
- Polymorph (flake input) has its own tracker:
  `gh issue list --repo NireBryce/polymorph`. `polymorph capture --harness
  opencode` has only run against stubs; a live run spends the user's plan
  usage, so the user starts it. Its Claude driver is blocked in the tool.
- Hellen (`NireBryce/hellen`, public) is to hold the generic skills as a
  plugin marketplace; as of 2026-12-14 a license, README and `AGENTS.md`, no
  plugin. Plan:
  [`../../_loose-ends/hellen/shared-skills-plan.md`](<../../_loose-ends/hellen/shared-skills-plan.md>);
  handoff and next step:
  [`../../_loose-ends/hellen/handoff-2026-12-14.md`](<../../_loose-ends/hellen/handoff-2026-12-14.md>);
  trackers nixos-configs#722 (effort), #730 (handoff), hellen#1.
- Not tracked on purpose (no done-condition):
  [`../../flake/scripts/script-wishlist.md`](<../../flake/scripts/script-wishlist.md>),
  [`../../flake/doc/notes-and-fixes.md`](<../../flake/doc/notes-and-fixes.md>)'s
  look-into list; self-hosted booking dropped 2026-08-24 (not in nixpkgs,
  no module, PHP); user split (`elly` -> `nire`, then per-purpose
  accounts) planned, not started.
