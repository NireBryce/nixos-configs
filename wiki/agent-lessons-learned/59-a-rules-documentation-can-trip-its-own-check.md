# 59. A rule's documentation can trip its own check

_Last modified: 2026-12-15_

## Contents

- [Index entry](#index-entry)
- [The lesson](#the-lesson)
- [The rule](#the-rule)
- [Related](#related)

## Index entry

§59 in [agent-lessons-learned.md](../agent-lessons-learned.md)

## The lesson

A lint that flags a pattern also flags the text that explains the pattern.

- The `**Needs:**` tag section in `new-skill` already avoids naming the commands its check looks for, and says so.
- 2026-12-15: when `skill-raw-gh` was added, its first real run flagged `new-skill`'s paragraph that described the rule, because the paragraph spelled out the raw commands. The paragraph was reworded to name the forms without writing them as the check reads them.
- 2026-12-15: `skill-refs` failed on `new-skill`'s own example citation when the step it pointed at was renamed. That one is the check doing its job; it is listed because the example has to be kept in step.

## The rule

When a lint flags a pattern, write the documentation of that rule so the lint passes: describe the trigger in words, or give an example the lint accepts, and keep a literal example out of prose. Run the lint on the documentation as part of adding it (§57). A literal trigger belongs in the check's own fixtures, not in the page that explains the rule.

## Related

§57 (run a new check on the real repo) is how this is found. §23 (fix the check's model) applies when the pattern cannot be described without tripping it.
