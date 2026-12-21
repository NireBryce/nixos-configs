# CI sops warm-up and retry: test whether they are still needed

_Last modified: 2026-12-10_

Written 2026-12-10. CI runs a ~63s warm-up step (`.github/workflows/check.yml`)
and `flake/scripts/flake-check.sh` retries once, both against `error: path
'.../secrets.yaml' is not valid`. The wiki records a root-cause fix for the same
symptom on 2026-09-26 (`wiki/config-structure/impermanence-and-secrets.md`),
which postdates the warm-up (2026-08-25). Nobody has run CI without them since.
This is held, not acted on, because removing them can bring back red CI and
needs several CI runs to judge.

Owner: the user decides; an agent can run the experiment. Tracking issue:
[#701](https://github.com/NireBryce/nixos-configs/issues/701), which has the
steps.

Delete this file when #701 is closed, whichever way it ends.
