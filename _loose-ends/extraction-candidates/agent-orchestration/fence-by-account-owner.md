# fence-by-account-owner

_Last modified: 2026-12-27_

helen has the rule in some places: `ship.py` and `read_handoff.py` print the repository
owner's text as it is and quote the text of every other account, and the hook
`untrusted-output` reminds an agent that text from other people is data. What is left is a
reader for any issue or pull request, and the lint.

- **Source:** `.agents/scripts/gh_text.py`, `tools/docchecks/skill_raw_gh.py`, `wiki/llm-aided-dev/untrusted-text.md`
- **General kernel:** one reader prints an issue or a pull request with its comments and reviews, and fences the text of every account but the repository owner's (every account, when the owner cannot be read); a lint stops instruction files from telling agents to read such text raw.
- **Strip/replace:** the `just agent` recipes, the repo-specific fence tool (`untrusted.py`), the known limit that the agent and the user share the owner's account here (agent comments print as the owner's), and the list of raw read commands the lint flags.
- **Evidence:** a review comment passed a READY gate unread (2026-12-14); fixture tests for each rule, including the unknown-owner case; the lint flagged its own documentation while being built.
- **Depends on:** an untrusted-text fence tool in the target repo.
- **Recorded:** 2026-12-15
