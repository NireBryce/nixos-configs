# How the repo remembers things

_Last modified: 2026-12-28_

Agent sessions start with no memory of earlier ones. This repo stores what
they learned in files, sorted by when each file needs to be in an agent's
context. These files replace the built-in memory of the agent's program, which
contributors turn off. A file that loads every session has to be short; a file
that loads only for one task can be long. This page lists the tiers, says what
each one is for, and says where new knowledge goes. `AGENTS.md` has the short
version.

## Contents

- [Quick facts](#quick-facts)
- [Built-in memory stays off](#built-in-memory-stays-off)
- [The tiers](#the-tiers)
- [Reading it](#reading-it)
- [Writing it](#writing-it)
- [What keeps it accurate](#what-keeps-it-accurate)
- [What is enforced](#what-is-enforced)
- [Related](#related)

## Quick facts

- Turn off the built-in memory. In Claude Code, set `"autoMemoryEnabled": false`
  in `.claude/settings.local.json`.
- Before you work on an area, run `just agent lessons <path>` and match the task
  against the skill listing.
- Commit what you learned, in the file that [Writing it](#writing-it) names. The
  next session sees neither the chat nor your own notes.
- Path rules, reminders and guard hooks work only in Claude Code, and only when
  it loads this repo's settings.
- A lesson marked `Enforced: none` works only if an agent reads it.

## Built-in memory stays off

Some programs keep a memory of their own. Claude Code has one, called auto
memory, which is on by default in local sessions. It writes notes under
`~/.claude/projects/`, outside the repo. Contributors turn it off here for
three reasons:

- Only one person has the notes, so other contributors and cloud sessions repeat
  the same mistakes.
- Nobody reviews the notes, and no check compares them with the repo.
- A note stays the same when the file that it describes changes, so an agent can
  get two answers that contradict each other.

In Claude Code, `"autoMemoryEnabled": false` turns it off, and so does the
environment variable `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`. Both also turn off the
memory of subagents ([Claude Code's
documentation](https://code.claude.com/docs/en/memory), read 2026-12-28). Put the
setting in `.claude/settings.local.json` to change only your clone of this repo.

As of 2026-12-28, `.agents/settings.json` does not have the setting, so each
contributor turns the memory off. [helen issue
79](https://github.com/NireBryce/helen/issues/79) tracks a trial of the shared
setting in helen, before it comes to this repo.

If your agent already has notes about this repo, compare them with the files
here. Commit what is true and missing, by the table in [Writing
it](#writing-it). The notes are then no longer needed. An agent asks the user
before it deletes them.

## The tiers

| Tier | Loads | Lives in | Holds |
|---|---|---|---|
| Always | Every session | `AGENTS.md` (`CLAUDE.md` is a symlink to it); the skill listing (each skill's `description` and `when_to_use`) | Rules that apply to every task; one trigger line per skill |
| Session start | When the session opens | `.agents/hooks/session-start.sh` | Hostname, branch, worktree, dirty count, `core.hooksPath`, the `just agent` helper names |
| Path rules | When a file matching a rule's `paths:` is read (Claude Code) | `.agents/rules/*.md` | Detail for one area: flake modules, Home Manager, impermanence, scripts, agent config |
| Reminders | The first edit or command that touches an area, once per topic per session or subagent, and again after a compaction | `.agents/lessons-map.toml`, delivered by `lesson-reminder-pretooluse.py` | One line per area, with the skill, rule file and lesson numbers behind it |
| Skills | When the task matches the skill's trigger | `.agents/skills/<name>/SKILL.md` | A procedure or a trap, in full |
| Wiki | When looked up | `wiki/`, entered through `wiki/00-INDEX-for-agents.md` | How each part of the config works now |
| Lessons | When looked up | `wiki/agent-lessons-learned.md` and one article per lesson | Past mistakes, one line each, grouped by the moment they apply |
| Open threads | When looked up | GitHub issues in this repo | Bugs, undecided design questions, todos |
| Loose ends | When the action they wait on comes up | `_loose-ends/` | Filings, extraction candidates, shelved modules, reports, hand-offs |
| History | When looked up | `git log`, `wiki/meta/history.md` | What changed and why; skill `git-archaeology` finds a commit after a rename |

Hooks do more than deliver reminders. The guard hooks in `.agents/hooks/`
turn some rules in `AGENTS.md` into asks and denies, and the reason they print
names the rule. See the
[checks, guards and hooks](../../book/src/agent-checks-and-guards.md) chapter
for each one.

## Reading it

1. **Match the task against the skill listing before improvising.** Each
   skill's trigger is in the listing. Load a skill by name with the `Skill`
   tool; it reports a base directory that the skill's relative links resolve
   against ([skill locations](../llm-aided-dev/skill-locations.md)).
2. **Find the page.** `wiki/00-INDEX-for-agents.md` routes by task. A page with
   a `-for-agents.md` sibling is read through the sibling; a page without one
   opens with `## Quick facts`.
3. **Ask what the lessons say about the area.** `just agent lessons <path>`
   prints the reminder topics and lesson lines that match a file. With no
   argument it uses the branch's changed files.
4. **Ask whether it is already a thread.** `just threads "<keywords>"` searches
   the issues, fenced as third-party text.
5. **Do not look for live state.** Whether a host runs a given commit is not
   written down, because it goes stale. `AGENTS.md` ("State") says how to ask
   the host.

## Writing it

Put new knowledge in the tier that matches how it will be needed:

| What you learned | Where it goes | How |
|---|---|---|
| How a part of the config works | The wiki page for that part | skill `docs-sync`, or `new-wiki-page` for a new page |
| A repeatable procedure, or a trap with a mechanism | A skill | skill `new-skill` |
| A mistake that cost something | A lesson: its home page and the index line | `wiki/agent-lessons-learned.md`; § numbers are never renumbered |
| A fact that must hold for every task | `AGENTS.md`, only if it applies to every session | `AGENTS.md` stays short because it loads every time |
| A term this repo made up | `wiki/concepts/recent.md` | skill `wiki-concepts` |
| A command pattern you keep retyping | A `just agent` script | skill `agent-scripts` |
| Work waiting on a later action | `_loose-ends/` | its `README.md` says which folder fits |
| A defect you will not fix now | A GitHub issue in this repo | skill `propose-issue` |

Chat is not memory: the next session does not see it. Per-user notes outside
the repo are not memory for the repo either.

## What keeps it accurate

- `just wiki-lint` checks dates, links, anchors, pair rules and generated
  tables in the wiki, skills and `AGENTS.md`. `just agent stale-cites` ranks
  pages older than the files they cite.
- The `skill-files` check enforces each skill's frontmatter shape, and the
  skill-lessons and step-refs checks keep skill names, lesson numbers and
  paths pointing at things that exist. `just skill-stamps` fails when a skill
  changed and its version did not.
- `factcheck lessons` validates `.agents/lessons-map.toml` against the repo.
- A change that makes a wiki page stale fixes it in the same change; skill
  `docs-sync` is the procedure.

## What is enforced

A rule reaches an agent in one of three ways, from the strongest to the weakest:

1. **A check or a guard stops the mistake.** Examples are `just preflight`, which
   CI runs, and the guard hooks, which ask or deny before a command runs.
2. **A reminder shows the rule** at the first edit or command in an area. The
   agent can ignore it.
3. **The rule is only written down.** An agent has to load the skill or open the
   page.

Each lesson says which one applies to it, after `Enforced:`. The value `none`
means that nothing stops the mistake, and `none (reminded by ...)` means that a
reminder shows the rule. When the same mistake happens again although its rule is
written down, add a check or a guard instead of more text.

The hooks do not run in a program other than Claude Code, or in a session that
does not load `.agents/settings.json`, such as a cloud session that starts above
the repo. There, run `just agent lessons <path>` for the reminders, and
`just agent guard-check` for the guards (skill `guards-without-hooks`). CI still
runs the checks.

No check can tell whether a contributor turned the built-in memory off.

## Related

- [Traps and skills](traps-and-skills.md): which skill covers which task.
- [Skills index](skills-index.md): every skill, generated from its frontmatter.
- [Style guide](style-guide-wiki.md): how wiki pages are written.
- [History](history.md) and [open threads](open-threads.md).
