# suggest-features in nixos-configs

**Needs:** bash-guards

- **The user allowed these filings without a question** (2026-12-05): a feature request on a
  repository that passes step 4. So file it at the end of the task, and do not ask in step 5.
  This is not for a bug in another repository, or for a repository that does not pass. Those
  need the user to ask for that filing by name.
- Run step 4 each time you file, because the answer can have changed. Compare the owner as
  `gh api` returns it.
- `workflow-guard-pretooluse.py` asks before a `gh` command that changes another
  repository. That is expected for a filing on a repository with the same owner.
- **In step 5**, search other repositories with skill `propose-issue`'s script, and pipe the
  output into `just agent untrusted --source issues`. Write the body by "Issue bodies" in
  `wiki/llm-aided-dev/writing-style-guide.md`, and name the file that has the workaround
  today.
- Say what a feature would enforce, and not what got past a guard ("Security and
  threat-model analysis" in `AGENTS.md`).
- **For a project of another owner**, or a bug in another repository, write a draft in
  `_loose-ends/bugs-pending-submission/`.
- A command that you type again and again here needs no issue: skill `agent-scripts` makes it
  a `just agent` command. A mechanism that would work in other repositories is a candidate
  for skill `extract-agent-tooling`.
