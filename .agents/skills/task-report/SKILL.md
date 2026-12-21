---
name: task-report
description: Writes a working report for evidence that must outlive one chat turn, and deletes it once the task it belongs to is done.
when_to_use: A task produced results too long for the PR body, such as an experiment table or an audit, or a finished task left a report behind.
---

# Keeping a task's evidence in a report

**Form:** procedure

## Applies to

- Results that a PR body would only summarize and that would be lost when the session compacts or ends: an experiment's scoring table, an audit's findings, a long comparison.
- A long document the user is asked to review.
- Other material goes elsewhere:
  - a rule or fact the task produced belongs in the skill, rule or wiki page that owns it;
  - a defect is an issue (`propose-issue`);
  - a handoff to a fresh session is `handoff`;
  - a follow-up that waits on an action goes in the other `_loose-ends/` folders.

## Why this exists

Chat is re-read on every call and dropped at compaction, and a PR body carries conclusions without the evidence behind them. The 2026-12-15 A/B test of converted skills left its scoring table only in the conversation. A report keeps the evidence while the task is open. It is deleted when the task is done, so the repo does not collect old evidence, and git history keeps it.

## Before you start

- Do all work in a worktree (`use-a-worktree`).
- Read the `reports/` row of `_loose-ends/README.md`; it owns the name, the required lines and the end condition.

## Steps

### 1. Decide that it needs a report

- Write a report when the evidence is more than a short table or a paragraph, or when it has to survive compaction.
- Put anything shorter in the PR body.

### 2. Write the file

- Path: `_loose-ends/reports/YYYY-MM-DD-<topic>.md`.
- Title, then `_Last modified: YYYY-MM-DD_`, then a `_Status:_` line with the date written, who wrote it, what is left and when to delete it.
- Sections: Question, Method, Results, Conclusions, Caveats. Put the criteria or rubric before the results, so a reader can see they were not fitted to them.
- Date every state claim absolutely, refer to the person as "the user", and point at the file or command that holds a fact instead of copying its value.
- Write plainly (`AGENTS.md`, "Write plainly"): results first, no emphasis or filler words, metaphors or narration of your own process ("I found", "we discovered"). A report is read after the session, without its chat.
- Leave out security or threat analysis: this folder is public (`elly/infra-notes` is private).

### 3. Ship it with the work

- Commit the report on the task's branch, with the work it supports.
- Link it from the PR body: "Evidence: `<path>`, deleted when the task is done."
- If the task spans several PRs, say in `_Status:_` that the report stays until the last one merges.

### 4. Delete it when the task is done

- When the task's last PR has merged, delete the report in your next change to the repo, or in a small PR of its own. Git history keeps it.
- Move any conclusion worth keeping into the skill, rule or wiki page that owns it first. A report is never the only place a rule lives.

### 5. Sweep for leftovers

- During a `boyscouting-skills` or `boyscouting-all` sweep, or when asked, list `_loose-ends/reports/`.
- For each file, read its `_Status:_` line and check the PR (`gh pr view <n> --json state`). Delete the reports whose task is done.

## If something fails

- A report names no PR: find it with `git log` on the file, then fix the `_Status:_` line (step 2).
- You cannot tell whether the task is done: keep the report and ask the user.
- A conclusion exists only in a report about to be deleted: move it first (step 4).

## See also

`handoff`, `propose-issue`, `use-a-worktree`, `ship`, and the `reports/` row of `_loose-ends/README.md`.

_Last modified: 2026-12-15_
