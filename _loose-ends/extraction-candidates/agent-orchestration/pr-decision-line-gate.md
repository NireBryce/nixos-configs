# pr-decision-line-gate

_Last modified: 2026-12-15_

- **Source:** `.agents/scripts/ship.py` (`WATCHED`, `added_mechanisms`, `extraction_problems`, `cmd_pr`), `.agents/scripts/test_ship.py` (class `Pr`, the `Extraction` tests)
- **General kernel:** a step that is easy to skip because nothing prompts it is made a decision line in the pull request body that the PR-opening script requires whenever the diff adds a file in a watched set of paths: either a pointer to the file that records the decision (checked to exist under a named folder) or `none:` with a reason of a few words, so skipping it takes a visible, reviewable sentence.
- **Strip/replace:** the watched path patterns (skills, hooks, checkers, scripts), the `Extraction:` label and its folder, the `just agent pr` entry point, and the rule that `--edit` checks only on the PR's own branch.
- **Evidence:** a session added several mechanisms across two days and recorded none because the rule lived only in a skill description (2026-12-15); fixture tests cover each watched path, both valid forms, a missing file, a one-word reason and a comment-only line; with the gate disabled seven of them fail.
- **Depends on:** a PR-opening script that already checks the body (`pr` refuses a body without the disclosure line), and `extract-agent-tooling`-style candidate files to point at.
- **Recorded:** 2026-12-15
