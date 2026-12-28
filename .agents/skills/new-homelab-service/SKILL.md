---
name: new-homelab-service
description: Adds a self-hosted network service to a host and verifies it works after the first switch.
when_to_use: Adding a service that listens on a port and is reached from another machine, before creating its category.
---

# Adding a homelab service in this repo

**Needs:** bash-guards
**Form:** procedure

## Applies to

- A service that listens on a port and is reached from another machine (Grafana, Forgejo, golink, Caddy; all on `nire-cube`). Run this before creating the category, because some decisions are hard to undo once a service has state.
- A service is a flake module, so `new-flake-module` still applies. This skill is the layer above it: category, port, reach, and what "working" means.
- Neighboring tasks: `package-platform-support` (packages), `new-host-config` (hosts; VMs have no skill, see `wiki/config-structure/categories/virtualization.md`).

## Why this exists

Three of the five services broke on first switch for reasons that eval, build, and reading the artifact could not show: secret file owner (Grafana), missing `AF_NETLINK` (golink), unwanted proxy prefix (Forgejo). See §§36, 37, 40, 41. Each step below prevents a mistake that was found only after a switch.

## Before you start

- Do all work in a worktree (`use-a-worktree`).
- Know the tool's name, whether it speaks HTTP, and whether it holds state.
- Check that you can ssh to `ts-cube`, because the build in step 8 runs there.

The commit will contain:

- the category dir `flake/modules/homelab-config/homelab/<category>/` (a category because `<tool>/` holds the module);
- the module `<category>/<tool>/<tool>.nix`;
- one commented line in the host's config;
- a `_lib/cube-services.nix` entry and a `guards` line in `caddy.nix`, if the service speaks HTTP;
- docs (`wiki/config-structure/categories/<category>.md` and the indexes).

## Steps

### 1. Check nixpkgs for an upstream module

```sh
NP=$(nix eval --raw --impure --expr '(builtins.getFlake (toString ./flake)).inputs.nixpkgs.outPath')
ls $NP/nixos/modules/services/*/ | grep -i <tool>
```

- Found one: set options on it. Four of the five services do.
- Found none: you are hand-writing a unit. `golink` did (`golink.nix` hand-writes its unit) and failed on a hardening option, so plan the runtime check in step 8 as the real test.
- A `systemd.user.services` unit declared from NixOS lands in `/etc/systemd/user` and starts in every user's manager, sddm's included, and the managers race for the port. Gate it with `unitConfig.ConditionUser` (§45).

### 2. Name the category after the function, never the tool

A category and a module cannot have the same name: evaluation stops and names both files. An older version merged the two without an error, as happened with `containers` (§35).

| category | module | why not the obvious name |
|---|---|---|
| `git-forge` | `forgejo` | the module has the name `forgejo` |
| `shortlinks` | `golink` | not `golinks`; one letter off reads as a typo |
| `reverse-proxy` | `caddy` | the module has the name `caddy` |
| `monitoring` | the modules under `monitoring/` | none |

Run `just modules` right after you create the directory. It evaluates the tree, so it fails on a
repeated name.

### 3. Pick a port from the actual registry

A port collision is a bind failure at start, not an eval error.

| port | what | binding |
|---|---|---|
| 3000 | Grafana | loopback |
| 3001 | Forgejo | loopback |
| 8080 | cadvisor | loopback |
| 9090 | Prometheus | loopback |
| 9100 | node-exporter | loopback |
| 9177 | libvirt-exporter | loopback |
| 9633 | smartctl-exporter | loopback |
| 80, 443 | Caddy | all interfaces |

- Take the next free `300x` for a user-facing service.
- Web services take their port from the `services` table in `homelab/_lib/cube-services.nix`; read it first.
- Grep before trusting the table:

  ```sh
  grep -rnE '\b(30[0-9]{2}|80[0-9]{2}|9[0-9]{3})\b' flake/modules/homelab-config/ | grep -iE 'port'
  ```

- A port left at an upstream default appears only in a comment (node-exporter's 9100), so the grep misses it; the table is the record for those.
- Check the tool's default port before accepting it: glance defaulted to 8080 (cadvisor's) and homepage-dashboard to 8082 (both since removed).

### 4. Bind loopback, add nothing to the firewall

- Bind `127.0.0.1` and reach the service through Caddy. Do not bind `0.0.0.0` and rely on `trustedInterfaces`, which is a firewall property, not a listener property (Grafana and Forgejo were first written that way).
- Add no `networking.firewall.allowedTCPPorts`: cube's only tailnet-facing ports are Caddy's 80/443.
- Exception: golink embeds tsnet and joins the tailnet as its own device (`go`). It needs no port, firewall rule, Caddy route, or host `tailscaled`. A service like that skips steps 3 and 5.

### 5. Give an HTTP service its own tailnet name

Every web service on cube has its own hostname, `https://<name>.moose-micro.ts.net/`, and Caddy terminates TLS for it. Path prefixes under `ts-cube` were retired 2026-09-11 (`wiki/homelab/reaching-services.md`), so there is no prefix to choose and no `handle` versus `handle_path` decision. Mounting under a prefix is what cost a switch for Grafana and Forgejo (§41).

- Do the repo half in this change, with skill `new-tailscale-service`: the entry in `homelab/_lib/cube-services.nix` (its step 6 "table"), the line in `caddy.nix`'s `guards` (step 7), and the app reading its port and URL from that entry (step 8). Evaluation fails if the entry has no `guards` line.
- The control-plane half (ACL tag and grant, the `svc:` Service object) is outside Nix and needs the user's API token: steps 2 to 5 of that skill. Until it is applied the name does not resolve, so the remote checks in step 8, items 8 and 9, cannot pass. Say that in the report.
- Check that the app serves at the root of its loopback port: `curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:<port>/` should print the app's real root status.
- A service that joins the tailnet as its own device (golink) skips this step.

### 6. Check whether the upstream module handles its own secrets

- `services.forgejo` generates its own on first activation. Nothing to do.
- `services.grafana` does not (nixpkgs removed `secretKeyFile`), and the hand-created file was unreadable twice. If a secret must exist on disk, use a oneshot unit ordered before the service. It creates the file only when missing and reasserts owner and mode on every activation; `grafana-secret-key-setup.service` in `grafana.nix` is the example.
- Never regenerate an existing secret: overwriting Grafana's `secret_key` breaks decryption of its whole database.
- A `warnings` entry naming a manual command is not a fix (it regressed before).

### 7. Decide persistence

- `nire-cube` has a plain persistent root, so `/var/lib/<service>` survives and no module has a `*-persist.nix`.
- If a `/root`-wiping host (durandal, tenacity) imports a service module, add a persistence entry first, modeled on `tailscale-persist.nix` and filed next to the module (not under `general-config/impermanence/`; see `WARN-impermanence.nix`).
- State in the module header which case applies.

### 8. Verify, in the order that finds things

You can skip a check, but do not report one that you did not run.

1. `git add` first. Flakes ignore untracked modules.
2. Run `just modules` (orphans, meaning a module nothing reaches; untracked files; drift) and `just check`. A repeated name fails evaluation itself.
3. Run `just host=<name> fingerprint` for the target host and for the other NixOS hosts, before and after the change. Expect durandal and tenacity byte-identical after a cube-only change. `fingerprint` covers NixOS hosts only; `just check` (item 2) forces lysithea's toplevel but does not compare it.
4. Caddy: run `caddy adapt` on the generated Caddyfile. On darwin, build the file from the evaluated config. This caught the `handle` parse error once.
5. Build on the target host. Darwin cannot build `x86_64-linux` and there is no remote builder:

   ```sh
   rsync -a --exclude .git ./ ts-cube:~/nixos-test/
   ssh -n ts-cube 'cd ~/nixos-test && just build'
   ```

   Use `ts-cube` (`wiki/fleet/hosts.md`). When the tailnet is down, `nire-cube.local` works on the LAN. With `-n`, ssh does not read the input of your shell. Eval, build and reading the artifact all miss state a daemon holds: a secret file's owner set outside Nix, libvirt's defined-vs-started network. Only the switch shows it, through `systemctl status` and `journalctl -u` right after (§37).
6. Read the built artifact. Check drop-ins at `$toplevel/etc/systemd/system/<unit>.service.d/overrides.conf`. nixpkgs ships some units via `systemd.packages`, so grepping the `.service` file alone finds nothing and looks as if the setting did not land.
7. Hand the switch to the user: sudo on cube needs a password. After the build, give them `just switch`.
8. Check from another tailnet host (needs the control-plane half from step 5):
   - `curl` the real URL (`%{ssl_verify_result}` is 0 behind TLS).
   - `systemctl show <unit> -p ActiveState,NRestarts` should show `NRestarts=0`; a crash-looping unit reports `active` between restarts.
   - `systemctl list-units --state=failed` should list nothing new.
   - `ss -ltn` for the binding. When two components can claim one port, `ss -ltnp` names the holder; "enabled" does not (§46).
9. Check what the service renders, not the status code. glance served widgets from `/api/pages/<page>/content/`, so a status of 200 on `/` did not show that the widgets worked. homepage is client-side, so check the rendered page and widgets in a browser. Forgejo can proxy correctly and still emit 404 links. See §40: a failed unit does not mean the managed thing is down, and the reverse.

The best end state, worth stating in the commit: the shipped tree evaluates to a byte-identical `outPath` to what is running.

### 9. Update the docs in the same change

Run `docs-sync`. For a new service:

- add `wiki/config-structure/categories/<category>.md` (skill `new-wiki-page`);
- add an alphabetical row in `wiki/config-structure/categories/00-INDEX.md`;
- update `wiki/fleet/hosts.md`;
- add the URL in `wiki/homelab/00-INDEX.md`;
- leave `AGENTS.md` alone unless the homelab umbrella note changes; it has no per-category list.

A changed reach makes the service's page and module header stale too. Long pages touched here have a `-for-agents.md` sibling, the half an agent loads (`wiki/meta/style-guide-wiki.md` "Two audiences per page"). `docs-sync` step 4 covers it, and `just wiki-lint` fails a date bump without it. A new category page needs a sibling only past 1,000 words.

### 10. Ship

Run the `ship` skill.

## If something fails

- The service fails to bind at start: a port collision, step 3.
- The new name does not resolve: the `svc:` Service object is missing, step 5. Evaluation fails on the `guards` line: the table entry has none, step 5.
- The unit starts, then exits on a permission error for a secret: step 6.
- Service data is gone after a reboot on durandal or tenacity: step 7.
- The unit shows `active` but keeps restarting: read `NRestarts`, step 8.

## See also

- `wiki/agent-lessons-learned.md` §§36, 37, 40, 41.
- `wiki/config-structure/categories/reverse-proxy.md`: routing layer, prefix asymmetry in full.
- `flake/modules/general-config/system/networking/tailscale.nix`: tailnet device names differ from `networking.hostName`, and an ACL can block everything with perfect config.

_Version: 1_
_Last modified: 2026-12-27_
