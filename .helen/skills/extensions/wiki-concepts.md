# wiki-concepts in nixos-configs

**Needs:** bash-guards

- **Pages:** `wiki/concepts/recent.md` and `wiki/concepts/glossary.md`. The recent page is
  capped at the wiki's long-page word count: `[siblings] required-words` in `factcheck.toml`,
  counted like `wc -w` over the whole file. `words` in `[wiki-concepts]` of
  `.helen/config.toml` repeats that number for the script, and wiki-lint fails when the two
  differ.
- **Commands:** run the script as `just wiki-concepts <command>`, such as `just wiki-concepts
  rotate` or `just wiki-concepts review --all --direct`. The checks are `just wiki-lint`.
- **When to add an entry:** for a new kind of line in a page, a new check name, a new report
  section or a new hook too. If a term only matters inside one module, its comment is the
  definition.
- **`CONCEPTS` findings of `just wiki-lint`:** a hard one (over the cap, a broken entry, an
  anchor gone) fails the run. A `REVIEW` one says that entries are due for the relevance pass,
  or that the sweep is due. It is not a request to run a pass: tell the user.
- **What `suggest` reads:** the lines added to `AGENTS.md`, the rules, the skills with their
  extensions, and the wiki, without `wiki/experiments/` and the concept pages. `added` in
  `.helen/config.toml` says so.
- **An audit of the docs** (skill `docs-audit-all`) has the relevance pass as a step. Ask for
  the route before the audit starts its workers.
- `tools/docchecks/concepts.py` is what wiki-lint runs. It imports the skill's script, so that
  an entry has one parser.
