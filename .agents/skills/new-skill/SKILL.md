---
name: new-skill
description: Writes a new SKILL.md, or fixes the frontmatter of an existing skill.
when_to_use: Creating a SKILL.md, or editing any skill's description or when_to_use.
---

# Writing a new skill

**Form:** procedure

## Applies to

Use this skill when creating a new `.agents/skills/<name>/SKILL.md`, when
editing an existing skill's frontmatter `description` or `when_to_use`, or when
choosing or changing a skill's `**Form:**` line. Do not use it for other
body-only edits.

## The rule

Each of three places has one job:

| Where | Holds | Who sees it |
|---|---|---|
| `description` | **One sentence: what the skill does or is for.** No file paths, no parenthetical scope lists, no trigger conditions. | Every harness's skill listing |
| `when_to_use` (optional) | Short trigger phrases a user or task would say, on one line, comma-separated or as a short sentence. | Claude Code only: appended to `description` in its listing |
| `## Applies to` (right after the H1) | The full trigger detail: triggers, non-triggers, exceptions, examples. | Anyone who loaded the skill |

A session deciding whether to load a skill sees only the frontmatter in the
live skill listing. A description full of scope caveats is hard to scan
there, so the trigger phrases go in `when_to_use` and the description stays a
statement of purpose. Other harnesses ignore `when_to_use`, so nothing may
live only there; `## Applies to` is the complete trigger list. The body loads
in full once the skill fires, so detail there costs nothing.

Add `when_to_use` where a missed trigger has cost something (`ship`'s bare
"push", `secrets-hygiene`'s `sops` commands) or where `## Applies to` names
concrete phrases the description lacks. Skip it when the description already
says everything. Derive the phrases from `## Applies to` and AGENTS.md; do not
widen scope. Claude Code truncates description plus `when_to_use` at 1,536
characters combined (code.claude.com/docs/en/skills, checked 2026-10-01).

Both values must be plain YAML scalars. Never open with a quote:
`"push", "ship it"` parses as a quoted string plus junk, so lead with a word,
for example `A bare "push", ...`. Do not use `: ` or ` #` inside.

`just wiki-lint`'s `skill-files` check enforces the mechanical half of this
rule, so frontmatter that drifts fails the run:

- `description`: one sentence, no repo paths, no parentheticals (wordiness is
  a REVIEW finding only).
- `when_to_use`: one line, no repo paths, under the combined cap (over 40
  words is REVIEW).
- Both are plain YAML scalars.
- No frontmatter keys beyond `name`, `description` and `when_to_use` (every
  harness silently ignores a misspelt `when-to-use`).

Write the description as a plain statement of what the skill does, starting
with a verb ("Adds a package to...", "Checks whether..."). Do not open with
"How to..." (filler) or "Known traps in..." (reads as scope, not purpose).
Put when the skill fires in `when_to_use`, in direct words. The user asked for
this on 2026-10-27, replacing the earlier "How to" preference; "Known traps
in..." was rejected on 2026-08-22.

## The `**Needs:**` tag

A skill whose commands are covered by guard hooks says so with one line
between the H1 and `## Applies to`, instead of a sentence of its own:

```md
# Landing work on experimental in nixos-configs

**Needs:** bash-guards
```

`bash-guards` means the commands in the skill (git, `just`, nix, sops) are
checked by hooks that match only the harness's `Bash` tool in Claude Code and
ZCode. Another harness, shell or tool runs them unchecked. An agent in that
position warns the user before starting and checks commands by hand (skill
`guards-without-hooks`).

The tag goes in the body, not the frontmatter: the skill-files check rejects
unknown frontmatter keys, and the body is what loads with the skill. The check
also fails a skill that mentions one of the guarded commands without the tag
(the guard-command cue in factcheck.toml's `[skill-files]` lists them; this
paragraph avoids naming them so it does not trip the cue). To add a new tag,
edit `needs-tags` in factcheck.toml and add a line here.

## The `**Form:**` line

Every skill carries one line under the H1 (beside `**Needs:**`) that says how
to read it:

```md
# Landing work on experimental in nixos-configs

**Needs:** bash-guards
**Form:** procedure
```

- `procedure`: follow it top to bottom. The steps come in the same order every
  time. A step may be fuzzy ("read the diff and decide whether the description
  still matches"); what is fixed is which step comes next. A person doing the
  skill by hand, because the agent broke, can follow it without deciding
  anything about the order.
- `heuristics`: the next step depends on what the previous one found, all the
  way through (`investigate-bug`, `review`). The reader decides what to do
  next. Write the reasons, not a sequence.

Choose per skill, not per step: if the whole skill can be written as a
procedure, write it as one. The agent writing the skill makes the choice. The
user decided this on 2026-12-14.

**Branches.** A skill that branches once, at the start, is still a procedure.
Keep it in one file:

1. A router table first. Each row tests something observable (a command's
   output, whether a file exists, what `hostname` prints) and names the branch.
   The agent picks the row itself; do not hand classification to a subagent,
   since the lookup costs less than the handoff.
2. Each branch is its own numbered runbook under its own heading.
3. Preconditions and the final checks that every branch shares go in one place
   outside the branches.

If branches have different triggers, they are different skills. Do not add
sidecar files next to `SKILL.md`. A skill that branches throughout the work,
not once at the start, is `heuristics`.

**Shape of a procedure skill**, after `## Applies to`:

- a short "Why this exists" block (dated where there is a date): what broke and
  what skipping each step costs;
- "Before you start": do the work in a worktree, and name anything else the
  steps assume;
- numbered steps. Give the command where there is one and plain words where
  there is not. Add "expect ..." or "if it differs ..." where a step is likely
  to go wrong; it is not required on every step. When a step is a fixed
  command sequence that recurs, make it a script behind `just agent` (skill
  `agent-scripts`) and have the step run it, with one line saying what it
  does. The skill keeps the reason and the checks; the script keeps the
  commands, so they have one place to change;
- a verification step that says which rung you reached (see AGENTS.md);
- "If something fails": each item gives the symptom and the step to go back
  to. Take the symptoms from real incidents where there are any: `just agent
  lessons` lists the lessons for an area, and a lesson whose `Home:` names the
  skill must be cited in it as `§N` (the `skill-lessons` check fails
  otherwise; `just skill-lessons-test` runs its tests).

A heading is for navigation and the text under it is for clarity
(`AGENTS.md`, "Write plainly"). Readers skim without re-reading the heading, so
the text has to make sense without its words. A bullet is fine. "Before you
start" over "do all work in a worktree" reads on its own; "Before you start"
over "a worktree" does not.

Convert an existing skill only when it is touched anyway, or through
`boyscouting-skills`. A skill without the line still works.

The `skill-form` check (`just wiki-lint`; `just skill-form-test` runs its
tests) fails a value other than `procedure` or `heuristics`, a line after the
first `## `, and a second line. A missing line is a REVIEW finding only, so
skills not yet converted do not fail the run.

## Citing another skill's step

Cite a step as `` `skill` step N `` or `step N of `skill``. The `skill-refs`
check (`just wiki-lint`; `just skill-refs-test` runs its tests) resolves the
number against that skill's numbered headings (its numbered list when it has
none) and fails when the step does not exist. To also catch a renumbering that
left a different step at the same number, name the step in double quotes:
`` `new-homelab-service` step 5 "prefix question" ``. Every quoted word has to
appear in that step's heading. Parentheses are not read, so they stay free for
commentary. Renumbering a skill's steps means updating the citations to it
(`just agent move-refs` rewrites moved paths, not step numbers; the check lists any citation left behind).

## Frontmatter this repo doesn't use

Only `name`, `description`, and `when_to_use` are allowed (the skill-files
check rejects any other key). In particular, do not use `allowed-tools` or
dynamic context injection (an exclamation mark followed by a backticked
command, or a fence opened with three backticks and an exclamation mark). Both
let a skill run commands without a prompt, and the hooks cannot see an
injected command. The skill-files check flags injection syntax anywhere in a
SKILL.md, so in prose never put an exclamation mark directly before a
backtick.

## Steps

1. **Pick a name**: kebab-case, matching the directory exactly
   (`.agents/skills/<name>/SKILL.md`). Use one `SKILL.md` per directory.
   Discovery is automatic (`wiki-sync` appeared in the live listing the turn
   after its directory was created). The one table that follows the skills is
   generated: step 7 regenerates it.
2. **Draft the description first, alone.** Write one sentence. Test it:
   cover the body and ask whether a session deciding to load this skill would
   understand what it is for. A second clause belongs in `## Applies to`.
3. **Write `## Applies to` right after the title** (and the `**Needs:**` line
   above it, when the skill needs one): triggers, explicit non-triggers
   (`ship`'s table is the pattern), example files, exceptions. Then decide on
   `when_to_use` (above): if the triggers include phrases the description does
   not carry, lift the short ones into it. Choose the `**Form:**` (above) and
   put its line under the H1.
4. **Write the rest of the body** in the shape the `**Form:**` calls for: for
   `procedure`, the shape listed above; for `heuristics`, whatever the task
   needs (`Why this exists`, the reasons for each judgment, task-specific
   gotchas, `See also`). Cite real files and commands.
5. **Re-read the description against the finished body.** Bodies grow while
   you write; correct the description so it neither undersells nor overclaims.
6. **Compare it with sibling skills.** If it is noticeably longer or more
   parenthetical than its neighbors, it needs the same trimming.
7. **Regenerate the skills index** with `just wiki-gen` (the table in
   `wiki/meta/skills-index.md`). `just wiki-lint` reports `STALE GENERATED`
   until you do, after adding a skill or after editing any `description` or
   `when_to_use`.

## A quick before/after

Bad (scope and triggers crammed into the sentence):

> Known traps in creating, renaming, or wiring a flake-parts module in this
> repo, including dirsAsCategory pitfalls, class validation gaps, and
> config shadowing (see below).

Good:

> Creates, renames and wires a module in the flake modules tree.

## See also

- Any existing `.agents/skills/*/SKILL.md`: read a couple before writing a
  new one. They are the worked examples.
- `wiki-sync` skill: if the new skill's task touches something `wiki/`
  documents, that skill covers keeping the docs in sync as a separate step.
