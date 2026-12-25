# propose-issue in nixos-configs

**Needs:** bash-guards

- **Search with `just threads "<keywords>"`** in place of the skill's search for
  issues. It searches GitHub issues, `wiki/` and
  `_loose-ends/bugs-pending-submission/` in one pass, and fences issue titles,
  which other people write. Also grep `AGENTS.md`, which it does not search.
- Check the draft with `just agent check-draft --title "<title>" --label <label>
  <body-file>`. The labels are `bug`, `documentation` and `enhancement`.
- A cause that came from a report, a worker or memory is a hypothesis until you
  have read the code or run the reproduction (§51).
- File only in `NireBryce/nixos-configs`, even when the fix belongs upstream
  (nixpkgs, ble.sh, carapace). `workflow-guard-pretooluse.py` asks before a `gh`
  command that changes another repo. Track an upstream bug here with the `bug`
  label, or as a draft in `_loose-ends/bugs-pending-submission/`. Feature
  requests on repos with this repo's owner have their own rule: skill
  `suggest-features`.
- These places record a bug and do not get it worked on: a comment in a module, a
  `history` heading (`boot-durandal.nix`, `WARN-impermanence.nix`,
  `vscode.nix`), `wiki/agent-lessons-learned.md`, and
  `wiki/meta/open-threads.md`. File the issue as well as whichever the bug needs.
- Write the body by "Issue bodies" in
  `wiki/llm-aided-dev/writing-style-guide.md`. Before the last line, add this
  section, on the scale in `wiki/llm-aided-dev/risk-and-impact.md`. Leave it out
  of a bug report that proposes no change:

  ```
  ## Risk and impact
  - **Risk: N/10** -- <what the likely fix could break>
  - **Impact: N/10** -- <who gains what once it is fixed>
  ```

- Report the issue as a markdown link with its full URL (§56).
- This is a homelab, and the repo has gone six months between commits. Propose
  only what would break the next session or boot.
