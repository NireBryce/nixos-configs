# fence-by-account-owner

_Last modified: 2026-12-15_

- **Source:** `.agents/scripts/gh_text.py`, `.agents/scripts/ship.py` (`feedback`, `summary`, `repo_owner`), `.agents/scripts/where.py` (`title_text`), `tools/docchecks/skill_raw_gh.py`, `wiki/llm-aided-dev/untrusted-text.md`
- **General kernel:** in a public repository an agent treats text from the repository owner's account as the user's words and the title, body, comments and reviews of every other account as data behind an untrusted-text fence; one reader tool applies the rule (fencing everyone when the owner cannot be read), and a lint stops instruction files from telling agents to read such text raw.
- **Strip/replace:** `gh` and GitHub, the `just agent` recipes, the repo-specific fence tool (`untrusted.py`), the known limit that the agent and the user share the owner's account here (agent comments print as the owner's), and the list of raw read commands the lint flags.
- **Evidence:** a review comment passed a READY gate unread (2026-12-14); fixture tests for each rule, including the unknown-owner case; the lint flagged its own documentation while being built.
- **Depends on:** `gate-feedback-key`, and an untrusted-text fence tool in the target repo.
- **Recorded:** 2026-12-15
