# Claude language examples

_Last modified: 2026-12-20_

Pairs of text as an agent wrote it and as it should read. Each pair names
the habit it shows. Add a pair when a reviewer or the user rewrites agent
text; copy both versions as they were, and say what changed. The rules are
in AGENTS.md "Write plainly" and [the writing style guide](writing-style-guide.md).

## Contents

- [A section that only gives provenance](#a-section-that-only-gives-provenance)
- [A narrated sequence](#a-narrated-sequence)
- [A heading that names the issue's own purpose](#a-heading-that-names-the-issues-own-purpose)
- [A sentence that explains why the evidence matters](#a-sentence-that-explains-why-the-evidence-matters)
- [A vague time and a vague noun](#a-vague-time-and-a-vague-noun)
- [A reason told as one consumer's wish](#a-reason-told-as-one-consumers-wish)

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

## A reason told as one consumer's wish

From a factcheck PR body's "Why" section. The reader maintains factcheck,
not the consumer, and has not met the consumer's plan or the term
"generated region" in this context. The last sentence leaves out what "it"
and "from config" refer to.

Before:

```
nixos-configs wants its AGENTS.md "Write plainly" section copied into a
wiki style guide, with AGENTS.md staying the source. A generated region
can do that only through a repo plugin that hard-codes both files. A
mirror does it from config.
```

After, the general problem first, the consumer as the example:

```
A repo can keep the same passage in two files, such as a rule in
AGENTS.md that a wiki page repeats. Today the only way to check that the
copy still matches is to write a plugin that registers a generated region
and hard-codes both paths. A mirror names the two regions in the config,
so any repo can check a copy without writing Python.
```

Before, from a second factcheck PR body, with the same fault: the reason
describes the feature and leaves out the problem it solves.

```
A mirror links two places. A library lets one passage appear in any
number of files, with one file to edit.
```

After:

```
A passage repeated in three or more files needs one mirror per copy,
each pointing at whichever file holds the original. With a library, the
passage lives in a file of its own, and every copy is checked against
that file.
```
