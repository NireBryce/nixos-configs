# `flake.lock` updates

_Last modified: 2026-12-26_

A weekly automated bump opens a PR updating every input in `flake.lock`
(nixpkgs included), and the PR merges by itself once CI passes. No host
changes until its next switch, so the review happens there: an input bump can
change what hosts build and boot, including the hosts that wipe `/root` at
every boot. The bump is the
[DeterminateSystems/update-flake-lock](https://github.com/DeterminateSystems/update-flake-lock)
GitHub Action, SHA-pinned like every action here, running
Mondays 09:00 UTC plus on-demand `workflow_dispatch`. The workflow file is
written by [helen](https://github.com/NireBryce/helen) from
`[actions.update-flake-lock]` in `.helen/config.toml`; `just helen check`
fails on an edit to it.

## Contents

- [The weekly run](#the-weekly-run)
- [The note in `just build`, `boot` and `switch`](#the-note-in-just-build-boot-and-switch)
- [Where the GitHub credential lives](#where-the-github-credential-lives)
- [Explored, not shipped: building on cube before proposing](#explored-not-shipped-building-on-cube-before-proposing)
- [History](#history)
- [See also](#see-also)
## The weekly run

`.github/workflows/update-flake-lock.yml` checks out `experimental`
explicitly — the trunk landing target; `main` is promotion-only — runs
`nix flake update` through the action, pushes the `update_flake_lock_action`
branch, and opens a `chore: update flake.lock` PR against `experimental`.
Before anything else it preflights the credential against the GitHub API:
a missing, revoked, or expired token hard-fails the run before any nix
work; a token within 30 days of expiry warns and keeps going. Either case
lands in a reusable issue titled `update-flake-lock: weekly lock PR needs
attention`, because a red scheduled run only emails the repo owner.

The PR merges by itself (since 2026-12-26, #843): the workflow asks GitHub to
merge it once the check that the `experimental` ruleset requires has passed. CI
(`nix flake check + module tree`) *evaluates* every host toplevel on the PR, but
nothing builds it, so a bump that does not build or boot can land on
`experimental`. Run `just baseline` and a real `just build` on a host before you
switch it. See §§36–37 of
[../agent-lessons-learned.md](../agent-lessons-learned.md) for why that
distinction matters. `main` still moves only by promotion.

A PR whose check fails stays open, and no issue says so: a lock PR that is open
the day after a run needs a look. To hold an update back, turn off auto-merge on
its PR before the check passes.

By hand: `just update` (`nix flake update`, then `just check`), or
`just update-boot` (`nix flake update`, then `just boot`) to stage it for the
next reboot without activating anything. A lock update is what moves glibc,
and **switching across a glibc version change breaks login and unlock for
everything started before the switch** — the lock screen loops on every
resume and SDDM's greeter crash-loops (nire-durandal, 2026-10-05/06, 2.42 →
2.44). `just switch` warns when that would happen
([`glibc-guard.sh`](../../flake/scripts/glibc-guard.sh) has the mechanism);
after a lock PR lands, `just boot` and a reboot avoid it entirely.

## The note in `just build`, `boot` and `switch`

Each command says, before and after the build, which inputs a `git pull`
brought since this host last switched or booted:

```
flake.lock last changed 2026-12-26 02:00 (17 hours ago) in fa6c78ad.
  2 inputs moved since the last switch or boot here (2026-12-20):
    home-manager  2026-12-18 -> 2026-12-26
    nixpkgs       2026-12-10 -> 2026-12-24
```

It compares with a copy of the lock that the last successful `just switch` or
`just boot` saved, so the first run gives only the date. A rollback is not saved;
`just diff-deployed` compares with what is running. An input that comes from
another place than before is marked `SOURCE CHANGED`. The note is a reminder, not
a security check: the header of
[`lock_note.py`](../../flake/scripts/lock_note.py) says why.

## Where the GitHub credential lives

The repo secret **`FLAKE_LOCK_TOKEN`** — a fine-grained PAT scoped to this
repo (`Contents: read/write`, `Pull requests: read/write`). A PAT, not
`GITHUB_TOKEN`, for three reasons: a
`GITHUB_TOKEN`-opened PR does not trigger this repo's `pull_request`
workflows and the `experimental` ruleset requires them; the repo-wide
"Allow GitHub Actions to create and approve pull requests" switch stays
off; and the token structurally cannot approve its own PRs. Being an
Actions secret, it is write-only — GitHub never lets the value be read
back, so rotation means minting a new one and re-setting the secret. It was
minted 2026-09-13 and updated 2026-09-14, expiry **2027-09-12**, proven
working end to end by lock PRs
[#308](https://github.com/NireBryce/nixos-configs/pull/308) and
[#333](https://github.com/NireBryce/nixos-configs/pull/333) both merging.
Expiry and rotation bookkeeping:
[maintenance-schedule.md](maintenance-schedule.md) item 10.

## Explored, not shipped: building on cube before proposing

[#205](https://github.com/NireBryce/nixos-configs/issues/205) proposed
moving this job to a timer on cube so the bump would be **built** on real
hardware before its PR was opened — the runner can only evaluate. It was
implemented fully in 2026-09-16 (a `flake-lock-bump` timer, its own
`homelab/lock-bump/` category, authentication via elly's existing `gh`
login on cube) and reverted the same day, before cube ever switched onto
it: the fleet stayed on the hosted action. The closing comment on #205 has
the exploration summary; the work itself is in git history at merge
`e887d55b` (reverted by `ea8d78c1`). The one verified finding worth
keeping: building cube's own toplevel before proposing is mechanically
trivial whenever it's wanted — nothing about the hosted workflow prevents
a human running `just build` after a lock PR appears, which remains the
stronger check this page already recommends.

## History

Three commits to make the workflow work: `0e533ac9` opened no PR at all
(GITHUB_TOKEN plus the repo-wide create/approve setting), `fc0145d2` leaned
on that setting and was reverted for it, `6fe9fb5c` took the PAT route and
made expiry fail loudly. First success 2026-09-13/14 (#308); issue #219
tracked the mint-store-verify loop.

The actions floated on `@main` until 2026-09-08. The first scheduled run
(2026-09-07) pushed the branch and then failed with "GitHub Actions is not
permitted to create or approve pull requests".

This repo had its own copy of the workflow until 2026-12-26. Its job had write
access to contents, pull requests and issues. helen's has one job for each, and
only the last can write, to issues. The old header is in git: `git show
27b4b9e3:.github/workflows/update-flake-lock.yml`.

## See also

- [maintenance.md](maintenance.md) "Lockfile updates" — the run story in
  the upkeep context.
- [maintenance-schedule.md](maintenance-schedule.md) item 10 — the
  credential's ledger entry.
