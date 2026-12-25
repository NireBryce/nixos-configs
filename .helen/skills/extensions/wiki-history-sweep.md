# wiki-history-sweep in nixos-configs

The history at the bottom of a `.nix` module is for skill `trim-history`. The step numbers
are the skill's.

- **Step 1:** run `just wiki-history-candidates`, with `--min 6` for stronger hits only, or
  `--page wiki/config-structure/categories/reverse-proxy.md` for one page. It is the skill's
  script. What the markers mean is in the script's code.
- **Step 3: one companion for each category, and not for each page.** `5cdd8b2b` moved
  backup-runbook's background into `categories/backup-history.md`, not
  `backup-runbook-history.md`. Confirm that the companion exists, or that its absence is
  intended.
- **A page that spans several categories has no single destination**, and the script says `no
  page of its own`. The worked example was the old `homelab/pending-setup.md` checklist
  (items for git-forge, backup, monitoring, shortlinks), settled on 2026-10-01 by moving open
  items to issues. For any new case, ask instead of settling it yourself, because the choice
  sets precedent. Issue 288 records the question.
- **Step 5:** `68b99813` is the shape to follow for the summary and the link.
- **Step 6:** give both pages today's `_Last modified:_` date. Update the `-for-agents`
  sibling in the same change, or `siblings` fails (`docs-sync` step 4). A sweep usually
  changes the sibling, since it carries the conclusion that the summary and link replace. Run
  `factcheck fix-contents <page>` on the pages that you changed, and do not hand-edit the
  Contents block.
- **Step 7:** run `just wiki-lint`, then `just wiki-history-candidates` on the swept page.

## Why this exists here

The pattern was created in one pass (`68b99813`, 2026-09-02, six category pages) and reused
once by 2026-09-11 (`5cdd8b2b`, 2026-09-06, `homelab/backup-runbook.md` rewritten as a
command reference). No check asks for it. `wiki/meta/style-guide-wiki.md`, "Directory
hierarchy", documents the pattern and points here for the procedure (issue 288).

## Worked examples for the test

The house style explains live mechanisms through the story of their discovery. `68b99813`
correctly kept shortlinks' `AF_NETLINK` requirement, monitoring's
`grafana-secret-key-setup.service`, reverse-proxy's `handle`-vs-`handle_path` split, and
virtualization's default-network gating.

The script still scores these three, confirmed 2026-09-11. Do not move them:

- `categories/landing.md` "Two things that could have gone quietly wrong, and didn't":
  confirmed-live facts, and it states the fix if either changes (`alt-status-codes: [302]`).
- `categories/shell-config/blesh.md` `read: not a valid identifier`: the diagnosis is
  history-shaped, but the upstream bug is still open.
- `categories/system.md` "Containers vs. virtualization — no longer filed here": the trap is
  live, and it is where someone remembering the old location looks.

**A reason to stay that ended:** `reverse-proxy.md`'s `handle`-vs-`handle_path` section was
kept on 2026-09-02 because it explained a live setting. Path-prefix routes were retired on
2026-09-07 (each app got its own vhost), so no shared prefix remains and the same words are
no longer load-bearing. The script scores words, so it cannot see this. Only reading the
current config does.

## If something fails

- **Contents blocks appeared on pages that should not have them:** `gen-contents` was run
  across all pages. `-for-agents.md` siblings, `agent-lessons-learned.md` and its articles are
  exempt, and the insert path adds a block anyway (about 20 pages on 2026-09-11). Revert those
  pages, and pass only pages you changed.
- **A `-history.md` lost its Contents block:** it needs no `-for-agents` sibling, and it does
  keep `## Contents`. `factcheck.toml`'s `[siblings] exempt` covers `-history.md`;
  style-guide-wiki's Contents exception covers only `agent-lessons-learned*` and
  `-for-agents.md`. An earlier version of this skill had it backwards, and
  `reverse-proxy-history.md` lost its block (2026-09-12). `check_contents` reports **MISSING
  CONTENTS** for a page that is not exempt and has headings but no block. Restore it with
  `factcheck fix-contents <page>`.
