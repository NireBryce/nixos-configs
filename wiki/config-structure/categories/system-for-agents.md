# `system`, for agents

_Last modified: 2026-12-07_

Condensed from [system.md](system.md).

`general-config/system/`. Imported whole by every Linux host, **no opt-out for any piece**: anything
that must be optional cannot be filed here (why `virtualization`/`containers` are separate).

## Subdirectories

`base-system-packages/` · `flatpak/` · `font/` · `gaming/` ·
`home-manager/` · `kdeconnect/` · `locale-tz-etc/` ·
`networking/` · `nix-ld/` · `persistence/` · `secrets/` · `security/` · `sound/` · `ssh/` ·
`wayland/` · `xdg/`

`bluetooth/`, `firmware/`, `storage/`, `memory/` moved to
[hardware](hardware.md) (`hardware-config/hardware/`) 2026-10-15.

## The files that matter off-category

| File | Why you'd care |
|---|---|
| `home-manager/enable-home-manager.nix` | *the* NixOS↔HM wiring (`useGlobalPkgs`, `useUserPackages`, `backupFileExtension = "hm-bak"`). Filed here so importing `system` is enough. |
| `home-manager/enable-home-manager-darwin.nix` | the darwin equivalent (same `useGlobalPkgs`, `useUserPackages`, `backupFileExtension`) — what brings packages/dotfiles to `lysithea`. Not anything under `macos`. |
| `home-manager/drop-unsupported-packages.nix` | reads `meta.platforms`/`meta.badPlatforms` and drops what darwin can't build, with a warning. **Don't hand-write `lib.mkIf (!pkgs.stdenv.isDarwin)`.** |
| `secrets/sops.nix` | sops-nix, key path derived from the host's own ed25519 SSH host key. `nixos` class only. |
| `secrets/sops-darwin.nix` | points `SOPS_AGE_KEY_FILE` at the Linux-XDG path; darwin's default lookup is `~/Library/Application Support/...`. |
| `secrets/sops-interactive-key.nix` | oneshot, every boot, converts the host ed25519 key to a native age identity. Unconditional (self-heals on hosts that wipe `/root`). Also sets `EDITOR`/`VISUAL=micro` system-wide and a `security.sudo.extraConfig` `Cmnd_Alias` for `/run/current-system/sw/bin/sops *` with `env_keep += "EDITOR VISUAL"` scoped to it (2026-10-19; was global) — sudo's `env_reset` strips the editor before `sudo sops`; a store-path sops call misses the alias. |
| `secrets/low-side/secrets.yaml` | not a module — `.sops.yaml`-only, keyed to a personal SSH key instead of a host key, no `sops.secrets.*`, no NixOS activation. Skill `low-side-secrets`. |
| `persistence/persistence-options.nix` | **not** the [impermanence](impermanence.md) category. Declares the option unconditionally, even where nothing populates it. |
| `security/yubikey.nix` | pam_u2f (login/sudo, `authfile` under the user's `~/.config/Yubico/u2f_keys`); KDE lock screen takes the touch from `kde-fingerprint` (kscreenlocker retries it), not `kde`, behind a wait-for-key `pam_exec` step; pcscd, udev rules: YubiKey removed -> `loginctl lock-sessions`, inserted -> `loginctl activate` the user's session. |
| `security/sudo-wheel-only.nix` | sets `security.sudo.execWheelOnly` — `sudo` executable by wheel-group members only. |

## Traps

- **"virtualization" here means VMs only** ([virtualization](virtualization.md),
  libvirt/QEMU). Podman/distrobox is [containers](containers.md), moved out
  2026-08-22.
- **`*-persist.nix` is a sibling-file convention**, not centralized under
  `impermanence`: `networking/tailscale-persist.nix`
  (dir `/var/lib/tailscale`),
  `networking/networkmanager-persist.nix`
  (file `/var/lib/NetworkManager/secret_key`),
  `networking/mullvad-persist.nix` (dir `/etc/mullvad-vpn`). All are
  `mkIf (boot.initrd.systemd.services ? restore-root)` (no-op on cube) and
  rely on `environment.persistence."/persist".directories`/`.files` being
  `listOf` and concatenating across files.
- **`environment.persistence` refuses to bind-mount over a live file.**
  Move the existing file into `/persist` first, then re-switch.
- **Tailscale device names don't match `networking.hostName`**, a tailnet
  ACL can block peer traffic with every local firewall setting correct, and
  a name that won't resolve at all means check Tailscale on the machine
  you're running *from*. Mechanism: `networking/tailscale.nix` header; `just reach <host>` tries real names.
- `.sops.yaml` enrollment is tracked separately from importing these modules:
  [../impermanence-and-secrets.md](../impermanence-and-secrets.md).
- **`.sops.yaml`'s `creation_rules` `path` isn't `^`-anchored** — a Go
  regexp, so `./secrets.yaml$` also matches the tail of any nested path
  ending in `/secrets.yaml` (e.g. `low-side/secrets.yaml`). sops takes the
  first matching rule: list a nested file's specific rule before the
  general one, or it silently encrypts for the general rule's (wrong)
  recipients. Skill `low-side-secrets`.

## Useful

`systemctl show firewall.service -p ExecStart` reads as a plain shell
script (world-readable, no root) and is the literal in-order `iptables`
ruleset NixOS applied at boot.

## System diagram

`networking/nix-topology.nix`: `nix build .#topology.x86_64-linux.config.output`
-> `main.svg` (services) + `network.svg` (tailnet links). Global topology in
`perSystem.topology.modules` is limited to repo-stated facts (roster,
`ts-<x>`, `ts-hive`); no subnets/addresses/upstream devices on purpose.
Drawn hosts = those importing `system` (not `forge-runner`); lysithea is a
hand-declared node. Renders are not committed; restic's backed-up `paths` are
hidden from the diagram (service replaced by a name+repository one).

## Imported by

`durandal`, `tenacity`, `cube`: whole. `lysithea` imports it too, but only for
`enable-home-manager-darwin.nix` — the rest of the category declares no
`darwin`-class modules, so nothing else comes with it. The
`homeManager`-class slice (`font`, `drop-unsupported-packages`) reaches
every host via `elly-home-manager`, not via this import.

## See also

[system.md](system.md) · [impermanence.md](impermanence.md) ·
[virtualization.md](virtualization.md) · [containers.md](containers.md) ·
[../architecture.md](../architecture.md)
