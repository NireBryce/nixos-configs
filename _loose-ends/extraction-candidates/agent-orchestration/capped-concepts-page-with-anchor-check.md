# capped-concepts-page-with-anchor-check

_Last modified: 2026-12-05_

- **Source:** `wiki/meta/scripts/concepts.py`, for the format, rotation and
  brief; `tools/docchecks/concepts.py` (the lint check),
  `.agents/skills/wiki-concepts/SKILL.md`, `wiki/concepts/`
- **General kernel:** a docs page lists newly introduced project terms
  newest first under a word cap, overflow rotates into an alphabetical
  glossary, every entry names a literal anchor that a deterministic lint
  requires to still exist in a cited file, and a small-model pass over a
  pre-extracted excerpt brief checks meaning only for entries past a
  review age; a second small-model pass over the doc lines added since
  a dated sweep proposes concepts that have no entry; both passes are
  direct CLI calls that refuse to run unless the login is a
  subscription, so they never bill API usage.
- **Strip/replace:** the wiki paths, the cap's source (factcheck.toml
  `[siblings] required-words`), the factcheck plugin API (`Finding`,
  `@check`, REVIEW findings), the `just wiki-concepts` recipe, the Haiku
  model name, the review age (`REVIEW_DAYS`), the `claude` CLI flags
  and the `auth status` fields the billing guard reads.
- **Evidence:** enforcing check (`CONCEPTS` in `just wiki-lint`) with
  fixture tests (`wiki/meta/scripts/test_concepts.py`); no incident yet.
- **Depends on:** none of the other candidate files.
- **Recorded:** 2026-12-05
