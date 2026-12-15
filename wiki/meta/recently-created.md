# Recently created pages

_Last modified: 2026-12-05_

The 5 wiki pages added most recently, newest first, by the date git first
recorded each one under `wiki/`. A moved or renamed page keeps its
original date. A page not yet committed counts as created today. A
`-for-agents` sibling isn't listed separately. Pages changed recently:
[recently-changed.md](recently-changed.md).

## Contents

- [Pages](#pages)
- [How it stays current](#how-it-stays-current)

## Pages

<!-- generated:recently-created -- from git history of wiki/, renames followed, newest 5; uncommitted pages count as today, by `just wiki-gen`; change the source, not this table -->

| Page | Path | Created |
|---|---|---|
| [60. A session-start line that says a safety net is off is a finding](../agent-lessons-learned/60-a-session-start-line-that-says-a-safety-net-is-off.md) | `wiki/agent-lessons-learned/60-a-session-start-line-that-says-a-safety-net-is-off.md` | 2026-12-15 |
| [59. A rule's documentation can trip its own check](../agent-lessons-learned/59-a-rules-documentation-can-trip-its-own-check.md) | `wiki/agent-lessons-learned/59-a-rules-documentation-can-trip-its-own-check.md` | 2026-12-15 |
| [58. Look at usage before building a helper](../agent-lessons-learned/58-look-at-usage-before-building-a-helper.md) | `wiki/agent-lessons-learned/58-look-at-usage-before-building-a-helper.md` | 2026-12-15 |
| [57. Run a new check on the real repo before wiring it in](../agent-lessons-learned/57-run-a-new-check-on-the-real-repo.md) | `wiki/agent-lessons-learned/57-run-a-new-check-on-the-real-repo.md` | 2026-12-15 |
| [56. Link a PR or issue as a markdown link with its full URL](../agent-lessons-learned/56-link-prs-as-full-urls.md) | `wiki/agent-lessons-learned/56-link-prs-as-full-urls.md` | 2026-12-14 |

<!-- /generated -->

## How it stays current

The table is a generated region: `just wiki-gen` rewrites it from git
history, and `just wiki-lint` fails while it is stale. It needs full
history, so a shallow clone reports a generator error for this region
instead of a wrong table. The pre-commit hook runs `just wiki-gen
--recent` when a commit touches a wiki page and stages the result. Row
logic: `wiki/meta/scripts/recent_pages.py`.
