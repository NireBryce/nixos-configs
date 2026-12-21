# retire-old-ssh-sign: finishing the signing-wrapper switch

_Last modified: 2026-12-16_

Open until the cleanup has run on every clone that has it. Delete this file
then.

## What it is

Git signs commits through a store-path script, `git-ssh-sign`, set as
`gpg.ssh.program` in `flake/modules/users-config/elly/elly-git/elly-git.nix`.
It replaces a hand-made `~/.config/git/ssh-sign`, which a repo-local
`gpg.ssh.program` in `.git/config` wired in. Repo-local config overrides the
global setting, so until that entry is removed the old script stays in use and
the new one never runs in that clone.

`just retire-old-ssh-sign` removes the override and, with `--remove-script`,
the old script. It is a dry run unless given `--apply`. How it works and what
it leaves alone: `wiki/ssh/commit-signing.md`.

After a successful NixOS `just switch` or `just boot`, `rebuild.sh` prints a
one-time note to run it. The note appears only while the override or the old
script exists and the evaluated config carries the new wrapper, so it stops on
its own once the cleanup is done.

## State as of 2026-12-16

- Merged: the wrapper (PR #658), the recipe, its script and tests, the wiki
  page, and the switch/boot note.
- The wrapper's hint no longer cites a missing AGENTS.md section, and
  `wiki/config-structure/categories/elly.md` links
  `wiki/ssh/commit-signing.md`.
- `nire-tenacity` is clean, checked 2026-12-16 while it ran current
  `experimental`: the global git config sets `gpg.ssh.program` to the
  `git-ssh-sign` store path, the checkout at `/home/elly/nixos-configs` has
  no local override, and `~/.config/git/ssh-sign` does not exist. Neither
  `/home/elly/nixos` nor `/home/elly/projects/nixos/nixos-configs` exists on
  tenacity.
- Not checked since 2026-11-21: `nire-durandal`, where the shared checkout
  at `/home/elly/nixos` carried the override and `~/.config/git/ssh-sign`
  existed.

## To do

1. On `nire-durandal`, after a `just switch` to a tree with #658, run
   `just retire-old-ssh-sign` (dry run) in the shared checkout, then
   `just retire-old-ssh-sign --apply --remove-script`.
2. Check durandal's other clones, including
   `/home/elly/projects/nixos/nixos-configs` (which `elly-git.nix` listed for
   git maintenance until 2026-12-16) and `~/nixos-configs`, and
   `nire-lysithea` and `nire-cube`. On each:

   ```sh
   git -C <clone> config --local --get gpg.ssh.program
   ls ~/.config/git/ssh-sign
   ```

3. Delete this file.

## Related

- `wiki/ssh/commit-signing.md`: what the wrapper does, what its failure line
  means, and the cleanup recipe.
- `flake/scripts/retire-old-ssh-sign.sh` and its tests.
- `flake/scripts/rebuild.sh`, `ssh_sign_note`: the one-time note.
