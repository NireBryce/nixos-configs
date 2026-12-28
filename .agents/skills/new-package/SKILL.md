---
name: new-package
description: Adds a package to the user environment and verifies it on the target host.
when_to_use: Adding a package to the Home Manager package set, before writing the module.
---

# Adding a package in this repo

**Form:** procedure

## Applies to

- Adding `pkgs.<name>` (or a small handful) to `elly-home-manager` through `flake/modules/packages-config/`. Run it before writing the module: `just modules` and `just check` catch outright collisions, not a wrong category choice.
- The mechanism is the same on NixOS and darwin. Only the platform questions (step 1) and the host that runs the real build (step 4) differ.
- Neighboring tasks have their own skills:
  - platform or Homebrew detail: `package-platform-support`
  - a network service: `new-homelab-service`
  - one module file's mechanics: `new-flake-module` (still applies)
  - a whole host: `new-host-config`

## Why this exists

The checks catch a name collision but not a wrong category or a Homebrew duplicate, and a darwin-only package without a hand guard breaks every Linux host's `nix flake check` and toplevel build. Each step below prevents one of those.

## Before you start

- Do all work in a worktree (`use-a-worktree`).
- Know the package's nixpkgs attribute name, and whether it is a GUI app.

## Steps

### 1. Check platform support

Run `just available <pkg>` and, for a GUI app, `just available --duplicates`. The mechanism and the `obsidian.nix`/`vicinae.nix` examples are in `package-platform-support`.

- **Does nixpkgs build it on darwin?** `drop-unsupported-packages.nix` answers this automatically, on darwin only. Do not restate it with `lib.mkIf (!pkgs.stdenv.isDarwin)`.
- **Does Homebrew already install it?** Never automatic. `--duplicates` finds the overlap; which copy wins is a judgment call.
- **Darwin-only package** (its `meta.platforms` names only darwin, as in `cmux.nix`): wrap `home.packages` in `lib.mkIf pkgs.stdenv.hostPlatform.isDarwin`. Without the guard, every Linux host's `nix flake check` and toplevel build breaks when `buildEnv` forces the unbuildable derivation. This is the one legitimate hand-restated `meta.platforms` fact; read that skill's section first.

### 2. Pick the category by function, not tool family

The category is how the module is found later. `cmux` is a terminal whose description leans on "first-class support for AI coding agents"; it went in `development/tools/ai-tools/` beside `zcode.nix`, not in `terminals/` beside `kitty.nix`. If the category is not obvious, say why in the module comment, as `kitty.nix` and `obsidian.nix` do.

### 3. Write the module

Follow a sibling file. Some categories are flatter than `packages-config/<category>/<tool>/<tool>.nix` (`nix-utils/nvd/nvd.nix`, `terminals/kitty/kitty.nix`, `development/tools/ai-tools/zcode.nix`), so skim the target category first.

```nix
# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{
    homeManager = { pkgs, ... }: {
        # package summary: <tool> -- <what the package is, one line; nixpkgs meta.description is a start>
        home.packages = with pkgs; [
            <tool>
        ];
    };
}
```

- `just add-module homeManager packages-config/<category>/<tool>/<tool>.nix "<description>"` writes the file with a `# summary:` line. The target is a path ending in `.nix`, relative to `flake/modules/`; without the `.nix` it errors with "target must name a .nix file inside a category". In `packages-config/`, rename it to `# package summary:`.
- The `package summary:` line is required: `just wiki-lint`'s `summaries` check fails without it. Say what the package is, not just its name or a URL, so a reader browsing the module does not need to open nixpkgs.
- Wiring is automatic once the category is already included. The file is a member of the category above its folder (`wiki/config-structure/module-files.md`), and `users-config/elly-home-manager.nix` imports the coarse categories (`development`, `editors`, `gui-other`, `linux-utils`, `nix-utils`, `shell-apps`, `terminals`, plus non-package ones). A new category not listed there contributes nothing, so check that file.

### 4. Verify

Each check catches what the earlier ones cannot.

1. `git add -A`. Flakes ignore untracked files.
2. `just modules` reports untracked files, drift and orphans. A repeated name fails evaluation.
3. `just check` evaluates every host across `--all-systems`. It is the only step that catches a darwin-only package on Linux. `just agent preflight-brief` also runs modules, lint, script tests and `just wiki-lint`; a new `.nix` file moves the generated counts table in `wiki/config-structure/module-style-guide-for-agents.md`, so run `just wiki-gen` in the same change.
4. `just lint`.
5. Run a real build, not just eval: `just build` on the host itself. NixOS cannot be cross-built from another machine (no remote builder, no binfmt), and in practice the same holds for darwin outside `nire-lysithea`. Otherwise sync and build over ssh, as step 8 of `new-homelab-service` does for `nire-cube`. Read `nh`'s diff (`ADDED`/`PATHS`/`SIZE`) and confirm the new package is the only thing that moved.
6. Hand `just switch` to the user once the diff looks right; it needs interactive `sudo`.

### 5. Ship

Run `ship`: branch, PR, one combined ask covering the merge and deleting the branch.

## If something fails

- `just wiki-lint` fails in `summaries`: the module has no `package summary:` line (step 3).
- A Linux host's `just check` fails on a darwin-only package: the `lib.mkIf` guard is missing (step 1).
- The package is in the module but not on the host: its category is not imported by `elly-home-manager.nix` (step 3).
- The generated counts table is stale: run `just wiki-gen` (step 4, item 3).

## See also

- `package-platform-support`: platform/Homebrew decision, darwin-only case.
- `new-flake-module`: the module shape, filenames, classes, collisions.
- `wiki/config-structure/module-style-guide.md`: formatting (aligned `=`, no `nix fmt`).

_Version: 1_
_Last modified: 2026-12-15_
