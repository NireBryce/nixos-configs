---
name: boyscouting-skills
description: Sweeps the skill files for conformance problems and procedure-conversion targets, and lands the fixes as one scoped change.
when_to_use: Asked to boyscout, audit or conform the skills, to add Form lines, or to convert skills to procedure form.
---

# Boyscouting the skills

**Form:** procedure

## Applies to

Use this when asked to sweep `.agents/skills/` as a standalone task: bring the
skill files in line with `new-skill`, add the `**Form:**` line, and convert the
skills that can be procedures. Do not use it for:

- a flaw noticed in a skill you are already editing: `boyscouting`, in that
  commit
- writing one new skill, or fixing one skill's frontmatter: `new-skill`
- tightening skill prose: `trim-docs`
- checking skill claims against the code: `wiki-fact-check`
- cleanup outside the skills: `boyscouting-all`

## Why this exists

`new-skill` now asks for a `**Form:**` line under each H1 (`procedure` or
`heuristics`, chosen 2026-12-14). Most skills predate it. The `skill-form`
check reports each missing line as a REVIEW finding and never fails the run,
so the conversion backlog stays visible without blocking anyone. This skill
works through that backlog.

## Before you start

- A worktree (`use-a-worktree`).
- Read `new-skill` ("The `**Form:**` line"): the choice test and the shape of
  a procedure skill are there and not repeated here.

## Steps

### 1. Pin down scope

All skills, or a named subset. A sweep over every skill is large, so pick the
subset when the request does not say. One question to the user is cheaper
than a PR nobody can review.

### 2. Collect the findings

Run `just wiki-lint` and keep the findings whose path is under
`.agents/skills/`. Those are the starting list. Also read each skill in scope
for what the lint cannot see:

- a description that opens with "How to" or "Known traps in", or that reads as
  a scope list (`new-skill`, "The rule");
- `## Applies to` missing, or not right after the H1 (and the `**Needs:**` and
  `**Form:**` lines);
- trigger detail that lives only in `when_to_use`;
- a body that contradicts its own description.

### 3. Classify each skill

Decide for each skill yourself, with the test in `new-skill`: is the order of
steps the same every time?

| What the body is | Form | Action |
|---|---|---|
| Numbered steps, same order every run, branching (if any) once at the start | `procedure` | Convert (step 5) |
| Numbered steps whose order depends on what each one finds | `heuristics` | Add the line only |
| Reference material, a table, or a checklist with no order | `heuristics` | Add the line only |
| Already has a `**Form:**` line | | Check the value against the body |

Write the classification down as a list (skill, form, action) before editing
anything. The PR body reuses it.

### 4. Fix conformance problems first

Mechanical fixes: wrong value, misplaced line, description shape, missing
`## Applies to`. One commit per kind of fix, so a reviewer can revert one
kind. Adding `**Form:** heuristics` to the skills that stay as they are is one
kind, and one commit.

Change no behavior: a conformance pass rewords and moves text, and does not
add or drop a rule.

### 5. Convert the procedure targets

One commit per skill, because each is a rewrite a reviewer has to read.
Follow the shape in `new-skill`. Keep every fact and every section reference
(§ numbers, dates, file names); a conversion that drops a fact is a
regression, not a cleanup.

Count words before and after (`wc -w` on the file) and put both numbers in the
PR body. A conversion that grows the skill by much more than the additions
the shape calls for (a "Why this exists" block, "Before you start", "If
something fails") is restating itself; cut it.

Convert a handful per PR. List the rest as unconverted in the PR body, or
file one issue for them (`propose-issue`).

### 6. Regenerate and lint

```sh
just wiki-gen
just wiki-lint
```

`just wiki-gen` rewrites the skills index. Expect `just wiki-lint` to show no
hard finding under `.agents/skills/`. The `FORM MISSING` REVIEW findings left
over are the skills you did not convert.

### 7. Run the preflight

`just agent preflight-brief` (skill `ship`, step 0). Skills mentioned by name
in other files are checked, so a rename shows up here.

### 8. Ship

Run `ship`: one branch, one PR. In the body, give the classification list from
step 3, the before and after word counts from step 5, and the skills left
unconverted.

## If something fails

- A hard `FORM` finding: step 4, the value or placement is wrong.
- `STALE GENERATED` on the skills index: step 6, run `just wiki-gen`.
- A conversion changed what a skill tells an agent to do: revert that commit
  and redo it as a move, not a rewrite (step 5).
- Unsure whether a skill is `procedure` or `heuristics`: choose `heuristics`.
  An unconverted skill loses nothing; a wrong procedure misleads someone
  following it by hand.

## See also

`new-skill`, `boyscouting`, `boyscouting-all`, `trim-docs`, `use-a-worktree`,
`ship`, `propose-issue`.
