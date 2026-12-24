# new-flake-input in nixos-configs

**Needs:** bash-guards

- The flake is in `flake/`, and `.helen/config.toml` says so. Run the skill's
  script as `just agent lock-changes <name>`, from any directory in the repo.
- A nixpkgs package needs no input (skill `new-package`), and neither does a
  module file (skill `new-flake-module`).
- Use the input in a `perSystem`, as `inputs'.<name>.packages.default`.
  `flake/modules/dev-shell.nix` does this for `flake-module-graph`. The
  repository root, where `.agents/` and the book are, is
  `self.sourceInfo.outPath`.
- CI runs `just preflight`, whose `just check` is `nix flake check
  --all-systems --no-build`. It evaluates a check that is a derivation and never
  runs it (§36). For the skill's step 7, add a recipe that builds the check, and
  list the recipe in `flake/scripts/preflight-steps.toml`.
- `just check` passing alone is the *evaluates* rung (AGENTS.md, "Before calling
  it done").
- Say in the PR that the input is used only at build time, if so, and keep it
  out of every hook.
- Update the book chapter or rule file that describes the thing. The book linter
  refuses a date in prose, so cite the evidence instead.
- To find what uses an input when bumping it, run `rg -l '<name>' .agents
  .githooks .github flake/scripts tools .justfile`.
- `factcheck` is pinned to a release tag in `flake/flake.nix`: change the tag,
  then run `nix flake update factcheck` from `flake/`. Two things here read it
  besides the recipes. `.agents/hooks/edit-check-posttooluse.sh` greps the output
  of `factcheck siblings` for a page name, so a change to how a finding prints a
  path reaches it. The checks in `tools/docchecks/` use its plugin interface.
  After a bump, run `just wiki-lint` and `just factcheck-test`, and skill
  `planted-defects`.
