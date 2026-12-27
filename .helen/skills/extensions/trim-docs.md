# trim-docs in nixos-configs

- **It covers** the wiki, `.agents/skills/*/SKILL.md`, `AGENTS.md` and the notes under
  `_loose-ends/`. A stale fact is for `docs-sync`, a new page for `new-wiki-page`, and
  comments in a module follow `wiki/config-structure/module-style-guide.md`.
- **Steps 1 and 6:** the checks are `just wiki-lint`. Hard findings must be zero after the
  trim, and REVIEW findings must not have grown.
- **After a big trim**, run `just wiki-restatement`. It lists prose that is now in two
  places. When the fact changes, one of them is easily missed.
- **After any change to a heading**, run `factcheck fix-contents <page>`.
- **Tone:** `AGENTS.md`, "Write plainly", has the full list. If shorter text is not the goal,
  use skill `plain-prose`.
- **Rung:** say "lint passes, nothing built or run".

## What lint pins in place

`factcheck` checks these through `just wiki-lint`:

- **"Imported by" sections, and the Imported by column of the Index table in
  `categories/00-INDEX.md`.** Name every importing host, or use the exact blanket phrase
  ("all 3 NixOS hosts", "all four hosts"). Naming a host to say that it does *not* import is
  fine (REVIEW, not failure). The table's other columns are generated: never trim inside a
  `<!-- generated:... -->` region.
- **The `.sops.yaml ... enrolls ... —` sentence** in `impermanence-and-secrets.md` and
  `.agents/rules/secrets.md`. Keep the em-dash terminator and the full host list.
- **`## Contents` blocks** match the page's headings.
- **The `_Last modified: YYYY-MM-DD_` line** right after the title. Set it to today on every
  page whose text you change, and leave it alone on a page that you only read again.
- **`<page>-for-agents.md` siblings.** A sibling dated earlier than its source is a hard
  finding, so check the sibling in the same pass. `factcheck siblings` requires the link
  between the two in both directions.
- **Anchors.** Grep `page.md#` across `wiki/` and `AGENTS.md` before you rename a heading.
- **The § numbers of `agent-lessons-learned`** are cited across the repo. Never renumber,
  merge or drop one.
- **Concept entries** in `wiki/concepts/`. Keep each entry's date line and its `Where:` and
  `Anchor:` lines, which the `CONCEPTS` check parses. Make room on `recent.md` with
  `just wiki-concepts rotate` (skill `wiki-concepts`). A shortened entry no longer defines
  its term.

## Keep, too

Host names, and the asymmetries between apps.

## Trimming a pair

- **The human page** keeps its prose. Cut narration, repeated incidents and piled-up
  cross-references, and not the explanation. It may be long.
- **The sibling** is trimmed toward density: only what a reader needs to act, and no story.
  Its budget of 50% of the words is a REVIEW finding, never a failure
  (`wiki/meta/style-guide-wiki.md`, "Two audiences per page"). Do not cut a command or an
  option name to meet it. It is the one place in `wiki/` where readable prose is not the
  goal.
