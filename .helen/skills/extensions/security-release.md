# security-release in nixos-configs

Nobody copies a version from this repo, so a release is what makes the fix run:

- **A fix in the config of a host** runs only after a switch on that host. Name the hosts in
  `host-config/hosts.nix` that the change reaches, and suggest `just build`, then `just
  switch` or `just boot`, to the user (`wiki/upkeep-and-admin/maintenance.md`, "Deploying, and
  the verification habit"). Do not switch a host yourself.
- **A fix in a hook, a script or a workflow** needs no switch. It runs in a checkout after a
  `git pull` there, and a workflow after the merge into `experimental`. Say which checkouts
  are behind.
- There is no version to raise. A promotion to `main` comes later, after the hosts have run the
  change (skill `ship`, "Promoting to `main`").
- For step 2, use `just diff-deployed` on the host. The branches do not show what a host
  runs.
- A fix in a file that helen writes belongs in `NireBryce/helen`. Suggest the release there, and
  then a sync here.
- What got past the old version, and which host is exposed, goes to `elly/infra-notes` and to
  the user in the chat. It does not go in public text (`AGENTS.md`, "Working in this repo").
