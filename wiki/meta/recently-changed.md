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
| [Monitoring the QNAP (`ts-hive`)](../homelab/qnap-monitoring.md) | `wiki/homelab/qnap-monitoring.md` | 2026-12-30 |
| [Recently introduced concepts](../concepts/recent.md) | `wiki/concepts/recent.md` | 2026-12-29 |
| [Conventions & workflow](../config-structure/conventions.md) | `wiki/config-structure/conventions.md` | 2026-12-29 |
| [Writing style guide](../llm-aided-dev/writing-style-guide.md) | `wiki/llm-aided-dev/writing-style-guide.md` | 2026-12-29 |
| [`hardware` — `hardware-config/hardware/` (+ nested `amd`)](../config-structure/categories/hardware.md) | `wiki/config-structure/categories/hardware.md` | 2026-12-28 |
| [54. Name variables for what they hold](../agent-lessons-learned/54-name-variables-for-what-they-hold.md) | `wiki/agent-lessons-learned/54-name-variables-for-what-they-hold.md` | 2026-12-26 |
| [Claude language examples](../llm-aided-dev/claude-language-examples.md) | `wiki/llm-aided-dev/claude-language-examples.md` | 2026-12-26 |
| [Claude Code cloud sessions: plan and runbook](../llm-aided-dev/cloud-sessions.md) | `wiki/llm-aided-dev/cloud-sessions.md` | 2026-12-26 |
| [Where skills live, and how an agent loads one](../llm-aided-dev/skill-locations.md) | `wiki/llm-aided-dev/skill-locations.md` | 2026-12-26 |
| [Traps & skills](traps-and-skills.md) | `wiki/meta/traps-and-skills.md` | 2026-12-26 |
| [`flake.lock` updates](../upkeep-and-admin/flake-lock-weekly-bump.md) | `wiki/upkeep-and-admin/flake-lock-weekly-bump.md` | 2026-12-26 |
| [Fleet maintenance](../upkeep-and-admin/maintenance.md) | `wiki/upkeep-and-admin/maintenance.md` | 2026-12-26 |
| [52. A step that deletes by name takes the name from verified facts](../agent-lessons-learned/52-derive-deletes-from-verified-facts.md) | `wiki/agent-lessons-learned/52-derive-deletes-from-verified-facts.md` | 2026-12-25 |
| [Concepts glossary](../concepts/glossary.md) | `wiki/concepts/glossary.md` | 2026-12-25 |
| [`desktop-env` — `general-config/desktop-env/`](../config-structure/categories/desktop-env.md) | `wiki/config-structure/categories/desktop-env.md` | 2026-12-25 |

<!-- /generated -->

## How it stays current

The table is a generated region: `just wiki-gen` rewrites it from the
pages' date lines, and `just wiki-lint` fails while it is stale. The
pre-commit hook runs `just wiki-gen --recent` when a commit touches a wiki
page and stages the result, so the table moves in the same commit. Without
the hook (`just install-hooks`), run `just wiki-gen` yourself. Row logic:
`wiki/meta/scripts/recent_pages.py`.
