---
name: new-flake-input
description: Adds an external flake as an input and wires a build-time check from it, so the check really runs in preflight and CI.
when_to_use: Adding an entry to the flake inputs, consuming another flake's package or check, or bumping such an input.
---

# Adding an external flake input

**Needs:** bash-guards
**Form:** procedure

## Applies to

A new `inputs.<name>` in `flake/flake.nix` whose package or check this repo
then uses (precedent: `flake-module-graph` in `modules/dev-shell.nix`). Not for a nixpkgs package (skill
`new-package`) or a module file (`new-flake-module`).

## Why this exists

`just check` evaluates a derivation check and builds nothing, so a check added
from an external flake can pass without ever running. Step 6 puts it in a
recipe that builds it, and step 7 shows it can fail; skipping either leaves a
check that gates nothing.

## Before you start

- Do all the work in a worktree (`use-a-worktree`).
- Work from `flake/`.

## Steps

1. **Check the source.** CI must be able to fetch the repo (public, or a token
   the workflow has). Read its `flake.nix` for what it exports and which of its
   own inputs it takes.
2. **Add the input** with a comment saying what it is for, and that it runs
   only at build time if that is so. Give it `inputs.nixpkgs.follows =
   "nixpkgs"` when it has a nixpkgs input, so only one nixpkgs is evaluated.
3. **Run `git add` before any `nix` command** (AGENTS.md): flakes ignore
   untracked files.
4. **Lock only that input**, from `flake/`: `nix flake update <name>`. The old
   `--update-input` spelling is deprecated. Read the lock diff for the new rev
   and confirm nothing else moved.
5. **Consume it** in a `perSystem` as `inputs'.<name>.packages.default`. This
   flake lives in `flake/`, so the repository root (where `.agents/` and the
   book are) is `self.sourceInfo.outPath`, not `self.outPath`.
6. **Give a derivation check its own recipe.** `just check` is `nix flake
   check --all-systems --no-build`: it evaluates the derivation and builds
   nothing, so the check can pass without ever running. Add a recipe that
   builds it (for example, a recipe that runs `nix build` on the check) and add the recipe to
   `preflight`. CI runs `just preflight`, so that edit gates PRs.
7. **Show the check can fail.** Break the thing it guards, build, and expect a
   non-zero exit and the finding in the log; then restore it. Read the real
   exit status, not a piped one (§20).
8. **State in the PR what the input is allowed to do**: build-time only, never
   in a hook, and whether upstream is unvetted.
9. **Update the docs** in the same change: the book chapter or rule that
   describes the thing. The book linter rejects dates in prose; cite the
   evidence instead.

10. **Say which rung you reached** (AGENTS.md, "Before calling it done"): the
    recipe from step 6 builds the check and step 7 made it fail. `just check`
    alone is *evaluates*.

## Bumping later

Make a bump its own small change unless a feature needs it.

1. Run `nix flake update <name>` from `flake/` and read the lock diff: only
   `<name>` moves, from the old rev to the new one.
2. Read the upstream commits between the two revs (`git log <old>..<new>` in
   a clone). Note every commit that changes output a consumer here parses:
   a finding's wording, a path's form, an exit status, a flag.
3. Grep for the consumers of each changed output: hooks, scripts and recipes
   that read it (`rg -l '<name>' .agents .githooks .github flake/scripts
   tools .justfile`). Read how each one matches the output, and confirm the
   new form still matches. Example: `edit-check-posttooluse.sh` greps
   `factcheck siblings` output for a page name, so a change to how findings
   print paths reaches it. A plugin the repo loads into the input (for
   `factcheck`, `tools/docchecks/` through `factcheck.toml`'s `[plugins]`)
   is a consumer of its plugin interface: read the upstream commits for
   changes to that too.
4. Rerun the recipe from step 6 and the input's own tests. For `factcheck`,
   that is `just wiki-lint` and `just factcheck-test`.
5. State in the PR what the new upstream commits change for this repo, with
   each consumer from step 3 and what was checked about it.

## If something fails

- A new file or input seems not to exist: it is untracked. Go back to step 3.
- The lock diff shows other inputs moving: go back to step 4 and lock only the
  new input.
- The check passes after step 7 broke the guarded thing: it never ran. Go back
  to step 6, and read the exit status unpiped (§20).

_Last modified: 2026-12-21_
