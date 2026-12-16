# `virtualization`, for agents

_Last modified: 2026-12-16_

Condensed from [virtualization.md](virtualization.md).

Libvirt/QEMU VMs on `nire-cube` only (podman/distrobox = [containers](containers.md)). Nested under `homelab`.

## Members (`libvirt/`, all `nixos`-class)

- `libvirt.nix` — `virtualisation.libvirtd` (swtpm on); virtiofsd (`vhostUserPackages`,
  required for virtiofs shares); virt-manager (dconf default `qemu:///system`); `spiceUSBRedirection`; `elly` deliberately *not* in
  `libvirtd` (use `sudo virsh`). No `ovmf`
  (removed option, eval fails). `qemu.runAsRoot = false` (QEMU as
  `qemu-libvirtd`; DAC chowns writable images, skips read-only store paths).
  **A switch doesn't apply qemu.conf changes** (libvirtd is
  X-RestartIfChanged=false): `sudo systemctl restart libvirtd-config
  libvirtd`, then restart running domains.
- `vm-networking.nix` — `virbr0` opens UDP 67 + TCP 443/5354 (to
  192.168.122.1 only); guest DNS DNAT'd to 5354 (nat chain `vm-egress-dns`),
  port 53 dropped in `mangle` INPUT (libvirt's dnsmasq forwards to MagicDNS);
  new egress needs ipset `vm-egress-allow`.
- `vm-egress-dns.nix` — allowlisting dnsmasq on 192.168.122.1:5354 filling
  that ipset (no cache, else NXDOMAIN); `cube-vm-in` (jumped first in
  nixos-fw) refuses the host's global ports there; `mangle` FORWARD chain
  `cube-vm-egress` drops guest->RFC1918/100.64/10 (filter FORWARD is
  libvirt's iptables-backend chains, accepts first). Chain ends in DROP,
  never `nixos-fw-refuse` (blocks firewall-start teardown). Does NOT start
  the default network.
- `virt-tools.nix` — client tooling only.
- `libvirt-persist.nix` — persists libvirtd secrets key on impermanence
  hosts only; no-op on cube.

## The generator: `VMs/_lib/libvirt-vm.nix`

Curried function, not a module (`_lib/`: import-tree ignores `/_`;
auto-import fails on its closed argument pattern). Caller:
`host-config/cube/cube-vm/virtualization-cube.nix` (cube-only). Guests get a
`nixosConfigurations` entry; no `nire-` prefix (e.g. `forge-runner`) = a
component, not a fleet machine (host counts use the prefix).

Parameters: `name`, `uuid` (PIN IT — without `<uuid>` libvirt generates a
fresh one per define and then refuses redefinition; runtime-verified),
`image` + `imagePath` (`"${image}/${image.filePath}"` — `filePath` is
relative), `memoryMB ? 4096`, `vcpus ? 2`, `networked ? true`,
`sshForward ? { guestId, hostPort, sourceCidrs ? … }`, `shares ? []`
(virtiofs mounts `{ source, tag }`; switches the domain to memfd/shared
memory), `fwCfg ? []` (`{ name, file }` fw_cfg entries; the guest reads
`/sys/firmware/qemu_fw_cfg/by_name/<name>/raw`; forge-runner's token
channel), `limits ? null` (`{ cpuShares, diskBytesPerSec }`), `bandwidth ? null` (`{ outboundKBps }`, guest-outbound cap), `autostart ? true`, `ephemeral ? false`. Domain XML is
headless: no VNC/video/balloon/USB; `on_reboot = destroy`.

Produces: domain XML at `/etc/libvirt/qemu/<name>.xml` + a oneshot
`libvirt-vm-<name>` unit (after/requires `libvirtd`, wantedBy
multi-user) that GC-roots the base image, creates the COW overlay (0600,
in a 0711 `/var/lib/libvirt/images`; 0644/0755 until 2026-09-27) only if
missing (rebuilds never wipe guest state — unless `ephemeral`: overlay
recreated on host boot or base-image/XML change, stamp
`/run/libvirt-vm/<name>.stamp`), starts the default network if inactive,
DHCP-reserves the guest IP, then `virsh define` + start. Shares carry
`<readonly/>` unless `readonly = false`.

## Traps

- **Default network ships defined-but-inactive** — `virsh start` fails
  with "network 'default' is not active" without the activation script's
  guarded start; `net-list --name` lists active-only (no
  `--state-active` flag exists). Both runtime-verified 2026-08-23.
- **Instance-name dashes escape in unit names** (`utils.escapeSystemdPath`):
  instance `forge-runner` was `forgejo-runner-forge\x2drunner.service`;
  targeting the plain spelling silently creates an EMPTY second unit. Guest
  now uses `forgejo-runner.service`; applies to any such module.
- **`autostart = false`** on a generated VM: unit not wanted at boot and
  `restartIfChanged = false`; a driver restarts it (forge-runner-cycle).
- **`image.modules.qemu`-style guests break toplevel checks** — import
  `modulesPath + "/virtualisation/disk-image.nix"` DIRECTLY in the guest
  config, and read `image.filePath` relative to the image derivation
  (agent-lessons-learned §36).
- **GC the base image = VM cannot start** — overlays reference the
  backing file by path; the generator's GC root is the fix, removing it
  is a deliberate step.
- **Overlays pin their base at creation** — a rebuilt base image never
  reaches an existing guest unless it is `ephemeral` (forge-runner is);
  manual reset: [../../upkeep-and-admin/maintenance.md](../../upkeep-and-admin/maintenance.md#the-runner-vm).
- **sshForward DNAT lives in nat chain `vm-<name>-ssh`**, rebuilt per
  firewall start (pre-2026-09-25 raw PREROUTING rules were never flushed:
  duplicates stacked, removed forwards stayed live; each start still deletes
  that shape).
- **nwfilter egress drops break inbound** (libvirt 12.7; five variants
  tested 2026-09-25). Egress is enforced guest-locally
  (`networking.firewall.extraCommands`); residual: VM-root can flush it.
- **Boot-time start is a oneshot, not crash-restart** — no `Restart=`; a
  dead guest stays dead until next boot/switch.

## The guest's power button

- `forge-runner-configuration.nix` `boot`: `kernelModules = [ "tiny_power_button" ]`,
  `blacklistedKernelModules = [ "button" ]`. A press (`virsh shutdown`)
  signals PID 1, systemd powers off, no logind in the path.
- Both drivers match `acpi*:PNP0C0C:*`/`acpi*:LNXPWRBN:*`; first to bind
  wins, hence the `button` blacklist.
- Fleet hosts do the reverse (`boot` category, `no-tiny-power-button.nix`);
  guests aren't in `boot`. A new guest copies the two lines.
- forge-runner-cycle uses `virsh destroy`: the button only matters for a
  manual `virsh shutdown`.
- Check in guest: `ls /sys/bus/platform/drivers/tiny-power-button/` lists
  the button device.

## Imported by

`nire-cube` only (as part of `homelab`). Never `tenacity`.

See also: [virtualization-history.md](virtualization-history.md) ·
[../../homelab/forgejo.md](../../homelab/forgejo.md) · [git-forge.md](git-forge.md)
