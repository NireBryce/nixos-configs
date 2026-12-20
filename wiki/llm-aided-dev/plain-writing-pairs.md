# Plain writing: before and after

_Last modified: 2026-12-20_

Pairs of text as an agent wrote it and as it should read. Each pair names
the habit it shows. Add a pair when a reviewer or the user rewrites agent
text; copy both versions as they were, and say what changed. The rules are
in AGENTS.md "Write plainly" and [the issue style guide](issue-style-guide.md).

## Contents

- [A section that only gives provenance](#a-section-that-only-gives-provenance)
- [A narrated sequence](#a-narrated-sequence)
- [A heading that names the issue's own purpose](#a-heading-that-names-the-issues-own-purpose)
- [A sentence that explains why the evidence matters](#a-sentence-that-explains-why-the-evidence-matters)
- [A vague time and a vague noun](#a-vague-time-and-a-vague-noun)

## A section that only gives provenance

Before:

```
## Where it came from

The skills work on 2026-12-15, where the command was moved to pass
`skill-files`.
```

After, one line under Problem:

```
Moved out of the fence on 2026-12-15 to pass `skill-files`.
```

## A narrated sequence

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

## A heading that names the issue's own purpose

Before:

```
## What this tracks

When factcheck lets a scope put the line at the bottom, turn that check on
for the skills.
```

After, as the opening sentence:

```
Turn on factcheck's `dates` check for skills once upstream lets a scope put
the line at the bottom.
```

## A sentence that explains why the evidence matters

Before:

```
That matters because a session that reads agent-written text as the
user's decision treats an earlier session's guess as settled.
```

After, with the consequence stated directly:

```
A session that reads an agent's text as the user's decision treats an
earlier guess as settled.
```

## A vague time and a vague noun

Before:

```
The mechanism recently failed on the new host.
```

After:

```
`just switch` failed on nire-cube on 2026-12-16.
```
