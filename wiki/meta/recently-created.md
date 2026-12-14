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
| [56. Link a PR or issue as a markdown link with its full URL](../agent-lessons-learned/56-link-prs-as-full-urls.md) | `wiki/agent-lessons-learned/56-link-prs-as-full-urls.md` | 2026-12-14 |
| [55. A test that commits ignores the user's git config](../agent-lessons-learned/55-test-commits-ignore-user-git-config.md) | `wiki/agent-lessons-learned/55-test-commits-ignore-user-git-config.md` | 2026-12-05 |
| [Recently introduced concepts](../concepts/recent.md) | `wiki/concepts/recent.md` | 2026-12-05 |
| [Concepts glossary](../concepts/glossary.md) | `wiki/concepts/glossary.md` | 2026-12-05 |
| [plasma-manager](../config-structure/plasma-manager.md) | `wiki/config-structure/plasma-manager.md` | 2026-11-28 |

<!-- /generated -->

## How it stays current

The table is a generated region: `just wiki-gen` rewrites it from git
history, and `just wiki-lint` fails while it is stale. It needs full
history, so a shallow clone reports a generator error for this region
instead of a wrong table. The pre-commit hook runs `just wiki-gen
--recent` when a commit touches a wiki page and stages the result. Row
logic: `wiki/meta/scripts/recent_pages.py`.
