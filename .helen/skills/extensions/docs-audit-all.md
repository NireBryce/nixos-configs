# docs-audit-all in nixos-configs

- **It covers** every wiki page, `.agents/rules/*.md`, skill, extension in
  `.helen/skills/extensions/` and `AGENTS.md` claim. `[docs-audit-all]` in
  `.helen/config.toml` lists them.
- **Step 1:** run `just wiki-lint` and `just wiki-stale-refs`. A clean `just wiki-lint` checks
  links, dates and siblings, and not whether a described behavior is true. Before the first
  pass (commit `0abcb9de`), the lint reported nothing, and the pass still corrected about 50
  errors.
- **Step 2:** run the scripts as `just agent doc-drift [--top N]` and `just agent
  doc-partition [--agents N]`. A `-for-agents` pair goes to one owner.
- **Step 3, add to the prompt:** follow the sibling rule and the `_Last modified:_` date-line
  rule. The command to run at the end is exactly `just wiki-lint`, and not a script path that
  the agent guessed. The concept pages are in `wiki/concepts/`: their owner runs `just
  wiki-concepts review --all` with the route that the user chose, or reads `just wiki-concepts
  brief --all` on "not now".
- **Step 5:** an agent has reported a correct link as wrong before, so check each finding.
  Facts about running hardware stay unverified.
- **Step 6:** skim the diff by skill `trim-docs`, for vague phrasing and for edits that shifted
  a sentence's meaning.
- **Step 7:** run `just wiki-lint` (the diff is docs-only; skill `ship`, step 1), make one
  commit, then `ship`. If the audit also changed code, run `just agent preflight-brief`. State
  the rung: this *evaluates* (lint); it does not build or run.
