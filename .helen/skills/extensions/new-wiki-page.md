# new-wiki-page in nixos-configs

It covers any new page under `wiki/`: a category page for a new homelab service, a
`homelab/` runbook, a top-level topic page. For writing a skill, use skill `new-skill`.
`just wiki-lint` rejects a page that lacks the date line, the Contents block, a sibling
decision or an index entry. The step numbers are the skill's.

- **Step 2, name and place:** kebab-case. `00-INDEX.md` is reserved for a directory's own
  index. Plan the inbound links now: `wiki/00-INDEX.md`, the parent directory's index, or the
  pages that hold the prose this page extracts.
- **Step 3, the parts:** `# Title`, then `_Last modified: YYYY-MM-DD_` right after it (an
  absolute date, today), intro prose, then `## Contents` through `factcheck fix-contents
  <page>`, never by hand. Pass only the page you created, because the insert path also adds
  blocks to exempt pages. Dates follow the rules in skill `docs-sync`.
- **Step 4, the sibling decision:**
  - Under about 1,000 words and human-facing: no `-for-agents.md` yet.
  - Past 1,000 words: add a sibling if the page is long narrative. Otherwise make `## Quick
    facts` the first section (runbooks, how-tos, reference pages). See
    `wiki/meta/style-guide-wiki.md`, "Two audiences per page".
  - Each page of a pair links to the other, and the sibling has its own `_Last modified:`.
  - A `-for-agents.md` sibling never carries Contents. A `-history.md` companion always does,
    and never gets a sibling.
  - A new category page needs no sibling yet. Add one when the page has the accounts of about
    two incidents (`new-homelab-service` step 9 "docs").
- **A category page also needs** `just wiki-gen`, which adds its row to the generated Index
  table in `wiki/config-structure/categories/00-INDEX.md`. Write that row's Imported by cell.
  Add `## Imported by`, naming every importing host. `check_imports` reads whichever copy
  exists (human page, sibling, or both), so grep first.
- **Step 5, register before landing:** add the index rows, and the inbound links from the
  pages it extracts from (leave a pointer, not a duplicate). If the page documents a
  credential, add a `maintenance-schedule` row in the same change.
- **Step 6, the recent-pages tables:** run `just wiki-gen --recent`. The new page joins the
  top of `wiki/meta/recently-created.md`, and of `recently-changed.md` by its date line. The
  pre-commit hook does this at commit time; running it now keeps `just wiki-lint` clean
  before then. The table is rendered from git history, so run `just wiki-lint` again after
  the commit: on 2026-12-15 a commit that added three pages left `recently-created.md` stale
  in CI (the hook was not active in that checkout), and `just wiki-gen --recent` plus a
  follow-up commit fixed it.
- **Step 7:** run `just wiki-lint`. It checks imports, counts, links, anchors, recipes, dates,
  pair rules and generated tables. A clean run means that the page *evaluates* against the
  lint, and not that its facts are right (`docs-sync`).

## If something fails

- **Contents blocks appeared on exempt pages** (`agent-lessons-learned*`, `-for-agents.md`):
  `gen-contents` ran across them (2026-09-11, about 20 pages). Revert those pages, and run
  step 3 again on the new page only.
- **The `siblings` check watches a page with no content:** somebody created an empty "for
  later" sibling. Delete it, and do step 4 again.

See also `wiki/meta/style-guide-wiki.md` (Content shape, Directory hierarchy) and
`wiki/meta/style-guide-wiki-for-agents.md`.
