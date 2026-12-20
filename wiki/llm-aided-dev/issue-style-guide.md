# Writing issues

_Last modified: 2026-12-20_

An issue body is read by a person deciding whether to do the work, and
later by an agent with none of the filing session's context. Both need the
defect, the evidence and the fix, and nothing else. These rules add to
AGENTS.md "Write plainly". Skills `propose-issue` and `suggest-features` link
here.

## Contents

- [Quick facts](#quick-facts)
- [Shape](#shape)
- [Words](#words)
- [Before and after](#before-and-after)

## Quick facts

- Open with one to three sentences saying what is wrong and where. A reader
  who stops there knows what the issue asks for.
- Show evidence as a command and its output in a fenced block, not as a
  description.
- State each fact once. Do not repeat the opening under Problem, Proposal or
  Risk.
- Give provenance in one line: the date, and the commit, PR or task where it
  came up. Do not narrate the session.
- Keep the body short enough to read in a minute. Put a long log or table in
  a `<details>` block.
- Use only the headings under "Shape". Do not add "Background", "Context",
  "What this tracks" or "Where it came from".

## Shape

````
Title: the defect or the change, plain, under about 70 characters.

<One to three sentences: what is wrong, where (file:line), what it costs.>

## Problem

<Evidence: the command, its output, the line that is wrong. Add the
cause only if you read it (skill propose-issue, "State the cause only if
you read it").>

## Proposal

<The change, as a list of edits by file when there are several. One
line each. Name an alternative only when choosing between them is the
user's decision.>

## Risk and impact

<Ratings from risk-and-impact.md. Skip them on a bug report.>
````

Drop `## Problem` when the opening already says everything and there is no
evidence to show. Drop `## Proposal` when the issue is a bug report and no
fix is obvious. A tracking issue for a workaround adds one line saying what
closes it (for example "close when upstream issue N ships; close as
won't-fix if upstream declines").

## Words

- Use short sentences with one claim each. Split a sentence that carries
  two reasons.
- Name the thing: `golink.nix`, `just switch`, "the guard", not "the
  mechanism" or "this behavior".
- Say what happened, with the date: "failed on 2026-12-16", not "recently
  failed".
- Do not explain why a problem matters when the evidence already shows it.
  If an impact needs a sentence, give the concrete consequence ("a session
  reads an agent's guess as the user's decision"), not a general one.
- Skip the words listed in AGENTS.md "Write plainly", and these issue-body
  habits: a closing summary that repeats the opening, "This matters
  because", "Note that", "In other words", and a sentence that only
  announces the next section.
- Bold is for nothing in a body, except the two lines of the ratings block.
- Use a numbered list for steps that happen in order and a bullet list for
  separate items. Use prose for a reason.
- Write "the user", not a name. Backtick `@name` and `owner/repo#123` so
  GitHub does not link or notify (skill `suggest-features` step 5).

## Before and after

Before (from the wording this page is meant to prevent):

```
## Where it came from

The skills work on 2026-12-15, where the command was moved to pass
`skill-files`.
```

After, as one line in the opening or under Problem:

```
Moved out of the fence on 2026-12-15 to pass `skill-files`.
```

Before:

```
To clear it, the agent had to check by hand that no git process was
running, read the lock's mtime, delete it, run the export again (it
committed but the push was rejected because the remote had moved), and
run it a third time to pull, rebase and push.
```

After:

```
Clearing it took three steps: confirm no git process is running
(`pgrep -a git`), delete the lock, run the export twice (the first push
was rejected because the remote had moved).
```
