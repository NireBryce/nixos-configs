---
name: boyscouting-skills
description: Sweeps the skill files for conformance problems and procedure-conversion targets, and lands the fixes as one scoped change.
when_to_use: Asked to boyscout, audit or conform the skills, to add Form lines, or to convert skills to procedure form.
---

# Boyscouting the skills

**Form:** procedure

## Applies to

- A sweep of `.agents/skills/` that is the whole task: bring the skill files in
  line with `new-skill`, add the `**Form:**` line, convert the skills that can
  be procedures.
- Other skill work goes elsewhere:
  - a flaw noticed in a skill you are already editing is fixed in that commit
    (`boyscouting`);
  - one new skill, or one skill's frontmatter, is `new-skill`;
  - tighter skill prose is `trim-docs`;
  - checking skill claims against the code is `wiki-fact-check`;
  - cleanup outside the skills is `boyscouting-all`.

## Why this exists

`new-skill` asks for a `**Form:**` line under each H1 (`procedure`,
`heuristics` or `reference`; the first two chosen 2026-12-14, the third
2026-12-15), and most skills predate it. The `skill-form`
check lists each missing line as a REVIEW finding and never fails the run, so
the conversion backlog stays visible without blocking anyone. This skill works
through that backlog.

## Before you start

- Do all the work in a worktree (`use-a-worktree`).
- Read the "`**Form:**` line" section of `new-skill`. The choice test and the
  shape of a procedure skill live there and are not repeated here.

## Steps

### 1. Scope

- Sweep all skills or a named subset. When the request does not say, pick a
  subset: a sweep over every skill is too large to review.
- Ask the user one question if the subset is unclear. That is cheaper than a PR
  nobody can review.

### 2. Collect findings

- Run `just wiki-lint` and keep the findings whose path is under
  `.agents/skills/`. They are the starting list.
- Run `just agent stale-cites --top 40`, and take the skills from the list. The
  ones at the top cite files that changed after their last-modified date. Re-check each
  against the repo, fix what moved, then bump its date.
- Read each skill in scope for what the lint cannot see:
  - a description that opens with "How to" or "Known traps in", or reads as a
    scope list (`new-skill`, "The rule");
  - `## Applies to` missing, or not right after the H1 and its `**Needs:**` and
    `**Form:**` lines;
  - trigger detail that lives only in `when_to_use`;
  - a body that contradicts its own description;
  - a heading whose text under it only completes the heading's sentence
    (`AGENTS.md`, "Write plainly").

### 3. Classify

Decide each skill yourself with the test in `new-skill`: is the order of steps
the same every time?

| What the body is | Form | Action |
|---|---|---|
| Numbered steps, same order every run, branching (if any) once at the start | `procedure` | Convert (step 5) |
| Numbered steps whose order depends on what each one finds | `heuristics` | Add the line only |
| Rules, a table, traps or commands, looked up by trigger, with no order | `reference` | Add the line only |
| Already has a `**Form:**` line | | Check the value against the body |

Write the classification down as a list (skill, form, action) before editing
anything. The PR body reuses it.

### 4. Fix conformance problems

- Mechanical fixes: wrong value, misplaced line, description shape, missing
  `## Applies to`.
- One commit per kind of fix, so a reviewer can revert one kind. Adding
  the same `**Form:**` value (`heuristics` or `reference`) to every skill that
  stays as it is counts as one kind per value.
- Change no behavior. A conformance pass rewords and moves text; it adds or
  drops no rule.

### 5. Convert the procedure targets

- Make one commit per skill, because each is a rewrite a reviewer has to read.
- Follow the shape in `new-skill`.
- Keep every fact and every reference (§ numbers, dates, file names). A
  conversion that drops a fact is a regression.
- Keep the step numbers. Other skills cite them (`new-wiki-page`'s extension cites
  `new-homelab-service` step 9), so renumber nothing; add a step at the end or
  fold it into an existing one. `just step-refs` fails a citation of a step that no
  longer exists, and `skill-lessons` fails a skill that is a lesson's Home and
  has dropped that lesson's `§N`.
- Count words before and after (`wc -w` on the file) and put both numbers in the
  PR body. If the skill grew by much more than the shape's additions (a "Why
  this exists" block, "Before you start", "If something fails"), the rewrite
  is restating itself; cut it. The first batch (2026-12-14) grew `new-package`
  from 725 to 865 words (+19%) and `new-homelab-service` from 1474 to 1635
  (+11%); expect about that.
- Convert a handful per PR. List the rest as unconverted in the PR body, or file
  one issue for them (`propose-issue`).

### 6. Regenerate and lint

```sh
just wiki-gen
just wiki-lint
```

`just wiki-gen` rewrites the skills index. After it, `just wiki-lint` should show
no hard finding under `.agents/skills/`; the `FORM MISSING` REVIEW findings
that remain are the skills you did not convert.

### 7. Run the preflight

- Run `just agent preflight-brief` (skill `ship`, step 1).
- Skills named in other files are checked, so a rename shows up here.

### 8. Ship

- Run `ship`: one branch, one PR.
- Put in the PR body the classification list from step 3, the word counts from
  step 5, and the skills left unconverted.

## If something fails

- A hard `FORM` finding means the value or placement is wrong. Go back to step 4.
- `STALE GENERATED` on the skills index means `just wiki-gen` was not run. Run
  it (step 6).
- A conversion that changed what a skill tells an agent to do should be
  reverted and redone as a move, not a rewrite (step 5).
- When you cannot tell whether a skill is `procedure` or `heuristics`, choose
  `heuristics`. An unconverted skill loses nothing; a wrong procedure misleads
  someone following it by hand.

## Optional: check a conversion against the original

Run this only when the user asks for it, for a skill whose conversion changed
the order of steps or that other work depends on. It spends agent sessions, so
it is not one of the steps.

- Write the rubric first: the end-state checks and how each is scored. If you
  write it after the results, it tends to fit them.
- Pick a fixture task that does not exist in the repo yet and can be judged
  with `just modules` and `just check`. The first batch used adding `hyperfine`
  for `new-package` and adding `radicale` for `new-homelab-service`.
- Save the original text (`git show <commit before the conversion>:<path>`) and
  the converted text to the scratchpad under neutral names. Keep the mapping
  from name to version in a file the agents never see.
- Start one subagent per version with `isolation: "worktree"`. Each follows only
  its own file, and does not commit, push, run `sudo`, switch, or ssh.
- Judge the files in each worktree against the rubric, not the agent's report,
  and list the steps each agent skipped or reordered.
- Remove the worktrees and their `worktree-agent-*` branches afterwards.
- One run per version can show a regression but not an improvement. Fix text
  defects that both versions share in a separate PR. The first batch found a
  stale routing step and an `add-module` example without `.nix` this way.

## See also

`new-skill`, `boyscouting`, `boyscouting-all`, `trim-docs`, `use-a-worktree`,
`ship`, `propose-issue`.

_Version: 1_
_Last modified: 2026-12-27_
