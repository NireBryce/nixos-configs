# Open threads

_Last modified: 2026-12-14_

The repo's loose ends (todos left in code, upstream bugs found here,
undecided design questions) are GitHub issues on this repo, not entries on
this page. Until 2026-10-01 this page listed them as prose, and most of its
edits were status flips; the open ones moved to issues that day. What stays
here is what isn't a tracked item: where to look, and the rule about
third-party write-ups.

> **Condensed version:**
> [open-threads-for-agents.md](open-threads-for-agents.md) — the same
> ground with the narrative stripped out, for an agent (or a human in
> a hurry) loading it mid-task. Both siblings get edited in the same
> change.

## Contents

- [Where the threads are](#where-the-threads-are)
- [Upstream write-ups are not filed upstream](#upstream-write-ups-are-not-filed-upstream)
- [Polymorph](#polymorph)
- [Hellen](#hellen)
- [Not tracked, on purpose](#not-tracked-on-purpose)

## Where the threads are

```sh
gh issue list --repo NireBryce/nixos-configs                     # everything open
gh issue list --repo NireBryce/nixos-configs --label upstream    # bug lives in a third-party project
gh issue list --repo NireBryce/nixos-configs --label question    # undecided, waiting on the user
gh issue list --repo NireBryce/nixos-configs --label pending-setup  # one-time step on a live service
```

**Before starting work on a thread, or investigating a symptom that might
already be one:** `just threads "<keywords>"` searches the issues and
greps `wiki/` and `_loose-ends/bugs-pending-submission/` in one pass
(skill `investigate-bug`). This exists because a ble.sh/carapace bug was
rediscovered from scratch once, at real cost, before it was tracked
([#72](https://github.com/NireBryce/nixos-configs/issues/72)).

Some threads have a note in `_loose-ends/` that holds the state a fresh
session needs: what exists, the decisions already made, and what is open.
The preflight and CI time work
([#703](https://github.com/NireBryce/nixos-configs/issues/703)) is one:
[`../../_loose-ends/2026-12-11-preflight-time-handoff.md`](<../../_loose-ends/2026-12-11-preflight-time-handoff.md>).
`ls _loose-ends/` lists the others; the issue stays the tracker.

The `pending-setup` label is the fleet-side counterpart, explained on
[../homelab/pending-setup.md](../homelab/pending-setup.md).

## Upstream write-ups are not filed upstream

`_loose-ends/bugs-pending-submission/` holds bug reports written up against
third-party projects (nixpkgs, `amd-debug-tools`, Jovian-NixOS, ZCode), each with
an `upstream`-labelled issue here that tracks it ([#444](https://github.com/NireBryce/nixos-configs/issues/444),
[#442](https://github.com/NireBryce/nixos-configs/issues/442), [#443](https://github.com/NireBryce/nixos-configs/issues/443), [#665](https://github.com/NireBryce/nixos-configs/issues/665)). **Neither the file
nor the issue is a reason to file it upstream**: per `AGENTS.md`, filing
outside `NireBryce/nixos-configs` happens only when the user says so
in their own message, for that specific report — not as a
housekeeping pass over this list or the label. Tracking one here is not
working it.

## Polymorph

[polymorph](https://github.com/NireBryce/polymorph) (the cross-harness
hook/skill generator this repo consumes as a flake input) tracks its own
loose ends as issues on its own repo:

```sh
gh issue list --repo NireBryce/polymorph
```

One thing is deliberately not an issue: `polymorph capture --harness
opencode` (it runs the discovery procedure through OpenCode itself) has only
ever been run against stubs. A live run spends the user's coding-plan usage,
so it is the user's to start, after the cost prompt it prints. Until it has
run once, treat the capture driver, and its OpenCode plugin template, as
unverified. The Claude driver is blocked in the tool, with its reason.

## Hellen

[hellen](https://github.com/NireBryce/hellen) is to hold the generic skills
developed here, as a Claude Code plugin marketplace, so they stop being
copied by hand into other repos. As of 2026-12-14 it holds a license, a README
and an `AGENTS.md`, and no plugin yet. The plan, the decisions already made and
the open design questions are in
[`../../_loose-ends/hellen/shared-skills-plan.md`](<../../_loose-ends/hellen/shared-skills-plan.md>).
The state at the end of the first session, and the next step, are in
[`../../_loose-ends/hellen/handoff-2026-12-14.md`](<../../_loose-ends/hellen/handoff-2026-12-14.md>).
Trackers: [nixos-configs#722](https://github.com/NireBryce/nixos-configs/issues/722)
(the effort), [nixos-configs#730](https://github.com/NireBryce/nixos-configs/issues/730)
(the handoff) and [hellen#1](https://github.com/NireBryce/hellen/issues/1).

## Not tracked, on purpose

Notes that have no "done when", so an issue would only sit open:

- Idea placeholders:
  [`../../flake/scripts/script-wishlist.md`](<../../flake/scripts/script-wishlist.md>)
  (bare headings) and the "things to look into" list ending
  [`../../flake/doc/notes-and-fixes.md`](<../../flake/doc/notes-and-fixes.md>).
- Self-hosted booking (Easy!Appointments vs LibreBooking) was compared
  2026-08-24 and not pursued: neither is in nixpkgs or has a NixOS module,
  and both are PHP apps wanting a writable install dir. The write-up is
  in git history (`claude cave/`, removed 2026-09-01).
- **User split, not yet started.** `elly` is deliberately the experimental
  user — everything lands there first. Plan: move what's really
  user-package material onto `nire`, then, once the config has stabilized,
  give anything that doesn't need direct human invocation its own account,
  so a misbehaving program running as one of those users doesn't inherit
  all of `elly`'s authority. See
  [../config-structure/categories/elly.md](../config-structure/categories/elly.md#elly-as-the-experimental-user).
