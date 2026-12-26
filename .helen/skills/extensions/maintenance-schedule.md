# maintenance-schedule in nixos-configs

- **The page** is
  [wiki/upkeep-and-admin/maintenance-schedule.md](../../../wiki/upkeep-and-admin/maintenance-schedule.md).
  It has a condensed half, `maintenance-schedule-for-agents.md`: change both in the same
  change (`docs-sync`).
- **The names of the secrets**: run `just read-sops-names`. Never decrypt `secrets.yaml` to
  answer a question about it (skill `secrets-hygiene`).
- Some entries, such as the pins of SSH host keys and the Syncthing certificates, have no
  useful live check in a review. The page says so. Do not invent one.
- **If something is due**, follow the procedure that the entry links to, for example "Rotating
  the secrets" in `wiki/homelab/backup-runbook.md`. Use skill `secrets-hygiene`, and update the
  history of rotations in the entry.
- When an entry changes from "pending" or "unverified" to a known state, change its text too,
  and not only the date.
- **An entry for a default password** says, in this order: that the account works and the
  password is public; what the account may do; what is in front of the service; and what
  closes it. This page has these parts although the skill leaves them out for a public
  repository. On 2026-09-13 the user read "still on initial/default setup" in item 8 as *not
  set*, when the default password worked.
- A password that was set in the configuration and one that was left at its default look the
  same in `secrets.yaml`, because both are absent there. Look for a setting such as
  `admin_password` in the module. Read items 7 and 8 before you write about Forgejo or
  Grafana: `grafana-admin-password` is used only when Grafana starts for the first time.
- **The page is plaintext on purpose.** Its section "Why this file is plaintext, not
  sops-encrypted" has the reason. If an entry needs a secret value, encrypt that value, and
  link to it.
- `tailscale_key` stayed in `secrets.yaml` after its 90 days, because nothing reminded anybody
  to look. The page exists for this.
