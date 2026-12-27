# fact-hygiene in nixos-configs

"Category 4" and "cat 4" in other docs here mean the skill's kind 4, and so on for the
others. "#6" means item 6 under "Preventing it".

## What each kind looks like here

- **Kind 1:** a fact about a host, `ts-hive`, a vendor's interface or hardware that is
  not in front of you: a path, a share or volume name, a permission, a version, or
  "confirmed working".
- **Kind 2:** whether a secret is set, a host is switched, or a service is reachable.
  "State" in `AGENTS.md` is the narrower rule for switch and boot status.
- **Kind 3:** a host, module, option or secret that a `.nix` comment names. No check
  reads those mentions: `just modules` covers module renames, and skill `docs-sync`
  covers claims in `wiki/`.
- **Kind 4:** a count of files, modules, subdirectories, hosts, recipes or skills; a
  line count; a kernel, Mesa or package version; a timer, retention, size or timeout.

## Rules that apply only here

- For kind 4, also keep a config pin with a removal condition (`confirmedOn`). Counts
  inside the blocks that `wiki_gen` generates are fine. `factcheck docrefs` flags the
  bare count-of-files shape, and the rest takes judgment.
- Item 4: no access can mean the NAS admin interface, a decrypt key or other hardware.
- Item 6 applies most when you condense a page into its `-for-agents.md` sibling. By
  "Two audiences per page" in `wiki/meta/style-guide-wiki.md`, leave out who confirmed
  a claim and when, but keep whether it was verified.
- Item 7: search `flake/modules` for the exact name too, and not only `wiki/`. Good
  wording is in `podman.nix`, `hosts.nix` and `invariants.nix` ("since removed").
- When a claim is wrong, search both `wiki/` and `flake/`, and correct the wiki pages
  with skill `docs-sync`. A bug recorded in a comment stays.
- To find the commit behind a date or a hash, use skill `git-archaeology`.

## Incidents

- **Kind 2, 2026-09-03 (`216a5ae7`):** `wiki/homelab/pending-setup.md`,
  `wiki/homelab/backup-runbook.md` and `wiki/config-structure/categories/backup.md`
  each said that the two restic secrets had no value, days after both were set.
- **Kind 1, the same day:** the NAS share `restic-backup` was called "dedicated to this
  module", from an old comment about a different mount. The claim spread to the
  `restic.nix` header and two wiki pages before a screenshot showed the repo under the
  share `homes`. A "real path" also joined a volume label from one comment to a path
  seen over ssh, and nobody had observed both.
- **Kind 3, the same sweep:** four comments still named a host that was removed a week
  earlier.
- **Kind 4, 2026-10-22:** a file count was already wrong, and about 60 more places
  copied one.
