# Writing style guide

_Last modified: 2026-12-29_

Rules for text written in this repo: docs, skills, code comments, commit
messages, PR bodies and issues. The general rules come first. Issue bodies,
PR bodies and commit messages have their own sections after them.

## Contents

- [Quick facts](#quick-facts)
- [Plain writing](#plain-writing)
- [Read-through](#read-through)
- [Issue bodies](#issue-bodies)
- [PR bodies](#pr-bodies)
- [Commit messages](#commit-messages)

## Quick facts

- The general rules are AGENTS.md "Write plainly", copied under "Plain
  writing". helen shares most of them. To change one here, write the file
  `.helen/portals/local/write-plainly.<rule>.md`, run `just helen portals
  sync`, then `factcheck fix-mirrors write-plainly` to update the copy.
  `just wiki-lint` fails while the two differ.
- Re-read anything you write before sending it ("Read-through").
- Issue bodies have a fixed shape and extra word rules ("Issue bodies").
- PR bodies: re-read against the final diff before merging ("PR bodies").
- Commit messages: a subject under 72 characters, a body that says why and
  how it was verified, nothing the commit does not contain ("Commit
  messages").
- Rewritten examples: [claude-language-examples.md](claude-language-examples.md).

## Plain writing

The rules below are the "Write plainly" section of AGENTS.md as written
there; "this file" in it means AGENTS.md.

<!-- block:write-plainly -- copy of the block in AGENTS.md -->

<!-- block:write-plainly.intro source=".helen/portals/local/write-plainly.intro.md" -->
**Write plainly.** This applies to everything you write here: this file, rule
files, skills, the wiki, code comments, commit messages, PR bodies, and every
file under `_loose-ends/`, whatever its subfolder. It
also applies to a README or any other doc you write in another repo, which has
no copy of this file (2026-12-14: a `helen` README written without the
heading rule below was rewritten after the user called it yucky). The readers
are agents and contributors who haven't seen the history, and they need to act
on the text.
<!-- /block:write-plainly.intro -->

- Lead with the instruction or fact, then give the reason in one sentence. A reader who
  knows the reason can handle a case that the rule does not mention.
- A heading is for navigation and the text under it is for clarity. Readers
  skim without re-reading the heading, so the text has to make sense without
  its words: the heading is not the first half of a sentence. A bullet is fine.
  Under "Before you start", write "do all work in a worktree", not "a
  worktree". Under "Applies to", state the case itself ("a sweep of the docs that is
  the whole task"), not "use this when asked to sweep". Begin a section with a
  sentence that names its subject, also when a table, a block of code or a
  numbered list follows.
- Write complete sentences. Do not leave out the subject or the verb because a
  heading, a bold label, the header of a column, the line before a list or the
  previous sentence implies it. Repeating words from the heading is fine. Table
  cells, lists of commands or paths, and the `description` of a skill can be
  shorter.
- Use imperatives for instructions and plain declaratives for facts. Define a
  term at first use and call the same thing by the same name throughout.
- Show a command with its expected output instead of describing it with
  adjectives.
- Cut emphasis and filler (*deliberately, critically, importantly, notably,
  actually, genuinely, simply*, "it's worth noting", "the key insight", "turns
  out"). If a point matters, say what breaks when it is ignored.
- Say literally what you mean: no metaphors ("bitten", "footgun", "paper
  over"), no rhetorical questions, no "not X, but Y" framing where a direct
  statement works, and no triplets chosen for rhythm.
- Write the instruction itself, not a saying or a description of the mistake that it
  prevents.
- Name who acts: "`check` reads the lock file", not "the lock file is read". Do not give a
  file or a script wishes or knowledge. Repeat the noun when "it" would refer to something
  more than a clause back.
- Do not narrate your own process ("I found", "we discovered"). State the
  result. For an incident, write one dated line of facts.
- Write absolute dates ("as of 2026-12-14"), never "now" or "recently". Do not
  copy a count, a version or a value from another file: point at the file.
- Write "likely" for a cause until you have read it in the code or reproduced it, and say
  what would confirm it.
<!-- block:writing-here source=".helen/portals/local/writing-here.md" -->
- An issue body follows "Issue bodies" in
  `wiki/llm-aided-dev/writing-style-guide.md`: the defect in the first
  sentences, evidence as a command with its output, no section that restates
  another, no narration of the session. A PR body follows "PR bodies" there:
  a "Why" that states the problem, and every count and claim checked against
  the final diff.
- Follow skill `plain-prose` before you commit or send text that you wrote. It
  has the steps for a read-through, which no check does for you.
- Rewrites of agent text that broke these rules, with the fixed version, are
  in `wiki/llm-aided-dev/claude-language-examples.md`.
- Keep chat replies short and put long detail where it isn't re-read: the PR
  body, a wiki page or a scratchpad file. Everything in chat is re-read on
  every later call. After a very large turn (a long audit, a big diff or a
  long command log), have a subagent with `model: "haiku"` read the file or
  output and return the summary, and check any claim you act on against the
  source. Don't delegate the choices list; it needs your own judgment.
- Existing text is fixed when you edit that passage (skill `boyscouting`),
  not in a sweep that buries the real change.
<!-- /block:writing-here -->

<!-- /block:write-plainly -->

## Read-through

Skill `plain-prose` has the steps. It also lists the problems that a search for
words does not find, with an example of each.

Re-read the text once as the person who will act on it, without your
session in mind. Rewrite or cut:

- a sentence that repeats an earlier one
- a sentence that announces the next one or sums up the last
- a sentence that describes what you did and not what is true
- any word on the "Plain writing" list

Then check each claim against the evidence. A cause you did not read in the
code is "likely", not stated.

## Issue bodies

Skills `propose-issue` and `suggest-features` file issues by these rules.
Before filing, also cut any heading outside the ones under "Shape".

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

### Shape

````
Title: the defect or the change, plain, under about 70 characters.

<One to three sentences: what is wrong, where (file:line), what it costs.>

## Problem

<Evidence: the command, its output, the line that is wrong. Add the
cause only if you read it (skill propose-issue, step 2).>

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

### Words

- Use short sentences with one claim each. Split a sentence that carries
  two reasons.
- Name the thing: `golink.nix`, `just switch`, "the guard", not "the
  mechanism" or "this behavior".
- Say what happened, with the date: "failed on 2026-12-16", not "recently
  failed".
- Do not explain why a problem matters when the evidence already shows it.
  If an impact needs a sentence, give the concrete consequence ("a session
  reads an agent's guess as the user's decision"), not a general one.
- Skip the words under "Plain writing", and these issue-body habits: a closing summary that repeats the opening, "This matters
  because", "Note that", "In other words", and a sentence that only
  announces the next section.
- Bold is for nothing in a body, except the two lines of the ratings block.
- Use a numbered list for steps that happen in order and a bullet list for
  separate items. Use prose for a reason.
- Write "the user", not a name. Backtick `@name` and `owner/repo#123` so
  GitHub does not link or notify (skill `propose-issue` step 4).

## PR bodies

The headings are in `.github/PULL_REQUEST_TEMPLATE.md`, the rest of the
shape is in skill `ship` step 4, and the ratings scale is in
[risk-and-impact.md](risk-and-impact.md). The rules under "Plain writing"
and "Read-through" apply. These mistakes recur in agent-written PR bodies:

- A "Why" section that describes the feature. State what was wrong or
  missing before the change, then how the change answers it. A sentence
  that only says what the change adds belongs under "What changed".
- A claim the final diff contradicts. A count, a file name or a comparison
  ("the name matches the other pages") written with the first commit goes
  stale when later commits land. Check each one against
  `git diff --stat origin/experimental...HEAD` after the last commit, or
  leave the count out.
- A body that describes an earlier version of the branch. After a commit
  that changes what the PR does, rewrite the body with
  `just agent pr <file> --edit <n>`.
- A choices list in the first person. Write "Prose mentions were renamed
  too", not "I replaced every occurrence".

Skill `ship` step 6 re-reads the body against the diff before asking to
merge. Examples of rewritten "Why" sections are in
[claude-language-examples.md](claude-language-examples.md).

## Commit messages

The prefix rule is in skill `ship` step 3 and the `Co-Authored-By:`
trailer in AGENTS.md "Conventions"; `.githooks/commit-msg` fixes a
malformed Claude trailer and refuses text faces. The rules under "Plain
writing" apply. For the rest:

- Write the subject as a Conventional Commits prefix, an optional scope,
  and what the commit does in the imperative: `fix(rust): install rustc
  without its doc output`. Keep it under 72 characters, where GitHub cuts
  a commit title short.
- Open the body with why the change was needed, unless the subject already
  says it. Then say what changed where the diff does not show it plainly,
  such as a rename's reason or a behavior that moved. Do not list the
  files the diff already lists.
- End the body with how the change was verified and the rung reached:
  "`just wiki-lint` reported `MIRROR DRIFT`, then no findings after
  `fix-mirrors`", not "tested".
- Describe only what this commit contains, not the rest of the PR and not
  work still to come.
- Leave out the session: no "I tried", no attempts that did not land. A
  past incident the change answers is one dated line.
- For a security change, say what is now enforced, never what got past
  the old version (AGENTS.md, "Security and threat-model analysis").

Before, a constructed example of the habits above (session narration, no
reason, no verification):

```
docs: rename styleguide to style-guide-wiki

I renamed the wiki style guide and then also went through and fixed all
the places that mentioned it, including some comments in scripts I found
along the way.
```

After:

```
docs(wiki): rename styleguide to style-guide-wiki

The wiki now has more than one style guide, so the name says which area
this one covers. Links were rewritten with `just agent move-refs`; prose
and script comments that named the old file were renamed too.

Verified: `just agent preflight-brief` passes; a grep finds no remaining
`styleguide`.
```

