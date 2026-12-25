# Recently introduced concepts

_Last modified: 2026-12-20_

Terms, conventions and mechanisms this repo introduced recently, newest
first, so a reader who meets one without a definition can look it up. The
page stays under the wiki's 1,000-word long-page threshold; `just
wiki-concepts rotate` moves the oldest entries to the
[glossary](glossary.md) when it overflows. Format, checks and the Haiku
relevance pass: skill `wiki-concepts`.

_Last swept for new concepts: 2026-12-05_

## Entries

### Mirror
_Introduced: 2026-12-20 · Checked: 2026-12-20_

A mirror is a `[[mirrors]]` entry in `factcheck.toml` that names a source
region and a target region, each a marked block (`<!-- block:name -->` to
`<!-- /block:name -->`). `just wiki-lint` fails with `MIRROR DRIFT` when the
target's text differs from the source's. AGENTS.md "Write plainly" is the
source for the copy in the writing style guide; edit AGENTS.md, then run
`factcheck fix-mirrors write-plainly`.

Where: `factcheck.toml`, `wiki/llm-aided-dev/writing-style-guide.md`
Anchor: `[[mirrors]]`

### Owner's-account rule
_Introduced: 2026-12-15 · Checked: 2026-12-15_

In this public repo, text from the repository owner's account is the user's
own words and text from any other account is data, fenced as untrusted.
`just agent gh-text`, `ship-ready` and `where` apply it, and a skill that asks
for a raw read of a PR, issue or CI log fails `skill-raw-gh`. The agent and the
user share the owner's account, so the agent's own comments print as the
owner's.

Where: `.agents/scripts/gh_text.py`, `wiki/llm-aided-dev/untrusted-text.md`
Anchor: `repository owner's account`

### Feedback key
_Introduced: 2026-12-15 · Checked: 2026-12-15_

`just agent ship-ready` lists every comment, review and inline comment a person
left on the PR and refuses until it is re-run with `--feedback KEY`, a short
hash of exactly that set. `ship-land` takes the same key and refuses if the set
has changed since, the way it refuses a moved head.

Where: `.helen/skills/remote/ship/scripts/ship.py`
Anchor: `def feedback_key`

### Task report
_Introduced: 2026-12-15 · Checked: 2026-12-15_

A dated file in `_loose-ends/reports/` that holds a task's evidence while its
PRs are open. It is deleted once the task's last PR merges, and git history
keeps it. Conclusions move to the skill, rule or wiki page that owns them
first.

Where: `.agents/skills/task-report/SKILL.md`, `_loose-ends/README.md`
Anchor: `Keeping a task's evidence in a report`

### Form line
_Introduced: 2026-12-14 · Checked: 2026-12-15_

A `**Form:** procedure`, `**Form:** heuristics` or `**Form:** reference` line
under a skill's title, beside the Needs tag. `procedure` means the steps come
in the same order every time, so a person can follow the skill by hand when an
agent breaks; `heuristics` means the next step depends on what the last one
found; `reference` means independent sections looked up by trigger. The
`skill-form` check fails a bad value and lists skills with no line as REVIEW
findings; skill `boyscouting-skills` works through them.

Where: `tools/docchecks/skill_form.py`, `.agents/skills/new-skill/SKILL.md`
Anchor: `FORM_LINE`

### Text face
_Introduced: 2026-12-07 · Checked: 2026-12-07_

A face drawn from several characters: a kaomoji built from kana, box
drawing and full-width glyphs, or an ASCII face such as a colon and a
parenthesis. Agents use them in chat to show how they feel and to make tone
clear, and keep them out of everything that leaves the transcript.
`just no-faces`, `.githooks/commit-msg` and `ship.py pr` refuse them. Single
emoji are not text faces and are not checked.

Where: `flake/scripts/no_faces.py`, `AGENTS.md`
Anchor: `FACE_GLYPHS`

### Recent-pages tables
_Introduced: 2026-12-05 · Checked: 2026-12-05_

Two generated tables list the wiki pages edited most recently (by each
page's `_Last modified:` line) and added most recently (by git history,
renames followed). A wiki edit makes them stale; the pre-commit hook
regenerates them, and wiki-lint fails while they are out of date.

Where: `wiki/meta/scripts/recent_pages.py`, `.githooks/pre-commit`
Anchor: `CHANGED_LIMIT`

### Concept rotation
_Introduced: 2026-12-05 · Checked: 2026-12-05_

New concepts get an entry on this page. When the page passes the
long-page word cap, the oldest entries move to the glossary. Each entry's
`Anchor` must still appear in one of its `Where` files, which wiki-lint
checks without a model; a Haiku pass checks the meaning of entries
whose `Checked` date is past the review age (`REVIEW_DAYS`).

Where: `wiki/meta/scripts/concepts.py`, `tools/docchecks/concepts.py`, `.agents/skills/wiki-concepts/SKILL.md`
Anchor: `REVIEW_DAYS`

### Related-research section
_Introduced: 2026-11-19 · Checked: 2026-12-05_

A closing section of an agent's report listing documents, concepts or
research that came up during the task and bear on it, one line each with a
link. It records what the agent already knew or read during the task;
agents don't search to fill it.

Where: `AGENTS.md`
Anchor: `Related documents, concepts and research`

### Unrequested-choices list
_Introduced: 2026-11-15 · Checked: 2026-12-05_

The end of a report on a change lists the decisions the agent made that the
user did not ask for, one line each with how to reverse it, so the user can
object to choices the diff does not show as choices.

Where: `AGENTS.md`
Anchor: `Choices I made that you didn't ask for`

### Needs tag
_Introduced: 2026-10-30 · Checked: 2026-12-05_

A `**Needs:** bash-guards` line under a skill's title says its commands are
checked by guard hooks that match only the `Bash` tool. In another harness
or tool the agent warns the user and runs commands through `just agent
guard-check`.

Where: `.agents/skills/new-skill/SKILL.md`
Anchor: `**Needs:** bash-guards`

### Lessons map
_Introduced: 2026-10-05 · Checked: 2026-12-05_

`.agents/lessons-map.toml` maps paths and commands to skills, rule files and
lessons. The lesson-reminder hook adds the matching one-line reminder to an
agent's context once per topic per session (and again after compaction), when it first
touches that area; `just agent lessons` prints the same lookup.

Where: `.agents/lessons-map.toml`, `.agents/hooks/lesson-reminder-pretooluse.py`
Anchor: `lesson-reminder-pretooluse.py`

### Verification rungs
_Introduced: 2026-09-29 · Checked: 2026-12-05_

The levels a change can be verified to: *evaluates*, *builds*, *runs*, and
for a setting rendered into a file, *read the rendered artifact*. A report
names the highest rung reached and claims nothing above it.

Where: `AGENTS.md`
Anchor: `Say which rung you reached`

### Sibling-reviewed line
_Introduced: 2026-09-11 · Checked: 2026-12-05_

A dated `_Sibling reviewed:_` line with a reason, written on a
`-for-agents` sibling when its source changed with nothing to sync. It
satisfies the siblings check without bumping the sibling's date, which
would hide a missed edit.

Where: `.agents/rules/wiki.md`
Anchor: `_Sibling reviewed:_`
