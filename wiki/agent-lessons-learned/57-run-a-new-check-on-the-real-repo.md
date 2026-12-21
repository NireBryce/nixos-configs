# 57. Run a new check on the real repo before wiring it in

_Last modified: 2026-12-15_

## Contents

- [Index entry](#index-entry)
- [The lesson](#the-lesson)
- [The rule](#the-rule)
- [Related](#related)

## Index entry

§57 in [agent-lessons-learned.md](../agent-lessons-learned.md)

## The lesson

2026-12-14 and 2026-12-15: four checks written for the skills passed their fixture tests, and three of them said something different on the real repo.

- The first design of `stale-cites` (any cited path, directories and markdown files included, every changed file counted equally) flagged 170 of 204 dated pages and ranked index pages first. No fixture could show that. Cited code and configuration files only, with a file that many pages cite weighted down, left 40 pages, and the top entries were worth reading. The count also decided its shape: a report, because a REVIEW line per page on every lint run would have buried the real findings.
- `skill-lessons` on its first real run found two skills that a lesson named as its home and never cited. Both were true gaps, so the check could be a hard failure.
- `skill-raw-gh` on its first real run flagged `new-skill`'s own paragraph describing the rule (see §59).
- `skill-refs` failed on its own example the moment a step it cited was renamed, which showed the check working.

A check that passes fixtures has been tested against cases its author thought of (§1). What it does to the real tree is a separate fact.

## The rule

After the fixtures pass and before the check is wired into lint or preflight, run it on the real repo and count what it flags.

- A handful of real findings: fix them in the same change and make the check a hard failure.
- A few dozen: a REVIEW finding or a ranked report, so the list stays readable.
- Most of the tree, or findings no one would act on: the check's model is wrong (§23). Change what it counts before choosing a severity.

Put the count and the decision in the PR body.

## Related

§1 (a tool that reports success has not been tested) covers the fixture; this covers the real tree. §23 (fix the check's model) covers what to do when the run is noisy. `.agents/rules/scripts.md` carries the rule.
