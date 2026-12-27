# docs-sync in nixos-configs

This skill was `wiki-sync` here until 2026-12-25. The step numbers are the skill's.

- **Scope:** `wiki/`, `AGENTS.md`, `.agents/rules/`, the skills and their extensions, and
  `book/src/`. The rule is in `wiki/00-INDEX.md` and `wiki/meta/style-guide-wiki.md`: the
  session whose change makes a page stale corrects it in the same change, and not in a
  follow-up. Skip the skill when no doc describes what the change touches, which holds for
  most small edits inside one module. Grep first instead of opening every page.

## Triggers

- Moving or renaming a file that a wiki page links to.
- Changing a fact that a page states as current: the members of a category, an import
  list, a command, a path, a stateVersion, a host count. Whether a host has switched or
  booted is not a wiki fact: check it live (`AGENTS.md`, State).
- Fixing a bug that `open-threads.md` describes as open, or finding a new one worth
  recording there.
- Reorganizing categories, splitting a module, or anything else that changes which
  directory something lives under.
- Adding a `just agent` script (skill `agent-scripts`): add one line that names it on the
  `-for-agents` page for its topic, where an agent doing that task will look. If no page
  fits, skip it.
- Introducing a term, convention or mechanism that a reader will meet without a
  definition: add an entry to `wiki/concepts/recent.md` (skill `wiki-concepts`). After
  renaming or removing one that has an entry, wiki-lint's `CONCEPTS` check fails until the
  entry follows.

Three narrower cases have their own instructions. Read them first:

- **Files or directories moved:** `git mv` them, then run `just agent move-refs` (with
  `--dry-run` first). It rewrites markdown links and bare path mentions repo-wide, and
  prints `REVIEW` lines for code that builds a moved path from pieces or counts directories
  up (`parents[2]`), which no link check sees. Read every `REVIEW` line, then run `just
  wiki-lint`.
- **Module added, removed or renamed, or category membership changed:** skill
  `new-flake-module`, "Keep the wiki in sync". Update the category's
  `wiki/config-structure/categories/<name>.md` and its `-for-agents.md` sibling, and run
  `just wiki-gen` for the tables in `wiki/config-structure/categories/00-INDEX.md`.
- **Host added, or its category imports changed:** the wiring step of skill
  `new-host-config`. Run `just wiki-gen` for the table in `wiki/fleet/hosts.md` and write
  the new row's Role. Then update the "Imported by" line on every affected
  `wiki/config-structure/categories/*.md`.

## Generated tables

- **Do not hand-edit a table** between `<!-- generated:<name> ... -->` and `<!-- /generated
  -->`. Change the source that the marker names, then run `just wiki-gen`. Only the columns
  that the marker calls hand-written are yours to edit. `wiki-lint`'s `generated` check
  names a stale region, and the fix is always `just wiki-gen`. Do not bump the date for a
  regeneration (`wiki/meta/style-guide-wiki.md`, "Generated tables").
- **The recent-pages tables** (`wiki/meta/recently-changed.md`,
  `wiki/meta/recently-created.md`) go stale when a page's `_Last modified:` line is bumped,
  or a page is added, moved or deleted. The pre-commit hook regenerates them when a commit
  stages a wiki page. Without the hook, run `just wiki-gen --recent` before committing and
  `just wiki-lint` after it: `just wiki-lint` fails until the table matches the committed
  history (observed 2026-12-15 after a commit that added three pages).

## Steps 2 and 3: find and read the pages

- Search every tracked file, as the skill says. Claims about the config are also in
  `AGENTS.md`, `.agents/rules/`, the skills and their extensions, `book/src/`, `README.md`
  and comments in `flake/`. In `wiki/`, usual hits for a structural change are
  `wiki/config-structure/categories/00-INDEX.md`, `wiki/fleet/hosts.md`,
  `wiki/config-structure/architecture.md`, and `wiki/meta/open-threads.md` for anything
  tracked as pending.
- Derive the state again with `just modules`, `hostname` or the file itself.

## Step 4: edit the page

Edit by `wiki/meta/style-guide-wiki.md`:

- Write absolute dates (`2026-08-23`).
- Recompute relative links for the file's depth, and verify that each one resolves.
- Use kebab-case names. `00-INDEX.md` is reserved for a directory's own index.
- If a fix grows into prose that argues a fact, put the fact in the linked file's own
  header instead.
- **Bump `_Last modified: YYYY-MM-DD_`**, right after the title, to today on every page
  that you edited, and not on pages that you only read. `factcheck dates` (in `just
  wiki-lint`) catches only a missing or malformed line, never a stale date.

## Step 4: edit the sibling too

- **Edit the `-for-agents` sibling of every page that you touched, in the same change.**
  Long narrative pages are pairs (`wiki/meta/style-guide-wiki.md`, "Two audiences per
  page"). An agent reads the sibling, so a stale fact there does more harm.
- **Keep the fact in both halves of a pair**, each in its own words. The skill's advice to
  turn a repeated fact into a pointer is not for a sibling: an agent reads only that half.
- **A page with no sibling that opens with `## Quick facts`** is the folded shape: update
  that section in place if your edit changes a fact that it states. If a sibling restates
  its page near-verbatim, or every change has to be made to both, consider making one page
  of them (the style guide says when). Do that in a separate change.
- **`factcheck siblings`** (in `just wiki-lint`) fails when a sibling's `_Last modified:_`
  is earlier than its source's. **Do not satisfy it by bumping the sibling's date**,
  because the check then passes although the sibling is still out of date. Edit the
  sibling, then set its date.
- **If the source edit has nothing to sync** (a reorder, a typo, rewording of a fact that
  the sibling states its own way), say so on the sibling, under its `_Last modified:_`
  line:

  ```
  _Sibling reviewed: 2026-09-11 -- header reorder, no facts moved_
  ```

  A reviewed date at or after the source's clears the finding. The reason is required, so
  that a reviewer can check it in the diff. A date in the future is a finding.
- **The story goes on one page only.** The human page says how something was verified, and
  the sibling gives the conclusion. The check still reports the newer date of the human
  page, so add `_Sibling reviewed:_` once you have confirmed that the sibling needs no
  edit. (Before 2026-09-11 this said to bump the sibling's date, contradicting the rule
  above.)
- **`## Imported by` may live on either page or on both.** `check_imports` checks whichever
  exist. Grep, and update every copy.

## See also

- `wiki/meta/style-guide-wiki.md` (house rules), `wiki/meta/style-guide-wiki-for-agents.md`
  (checklist), `wiki/00-INDEX.md` ("keeping this from rotting").
- Skills `new-flake-module`, `new-host-config`, and `new-wiki-page` for creating a page.
  This skill starts from an existing one.
