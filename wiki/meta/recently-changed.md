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
| [20. A pipeline reports the exit status of its last command](../agent-lessons-learned/20-pipeline-exit-status.md) | `wiki/agent-lessons-learned/20-pipeline-exit-status.md` | 2026-12-21 |
| [Recently introduced concepts](../concepts/recent.md) | `wiki/concepts/recent.md` | 2026-12-20 |
| [Claude language examples](../llm-aided-dev/claude-language-examples.md) | `wiki/llm-aided-dev/claude-language-examples.md` | 2026-12-20 |
| [Writing style guide](../llm-aided-dev/writing-style-guide.md) | `wiki/llm-aided-dev/writing-style-guide.md` | 2026-12-20 |
| [`boot` — `general-config/boot/`](../config-structure/categories/boot.md) | `wiki/config-structure/categories/boot.md` | 2026-12-16 |
| [`virtualization` — `homelab-config/homelab/virtualization/`](../config-structure/categories/virtualization.md) | `wiki/config-structure/categories/virtualization.md` | 2026-12-16 |
| [Tenacity: SD card reader gets stuck, and the lock screen's YubiKey prompt](../experiments/tenacity-sd-reader-enumeration.md) | `wiki/experiments/tenacity-sd-reader-enumeration.md` | 2026-12-16 |
| [Monitoring the QNAP (`ts-hive`)](../homelab/qnap-monitoring.md) | `wiki/homelab/qnap-monitoring.md` | 2026-12-16 |
| [Claude Code cloud sessions: plan and runbook](../llm-aided-dev/cloud-sessions.md) | `wiki/llm-aided-dev/cloud-sessions.md` | 2026-12-16 |
| [Temporary patches and hacks](../upkeep-and-admin/temporary-patches-and-hacks.md) | `wiki/upkeep-and-admin/temporary-patches-and-hacks.md` | 2026-12-16 |
| [Lessons learned](../agent-lessons-learned.md) | `wiki/agent-lessons-learned.md` | 2026-12-15 |
| [57. Run a new check on the real repo before wiring it in](../agent-lessons-learned/57-run-a-new-check-on-the-real-repo.md) | `wiki/agent-lessons-learned/57-run-a-new-check-on-the-real-repo.md` | 2026-12-15 |
| [58. Look at usage before building a helper](../agent-lessons-learned/58-look-at-usage-before-building-a-helper.md) | `wiki/agent-lessons-learned/58-look-at-usage-before-building-a-helper.md` | 2026-12-15 |
| [59. A rule's documentation can trip its own check](../agent-lessons-learned/59-a-rules-documentation-can-trip-its-own-check.md) | `wiki/agent-lessons-learned/59-a-rules-documentation-can-trip-its-own-check.md` | 2026-12-15 |
| [60. A session-start line that says a safety net is off is a finding](../agent-lessons-learned/60-a-session-start-line-that-says-a-safety-net-is-off.md) | `wiki/agent-lessons-learned/60-a-session-start-line-that-says-a-safety-net-is-off.md` | 2026-12-15 |

<!-- /generated -->

## How it stays current

The table is a generated region: `just wiki-gen` rewrites it from the
pages' date lines, and `just wiki-lint` fails while it is stale. The
pre-commit hook runs `just wiki-gen --recent` when a commit touches a wiki
page and stages the result, so the table moves in the same commit. Without
the hook (`just install-hooks`), run `just wiki-gen` yourself. Row logic:
`wiki/meta/scripts/recent_pages.py`.
