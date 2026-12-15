# gate-feedback-key

_Last modified: 2026-12-15_

- **Source:** `.agents/scripts/ship.py` (`feedback`, `feedback_key`, `cmd_ready`, `cmd_land`), `.agents/scripts/test_ship.py` (class `Feedback`)
- **General kernel:** a merge gate lists every human comment and review on the pull request and refuses until it is re-run with a short key naming exactly that set, so acknowledging is stateless and cannot be given without reading the list; the land step takes the same key and refuses when the set has changed, the way it refuses a moved head commit.
- **Strip/replace:** `gh api` paths, the account-sharing caveat, the skipped cases (bots, empty COMMENTED reviews, pending and dismissed reviews), the `just agent` recipe names.
- **Evidence:** the incident above; 19 fixture tests, of which a set fails when the gate is disabled.
- **Depends on:** a ready/land script pair that already pins the head commit, and `fence-by-account-owner` for how the listed text is printed.
- **Recorded:** 2026-12-15
