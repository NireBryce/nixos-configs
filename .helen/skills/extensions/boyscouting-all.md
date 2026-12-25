# boyscouting-all in nixos-configs

- **Areas** to offer in step 1: `flake/modules/general-config/`, `wiki/`, or one host.
- **Linters** for step 2: `statix` and `deadnix`, which `just preflight` runs. They catch
  many Nix cases. Group `deadnix`'s suggested removals in one commit.
- **Checks** for step 5: `just agent preflight-brief`, or `just wiki-lint` when the diff is
  docs only (skill `ship`, step 1).
- Stale facts in the wiki are for skill `wiki-sync`.
- Also delete the reports in `_loose-ends/reports/` whose task is done (skill `task-report`,
  step 5).
