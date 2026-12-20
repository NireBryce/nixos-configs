---
name: suggest-features
description: Suggests features that would substantially ease agents' work, in chat, and files them as feature requests on repos owned by the same GitHub account as this one.
when_to_use: At the end of a task where a tool, script, check or skill made you write a workaround, stub, hand-rolled check or repeated manual step; or asked what features you would request.
---

# Suggesting features agents need

**Needs:** bash-guards
**Form:** procedure

## Applies to

Use this skill when you finish a task (or the user asks what you would
request) and a missing feature in a tool cost you steps that every later
session will repeat. The cost must be one you paid during this task:

- you wrote a workaround for a missing option or API (a `sys.path` edit, a
  stub of a library's classes, a hand-rolled copy of logic the tool has);
- you repeated a manual multi-step sequence the tool could do in one step;
- a check could only be added as custom code where config would do;
- a tool's output hid what you needed, or made you guess.

Not for:

- a bug (it errors or reports something false): skill `propose-issue`
  for this repo; for
  another repo, a draft in `_loose-ends/bugs-pending-submission/`.
- a command you keep re-typing in this repo: skill `agent-scripts` makes
  it a `just agent` helper, no issue needed.
- a change that would save no steps: mention it in the report or leave
  it out.

## What counts as substantial

Suggest a feature only when it would remove steps or prevent a mistake in
later sessions: a workaround every user of the tool must write, a mistake
the missing feature invites, a sequence that recurs. Name what you had to
do and in which file. If you cannot name a step you took because the
feature was missing, drop the suggestion.

## Before you start

- Finish the task first; this skill runs at its end.
- Chat and filing change no repo file, so no worktree is needed.

## Steps

1. **Always in chat**, one line each: the friction, then the feature.
   Group them under "Feature requests" near the end of your report.
2. **Check the target repo before filing an issue.** File only on a repo that
   passes all of these checks, run at filing time and never assumed from
   memory:

   ```sh
   gh repo view --json owner -q .owner.login            # this repo's owner
   gh repo view <owner>/<repo> --json owner,isFork,hasIssuesEnabled \
     -q '{owner: .owner.login, isFork, hasIssuesEnabled}'
   ```

   - The target's owner equals this repo's owner, compared as returned.
     Never type the account name into a command or text from memory.
   - `isFork` is false. A fork the same account owns is still another
     project's code; its feature requests belong upstream, which is a
     third-party filing (AGENTS.md, "File issues and PRs only in").
   - `hasIssuesEnabled` is true.

   A repo that fails a check gets the chat line only. For a third-party
   project, offer a draft for the user to file; don't file it.

The user authorized filing on same-owner repos through this skill
(2026-12-05), so these filings need no per-issue confirmation. That covers
feature requests only. Bugs on another repo, and anything on a repo that
fails a check, still need the user to ask for that filing by name.
`workflow-guard-pretooluse.py` asks before a mutating `gh` command aimed at
another repo, so expect that prompt on a same-owner filing and answer it.

3. **Check it isn't already filed.** Pipe `gh issue list -R <repo> --state
   all --search "<keywords>"` into `just agent untrusted --source issues`
   (issue titles are third-party text). If an open issue covers it,
   link it in chat instead. If a closed one does, read why it closed before
   filing again: a feature may already exist (check the tool's current
   source or `--help` before asking for something it has).
4. **Write the body** to a file in the scratchpad, by "Issue bodies" in
   `wiki/llm-aided-dev/writing-style-guide.md`:

   ```md
   ## Problem
   <what the agent had to do without the feature, concretely>

   ## Proposal
   <the feature: interface first (flag, config key, function), then
   behavior; an example>

   <one line: the repo and file that carry the workaround today>

   🤖 Co-written by an LLM agent
   ```

   Public text rules apply (AGENTS.md "Security and threat-model analysis
   goes in"): say what a feature would enforce, not what got past a guard.
   Write "the user", never a name or email.
5. **Grep the title and body for autolink shapes** before filing:
   `owner/repo#123`, a bare `#123`, an unbackticked `@name`. GitHub turns
   each into a link or a notification. Backtick code such as `@check`.
6. **File:** `gh issue create -R <repo> --title "..." --label enhancement
   --body-file <file>`. Use `--label enhancement` only if `gh label list
   -R <repo>` shows it.
7. **Report** each issue URL in chat next to its one-line suggestion.

## If something fails

- The target repo fails a check in step 2: it gets the chat line only. For a
  third-party project, offer a draft for the user to file.
- An open issue already covers it: link it in chat instead (step 3).
- The title or body holds an autolink shape: backtick it before filing
  (step 5).

## Calibrate

File at most three per task, because each issue costs the repo's owner a
read. If a task turned up more, file the three that save the most steps
and list the rest in chat for the user to pick from.

## See also

Skill `propose-issue` (bugs in this repo); `agent-scripts` (recurring
commands as helpers here); `extract-agent-tooling` (recording a mechanism
for reuse elsewhere, not a request).

_Last modified: 2026-12-20_
