# Preflight and CI time (#703): handoff

_Last modified: 2026-12-24_

Written 2026-12-11. Issue [#703](https://github.com/NireBryce/nixos-configs/issues/703)
asked whether to rewrite the checks in Rust to cut preflight and CI time. The
answer was no: profile and optimize the existing tests. Four rounds of that
landed (PRs #704 to #707, factcheck #79 to #82).
This note is held because the rest needs more CI runs or a decision, not
because it is blocked. The numbers and their dates are in the #703 comments,
not here.

## What exists now

- `just preflight` runs its steps concurrently. The step list is
  `flake/scripts/preflight-steps.toml`, read through
  `flake/scripts/preflight_steps.py`; the engine is
  `.agents/scripts/preflight-brief.py`. Limits: `PREFLIGHT_JOBS`,
  `PREFLIGHT_<GROUP>_JOBS` (the `nix` group is the steps that evaluate the
  flake), `PREFLIGHT_TAIL`. CI sets `PREFLIGHT_NIX_JOBS=1`
  (`.github/workflows/check.yml`).
- factcheck's suite runs one process per test file (`factcheck-test`, from
  the factcheck repo's `tests/run_parallel.py`).
- The module-layout diagram on `wiki/config-structure/architecture.md` is not
  a checked region. `rebuild.sh` and `just module-diagram` redraw it
  (`wiki_gen.py --diagram`); no check or CI step reads it.
- `orphan-gate-test` has no control run. `test_the_gate_stays_at_eval` ties it
  to `checks.nix`.

## Decisions already made (do not reopen without the user)

- No Rust rewrite; profile first.
- #701 (sops warm-up and retry) is out of scope until the user says so.
- The diagram stays committed, is redrawn by `rebuild.sh`, and is never
  checked. `just modules` and the orphan check stay in preflight.
- `orphan-gate-test` drops its 22s control run instead of running both
  checks side by side (side by side saved about 4s).
- factcheck changes are made in the factcheck repo in a worktree, then the
  pin here is bumped; nixos-configs does not carry a copy.

## Open

1. [NireBryce/factcheck#82](https://github.com/NireBryce/factcheck/pull/82)
   (split of `tests/test_hooks.py`, one file per git-guard class) is merged
   and the pin here is bumped. It shortens the suite only on machines with
   more cores than test files; on the 4-vCPU runner it changes nothing.
2. `PREFLIGHT_NIX_JOBS` is 1 in CI. Raising it needs several CI runs at the
   higher value that show no `secrets.yaml is not valid` error and no memory
   failure. No run at a higher value exists yet.
3. Where CI time goes now: the steps are CPU-bound on 4 vCPUs, so more
   concurrency does not help. The largest steps in the last measured run were
   `just factcheck-test`, `just guards-test`, `just orphan-gate-test` and the
   `.agents/scripts` `test_preflight_scripts.py` (then `test_worktree.py`) and
   `test_ship.py`. Reading the latest
   run: `gh run view <id> --log` and grep the `ok` lines.
4. #701 (sops warm-up, about 63s in CI): untouched.
5. A branch cut before PR #705 has no steps file, so `just agent preflight-each`
   fails on it until the branch is rebased.

## Next

Read the #703 comments. The next CI run is the one to read: if it shows the
`secrets.yaml` error or a memory failure, item 2 stays at 1; if not, ask the
user whether to try `PREFLIGHT_NIX_JOBS: "2"` in `.github/workflows/check.yml`.

## Delete this file when

#703 is closed. Close it when the user decides the remaining items (2 to 4)
are not worth pursuing, or when they are done.
