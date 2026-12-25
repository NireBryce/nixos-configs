# Concepts glossary

_Last modified: 2026-12-25_

Concepts that have aged off [recently introduced concepts](recent.md),
alphabetical. Entries arrive here through `just wiki-concepts rotate`, keep
the same format, and stay under the same checks: wiki-lint fails an entry
whose anchor is gone, and the Haiku pass in skill `wiki-concepts` reviews
the meaning of any entry past the review age. Delete an entry whose
concept the repo no longer has; git history keeps it.

## Entries

### Pair
_Introduced: 2026-09-11 · Checked: 2026-12-05_

A wiki page over 1,000 words split in two: `<page>.md` explains for a
human reading cold, `<page>-for-agents.md` holds the same facts at maximum
density. The siblings check fails when the sibling's date falls behind its
source's.

Where: `.agents/rules/wiki.md`, `factcheck.toml`
Anchor: `-for-agents.md`

### Quick facts section
_Introduced: 2026-10-01 · Checked: 2026-12-05_

The other allowed shape for a page over 1,000 words: one page whose first
section is `## Quick facts`. Used for runbooks and how-tos, where a sibling
only restated the page.

Where: `.agents/rules/wiki.md`, `factcheck.toml`
Anchor: `Quick facts`

### Sibling-reviewed line
_Introduced: 2026-09-11 · Checked: 2026-12-05_

A dated `_Sibling reviewed:_` line with a reason, written on a
`-for-agents` sibling when its source changed with nothing to sync. It
satisfies the siblings check without bumping the sibling's date, which
would hide a missed edit.

Where: `.agents/rules/wiki.md`
Anchor: `_Sibling reviewed:_`
