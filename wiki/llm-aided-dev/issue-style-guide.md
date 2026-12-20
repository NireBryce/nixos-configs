# Writing issues

_Last modified: 2026-12-20_

Rules for the body of an issue filed in this repo, on top of AGENTS.md
"Write plainly". Linked from skills `propose-issue` and `suggest-features`.

## Contents

- [Quick facts](#quick-facts)
- [Shape](#shape)
- [Words](#words)
- [Before you file](#before-you-file)

## Quick facts

- Open with one to three sentences: what is wrong and where. A reader who
  stops there knows what the issue asks for.
- Show evidence as a command with its output in a fenced block. Do not
  describe it.
- State each fact once. A fact in the opening does not return under
  Problem, Proposal and Risk.
- Keep provenance to one line: the date and the commit, PR or task where it
  came up. Do not narrate the session.
- Aim for a body a reader finishes in a minute. Move a long log or table
  into a `<details>` block.
- Use the headings in "Shape" below and no others. No heading for
  "Background", "Context", "What this tracks" or "Where it came from".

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

## Before you file

Re-read the body once as the person who will act on it, without your
session in mind. Rewrite or cut:

- a sentence that repeats an earlier one
- a sentence that announces the next one or sums up the last
- a sentence that describes what you did and not what is wrong
- a heading outside the ones under "Shape"
- any word on the AGENTS.md "Write plainly" list

Then check each claim against the evidence in the body. A cause you did not
read in the code is "likely", not stated.

Rewritten examples: [claude-language-examples.md](claude-language-examples.md).
