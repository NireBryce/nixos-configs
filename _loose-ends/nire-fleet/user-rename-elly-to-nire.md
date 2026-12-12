# user-rename-elly-to-nire: renaming the Unix account

_Last modified: 2026-12-12_

Open until every NixOS host runs with the account named `nire`. Delete this
file then. Tracking issue: #712.

## What it is

The plan for renaming the Unix account `elly` to `nire`. This is the rename
only. The README's later split (user-package material onto `nire`, then
per-purpose accounts for programs no human invokes,
`wiki/config-structure/categories/elly.md`) is a separate change that starts
from a renamed account.

The rename has two parts. The repo side is mechanical and an agent can do all
of it. The host side moves live state that the repo does not hold, and part of
it needs the user at the machine.

`.agents/rules/flake-modules.md` records `elly` as hardcoded on purpose and
says a `primaryUser`-style option is "a separate change, not a tidy-up". This
plan is that change.

## State as of 2026-12-12

- Nothing changed yet. Investigation only, on `nire-tenacity`.
- `/var/lib/nixos/uid-map` on `nire-tenacity` holds `"elly":1000` and keeps
  entries for accounts that no longer exist (`container` holds 1001).
  `/var/lib/nixos` is in the persistence list in `WARN-impermanence.nix`, so
  the map survives the `/root` wipe.
- `elly` has gid 100 (`users`); there is no per-user group to rename.
- `/home` is its own subvolume on the impermanence hosts
  (`impermanence-luks-btrfs.nix`), so a move under `/home` survives the wipe.
- The tailnet policy (`acl-diff-applied.hujson`) does not name `elly`.
- List the references with
  `git grep -n -i elly -- flake ':!flake/doc' ':!*.md'`, and drop lines that
  are comments. As of this date that was about 70 lines in about 40 files,
  plus about 60 docs files.

## Decisions to make before PR 2

1. **Move the home directory or not.** Keeping `home = "/home/elly"` for
   `nire` means nothing on disk moves and every path apps saved keeps working.
   Moving it needs a root shell with nobody logged in as `elly`, and leaves
   files under the home directory that hold `/home/elly` (about 1,100 on
   `nire-tenacity` on 2026-12-12: VS Code
   state, Chrome, Claude Code's `~/.claude/projects/-home-elly-*`, git
   worktree `gitdir` files, direnv). A declared `/home/elly -> /home/nire`
   symlink (tmpfiles `L`) covers most of those.
2. **Password file path.** Keep `/persist/passwords/elly`, or copy it to
   `/persist/passwords/nire` with a tmpfiles `C` rule. Either way no step is
   manual. With `users.mutableUsers = false`, a hash file missing at the
   configured path means the account cannot log in.
3. **Category and module names.** The category `users-config/elly/`, the
   hosts' `"elly"` includes, and the modules `elly-user`, `elly-git`,
   `elly-home-manager`, `sunshine-elly` can keep their names. Renaming them
   renames the modules (skill `new-flake-module`); it is optional and can be
   its own PR.
4. **nire-lysithea.** nix-darwin does not create or rename macOS accounts.
   Renaming one is manual in System Settings and the riskiest step here.
   `home.username` is `mkDefault` in `hm-config.nix`, so lysithea can stay
   `elly` while the NixOS hosts move.

## Out of scope: these keep the name `elly`

- The Forgejo account: `USERNAME=elly` in `forgejo.nix`, `--scope elly` in
  `actions-runner.nix`, the `elly/...` forge repos (`elly/infra-notes`, the
  command-log remote in `.agents/scripts/recurring.py`). These are forge
  identities, not the Unix account.
- The sops anchors `&elly-agent` and `&elly-lysithea` in `.sops.yaml`: names
  only.
- The `elly@host` comments on ssh public keys.

## To do

1. **PR 1, no behavior change.** Add one username binding, default `"elly"`,
   overridable per host, and route every reference through it:
   - the account: `elly-user.nix`, `hm-config.nix`, `users.elly =` in
     `enable-home-manager.nix` and `enable-home-manager-darwin.nix`,
     `darwin-system.nix`;
   - other modules setting `users.users.elly.*` or
     `home-manager.users.elly.*`: `ssh.nix`, `sunshine-elly.nix`,
     `gaming-durandal.nix`, `podman.nix` (the pinned subuid range),
     `yubikey.nix`, `jovian.nix` (two places), `agent-keys.nix` and
     `claude-rc-cube.nix` (secret owners, `ConditionUser`),
     `lockscreen-faillock-cube.nix`, `git-signing-cube.nix`,
     `headless-display-cube.nix`, `bitwarden-dialog-durandal.nix`,
     `tenacity-configuration.nix`;
   - hardcoded paths: `/persist/passwords/elly` (`elly-user.nix`,
     `WARN-password-required.nix`), `/home/elly` (`git-signing-cube.nix`, the
     maintenance repo list in `elly-git.nix`), `/etc/profiles/per-user/elly`
     (`elly-git/.gitconfig`, `claude-rc-cube.nix`);
   - tooling: `user` in `.justfile`, `dotfiles.sh`, `hm-collisions.sh`,
     `host-fingerprint.nix`, `preflight_steps.py`, `rebuild.sh`,
     `checks.nix`, `usesElly`/`ellyInvariants` in `invariants.nix`, and the
     tests that name `elly`.

   Verified when `just diff` shows no change for every host. Update
   `.agents/rules/flake-modules.md` and `AGENTS.md` ("`elly` hardcoded") in
   the same PR.
2. **Before PR 2, confirm the uid behavior** by reading nixpkgs'
   `nixos/modules/config/update-users-groups.pl`: whether a renamed account
   gets a fresh uid because the old name still holds 1000 in `uid-map`. Until
   read, this is likely, not confirmed. The fix either way is `uid = 1000` on
   `nire`.
3. **PR 2, `nire-tenacity` (the test bed).** Set the name to `nire`, pin
   `uid = 1000`, apply decisions 1 and 2. Then on the host:
   1. `just baseline`.
   2. If pam_u2f's `~/.config/Yubico/u2f_keys` lines start with `elly:`,
      change the prefix to `nire:` before logging out. Not yet checked.
   3. `just boot`, reboot. If the home directory moves: from a root shell
      before logging in, `mv /home/elly /home/nire`.
   4. Log in as `nire`. Check `id`, `ls -ld ~`, YubiKey login, `just
      hm-collisions`, Steam autologin (jovian), rootless podman, and that
      sops secrets owned by the account are readable.
4. **The other NixOS hosts**, one PR each: `nire-durandal`, then `nire-cube`
   (remote: claude-rc, sunshine and the headless display run as the account;
   reach it with `just reach cube`).
5. **Clients this repo does not manage**: change `elly@` to `nire@` in
   Termius on iona and any other ssh client config.
6. **nire-lysithea**, only if decision 4 says so.
7. **Docs.** Load skill `wiki-sync`. Docs that name `elly` include the
   wiki, the book, `README.md`, `AGENTS.md`. Update
   `wiki/config-structure/categories/elly.md` and `wiki/meta/open-threads.md`.
8. Close #712 and delete this file.

## Related

- #712: tracking issue.
- `wiki/config-structure/categories/elly.md`, "`elly` as the experimental
  user": the later split this rename precedes.
- `wiki/config-structure/flake-parts-port-notes.md`: the deleted
  `nire.primaryUser` option.
- `.agents/rules/flake-modules.md`: the "`elly` is hardcoded" convention.
- `flake/modules/users-config/elly/user-settings/WARN-password-required.nix`
  and `flake/modules/invariants.nix` (`ellyInvariants`): the password-file
  checks PR 2 must keep passing.
