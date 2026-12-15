# Recently changed pages

_Last modified: 2026-12-05_

The 15 wiki pages whose content changed most recently, newest first, by
each page's `_Last modified:` line. Edits that don't bump that line (a
typo fix, a regenerated table) don't move a page. A `-for-agents` sibling
isn't listed separately; its human page links to it. Pages created
recently: [recently-created.md](recently-created.md).

## Contents

- [Pages](#pages)
- [How it stays current](#how-it-stays-current)

## Pages

<!-- generated:recently-changed -- from the `_Last modified:` line of each wiki page, newest 15, by `just wiki-gen`; change the source, not this table -->

| Page | Path | Last modified |
|---|---|---|
| [Lessons learned](../agent-lessons-learned.md) | `wiki/agent-lessons-learned.md` | 2026-12-14 |
| [56. Link a PR or issue as a markdown link with its full URL](../agent-lessons-learned/56-link-prs-as-full-urls.md) | `wiki/agent-lessons-learned/56-link-prs-as-full-urls.md` | 2026-12-14 |
| [Recently introduced concepts](../concepts/recent.md) | `wiki/concepts/recent.md` | 2026-12-14 |
| [blesh (bash line editor)](../config-structure/categories/shell-config/blesh.md) | `wiki/config-structure/categories/shell-config/blesh.md` | 2026-12-14 |
| [Wiki style guide](styleguide.md) | `wiki/meta/styleguide.md` | 2026-12-14 |
| [Architecture & module system](../config-structure/architecture.md) | `wiki/config-structure/architecture.md` | 2026-12-11 |
| [Open threads](open-threads.md) | `wiki/meta/open-threads.md` | 2026-12-11 |
| [Temporary patches and hacks](../upkeep-and-admin/temporary-patches-and-hacks.md) | `wiki/upkeep-and-admin/temporary-patches-and-hacks.md` | 2026-12-10 |
| [Wiki](../00-INDEX.md) | `wiki/00-INDEX.md` | 2026-12-07 |
| [Module style guide](../config-structure/module-style-guide.md) | `wiki/config-structure/module-style-guide.md` | 2026-12-07 |
| [Tenacity: SD card reader gets stuck, and the lock screen's YubiKey prompt](../experiments/tenacity-sd-reader-enumeration.md) | `wiki/experiments/tenacity-sd-reader-enumeration.md` | 2026-12-07 |
| [55. A test that commits ignores the user's git config](../agent-lessons-learned/55-test-commits-ignore-user-git-config.md) | `wiki/agent-lessons-learned/55-test-commits-ignore-user-git-config.md` | 2026-12-05 |
| [Concepts glossary](../concepts/glossary.md) | `wiki/concepts/glossary.md` | 2026-12-05 |
| [Auto-suspend hang on nire-durandal](../experiments/durandal-auto-suspend-hang.md) | `wiki/experiments/durandal-auto-suspend-hang.md` | 2026-12-03 |
| [`desktop-env` — `general-config/desktop-env/`](../config-structure/categories/desktop-env.md) | `wiki/config-structure/categories/desktop-env.md` | 2026-11-28 |

<!-- /generated -->

## How it stays current

The table is a generated region: `just wiki-gen` rewrites it from the
pages' date lines, and `just wiki-lint` fails while it is stale. The
pre-commit hook runs `just wiki-gen --recent` when a commit touches a wiki
page and stages the result, so the table moves in the same commit. Without
the hook (`just install-hooks`), run `just wiki-gen` yourself. Row logic:
`wiki/meta/scripts/recent_pages.py`.
