# `nix` — `general-config/nix/`

_Last modified: 2026-11-25_

## Contents

- [Category contents](#category-contents)
- [Imported by](#imported-by)
- [See also](#see-also)

## Category contents

- **`nix-settings/basic-nix-settings.nix`** — the one file in this whole
  repo that declares all three classes deliberately, each slightly
  different, and explains why each differs:
  - `homeManager` — nearly empty. `nixpkgs.config` **cannot** be set from
    Home Manager here: HM is NixOS-managed with `useGlobalPkgs`, which makes
    it *reject* every `nixpkgs.*` option outright rather than silently
    ignore it. The shared `nixpkgs.config` (`flake.lib.nixpkgs.config`, so `allowUnfree`) therefore has to come from the `nixos` block
    below instead, applying to the same shared `pkgs` instance. This also
    means the old `allowUnfreePredicate = (_: true)` workaround for
    upstream Home Manager issue #2942 is gone — if unfree packages start
    failing in home config, that block is the first thing to check.
  - `nixos` — `nix.nixPath`, `nix.settings.trusted-users`/
    `experimental-features`, `nix.settings.allowed-users = [ "@wheel" ]`
    (since 2026-09-26: service accounts don't reach the daemon),
    `nix.channel.enable = false` (paired with
    fixes for `comma` and `nix-index` not wanting channel-based lookups),
    and `nixpkgs.config.allowUnfree = true`. While channels are disabled,
    the activation script `remove-stale-channels` deletes leftover channel
    symlinks (`/nix/var/nix/profiles/per-user/root`, and each user's
    `~/.nix-defexpr` and `~/.local/state/nix/profiles`), which nixpkgs'
    pre-switch check otherwise warns about on every switch.
  - `darwin` — the same shape minus `nix.settings.allowed-users` and
    `nix.channel.enable`; the latter is left out rather
    than guessed at because it isn't confirmed to exist on nix-darwin, and
    channel management matters less on a machine nobody points at
    nixos-unstable by habit.
- **`manconfig/manconfig.nix`** — `homeManager`-only. An `apropos`/`man -k`
  index. Neither built-in option fits: `programs.man.generateCaches` builds
  a `buildEnv` over every `home.packages` entry and reruns `mandb` at
  *build* time, so touching any one of ~126 packages rebuilds the whole
  index; `documentation.man.generateCaches` is system-scoped and would miss
  `/etc/profiles/per-user/<user>/share/man`, where the packages
  worth searching live. `programs.man.generateCaches` had been on only as a
  side effect of fish's `generateCompletions` setting it, and left with fish.
  Instead this module writes `~/.manpath` (one `MANDB_MAP` line pointing the profile's
  `share/man` at `$XDG_CACHE_HOME/man`; the module owns that file, so
  enabling `programs.man.generateCaches` as well would concatenate a
  second map) and a user `mandb` service + weekly timer
  (`mandb --user-db --quiet`, no `--create`, so it updates incrementally;
  `Persistent`, 1h random delay).

## Imported by

Every host. `durandal`, `tenacity` and `cube` import `nix` directly in their own
category list; `lysithea` imports it too, under its `darwin`-class list —
which works precisely because `basic-nix-settings.nix` declares a real
`darwin` block, unlike most modules in this tree. `manconfig.nix` (homeManager-only)
reaches every host, lysithea included, via the shared `elly-home-manager`
bundle (`users-config/elly-home-manager.nix`) rather than through any host's own
category imports — see [../architecture.md](../architecture.md).

## See also

- [macos](macos.md) — the other place platform-specific nix/darwin settings
  live, and the `darwin.primaryUser`/`nix.enable` split with this file.
- [system](system.md) — `home-manager/drop-unsupported-packages.nix`, the
  package-level counterpart to this file's platform-conditional settings.
