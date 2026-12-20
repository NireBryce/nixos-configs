# History & lessons learned

_Last modified: 2026-10-22_

## Contents

- [This repo's own history](#this-repos-own-history)
- [Confirmed-on-hardware facts, and how they were confirmed](#confirmed-on-hardware-facts-and-how-they-were-confirmed)
- [The sibling branch](#the-sibling-branch)

## This repo's own history

- **[../agent-lessons-learned.md](../agent-lessons-learned.md)**
  — "Written by Claude Code, for Claude Code, and largely a record of its
  own mistakes." The main one. §§1–18 the den → flake-parts port, §§19–24
  the first session on real hardware, §§25–31 after it first booted, §32+
  later work on already-booted or newly-added hosts; the page itself files
  them by when they apply, not by era, since 2026-09-29. `CLAUDE.md` has the
  rules this produced; this has the scar tissue behind them.
- **`impermanence-stage1-migration.md` was removed 2026-09-05** — the
  stage-1 migration writeup, moved in from `claude cave/` 2026-09-02; git
  history has the page. Covered from the impermanence angle on
  [../config-structure/impermanence-and-secrets.md](../config-structure/impermanence-and-secrets.md).
- `claude cave/2026-08-09 things to look into eventually.md` (removed
  2026-09-01, no longer a link — still in git history if wanted again) —
  open questions rescued from a deleted `HANDOFF-tenacity.md`, partially
  answered since (handheld stack — Jovian Steam autostart, decky-loader,
  handheld-daemon/adjustor — does work; recorded in `jovian.nix`). The
  one still open is issue
  [#441](https://github.com/NireBryce/nixos-configs/issues/441);
  [#440](https://github.com/NireBryce/nixos-configs/issues/440) was closed as
  dropped 2026-10-07 with the peripherals question unanswered.
- The `old-`/`old-historical-`-prefixed planning and handoff artifacts (the
  den→flake-parts port plan, the durandal/lysithea handoff, and tenacity's
  plan/prompt files) were removed 2026-08-26, their useful content already
  superseded by `agent-lessons-learned.md`, `CLAUDE.md`'s State section, and this
  page. Still in git history if one of them is ever needed again.
- `nire-lego` (a handheld, Legion Go, never built or switched) and
  `nire-installer` (the generic live-USB installer image, generalized
  2026-08-22 from what installed `nire-testbed`) were both removed
  2026-08-27 with their `nireHost/` files and `hosts.nix` entries. Neither
  ever ran on real hardware. The live-USB mechanism (embedded flake,
  patched Calamares, unattended `nixos-install`) isn't disproven, just not
  carried any more — git history has the last version, same as
  `nire-testbed`'s.
- `nire-llm-sandbox` (a qcow2-building `nixosConfigurations` entry run
  persistently as a libvirt VM on `nire-cube`, sandboxing an LLM coding
  agent) was removed 2026-08-28 with its `nireHost/llm-sandbox/` files,
  `hosts.nix` entry, and `virtualization-cube.nix`. Confirmed booted and
  staying up 2026-08-24 (see "Confirmed-on-hardware facts" below);
  [§36](../agent-lessons-learned/36-evaluating-vs-building.md) and [§40](../agent-lessons-learned/40-check-the-resource-not-the-unit.md) cover the bugs its first builds and switch hit. The generator
  it ran on, `VMs/_lib/libvirt-vm.nix`, is kept as unexercised reusable
  infrastructure — see [virtualization](../config-structure/categories/virtualization.md).
- **`claude cave/` itself was retired 2026-09-02.** Its remaining
  files became real wiki pages — [../agent-lessons-learned.md](../agent-lessons-learned.md),
  `impermanence-stage1-migration.md` (since removed — above),
  [../config-structure/module-style-guide.md](../config-structure/module-style-guide.md), and
  `kde-to-wayland-migration.md` (since removed — next entry) — the same
  "index over restatement, except here" shape `wiki/homelab/` pages and
  `categories/shell-config/`'s deep-dives already used, per
  [style-guide-wiki.md](style-guide-wiki.md). The one file that didn't get its own
  page, the cube/`ts-hive` backup plan, was folded into
  [../homelab/backup-runbook.md](../homelab/backup-runbook.md)'s own "Background"
  section instead, since its content was already superseded by
  [../config-structure/categories/backup.md](../config-structure/categories/backup.md) — see that runbook section
  for why. Every reference to a `claude cave/...` path across `AGENTS.md`,
  the skills, and the module tree was repointed in the same change.
- **`wiki/kde-to-wayland-migration.md` was removed 2026-09-05.** Research-stage
  inventory toward moving durandal/tenacity off KDE Plasma onto a Wayland
  tiling WM, moved in from `claude cave/` 2026-09-02; it was never explored —
  no WM chosen, nothing implemented — and its dependency inventory was stale.
  Git history has it if a migration ever starts.

- **The collector's subdirectories-only rule was removed 2026-09-28.** From
  the first version of `dirsAsCategory` (2026-04-11) a category skipped the
  `.nix` files sitting directly in its own directory — a leftover of
  per-subdirectory handles the flake-parts port dropped. It made such a file
  silently reach no host, and forced `bareModulesOf` onto the collector
  once nested categories delegated by name. Both are gone; cube's VM wiring,
  which relied on the rule to stay out of `virtualization`, moved to
  `host-config/cube/cube-vm/virtualization-cube.nix` (the directory was
  `vms/` until 2026-09-29). Why it existed, what was
  checked before removing it, and how it was verified:
  `flake/doc/dirsAsCategory.md`'s History;
  [../config-structure/categories/virtualization-history.md](../config-structure/categories/virtualization-history.md#where-the-vm-wiring-used-to-live)
  for the VM file's side.

- **The shims, the collector and `moduleName` were retired 2026-10-16**
  for the `dirs-as-categories` input: names from filenames, categories from
  the tree's shape, hosts' `includes` by name. Every host's drvPath stayed
  the same. Why: [../config-structure/module-files.md](../config-structure/module-files.md); the shim design:
  `flake/doc/dirsAsCategory.md`.

## Confirmed-on-hardware facts, and how they were confirmed

First boots onto this config, as first-boot records (not current status —
all hosts have switched repeatedly since; what a host is running now is a
live check, see [`AGENTS.md`](../../AGENTS.md)'s State section):

- **tenacity** — booted 2026-08-10, generation 62, systemd stage 1.
- **durandal** — booted 2026-08-14, generation 222.
- **lysithea** — switched 2026-08-12 (generation 52, darwin).
- **cube** — switched 2026-08-23 (plain persistent root, no impermanence).

Both durandal's and tenacity's first-boot `/root` rollbacks were confirmed
by reading the journal and checking the btrfs subvolid actually changed
(607 → 622 for tenacity; 1426 deleted / 1431 mounted for durandal) — not
merely by the machine coming back up. This is the concrete example behind
the repo's own "treat an undated 'verified' as *evaluates*" and "ask 'did
it work before?' first, via `journalctl --list-boots`" rules.

## The sibling branch

**The `flake-parts` branch was deleted 2026-09-08**, along with
`exp-module-cleanup` and `backup-before-flake-parts-happened`. Its two
files worth keeping were salvaged into
[../config-structure/flake-parts-port-notes.md](../config-structure/flake-parts-port-notes.md) first — read that
page, not a `git show origin/flake-parts:…`, which no longer resolves:

- `SESSION-HANDOFF.md` — that branch's own notes on dead ends and
  decisions not to silently relitigate. Its still-live half is that page's
  first two sections.
- `linux-flake/flake-parts-reference.md` — flake-parts machinery reference
  with upstream source backing each claim, re-verified against the current
  pin when it was moved. That page's third section.

The branch tip was `cf9aea42`; both files are still readable there from a
clone that fetched it, until the objects are garbage-collected. The port
mechanics that page left behind were superseded by the port having
happened — see [../agent-lessons-learned.md](../agent-lessons-learned.md) §§1–18, written as
it went.
