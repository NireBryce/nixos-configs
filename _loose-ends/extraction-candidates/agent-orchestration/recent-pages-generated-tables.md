# recent-pages generated tables

_Last modified: 2026-12-05_

- **Source:** `wiki/meta/scripts/recent_pages.py`, its regions in
  `wiki/meta/scripts/wiki_gen.py` and `tools/docchecks/recent_regions.py`,
  the regeneration step in `.githooks/pre-commit`.
- **General kernel:** a docs tree keeps "recently changed" and "recently
  created" tables as generated regions: changed comes from each page's
  own date line, so mechanical edits don't count, and created comes from
  git history with renames followed. A lint fails while either is stale,
  and a pre-commit hook regenerates them for commits that touch a page.
- **Strip/replace:** the `wiki/` and `wiki/meta/` paths, the
  `_Last modified:` line format, the `-for-agents` exclusion, the
  limits (15 and 5), the `just wiki-gen --recent` entry point.
- **Evidence:** none yet (added 2026-12-05). The lint is tested against
  a bumped date and a new page (`test_wiki_gen.py` class `Recent`).
- **Depends on:** a generated-region writer and lint (factcheck's
  `generated` check); a per-page date-line convention.
- **Recorded:** 2026-12-05
