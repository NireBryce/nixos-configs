# 58. Look at usage before building a helper

_Last modified: 2026-12-15_

## Contents

- [Index entry](#index-entry)
- [The lesson](#the-lesson)
- [The rule](#the-rule)
- [Related](#related)

## Index entry

§58 in [agent-lessons-learned.md](../agent-lessons-learned.md)

## The lesson

2026-12-15: a list of improvements to the skills proposed three scripts for steps that skills describe: a port lookup, a nixpkgs-module lookup and a remote build. `just agent recurring` (253 sessions) showed none of them as a recurring sequence. The one skill-step sequence that did recur was the pair of `nix eval --raw ...drvPath` calls, in 44 sessions, and a recipe for it, `just fingerprint`, already existed and had no recorded use. The skills and `AGENTS.md` taught the raw command, so agents never met the recipe. The fix was the text that teaches the command, and no script was needed. The same read found a skill step whose port search targeted a directory that no longer held the services, so it returned nothing.

## The rule

Before proposing a helper, read the recurring report (`just agent recurring`):

- A sequence with no recipe and many sessions is a script candidate.
- A sequence that already has a recipe with no sessions means the docs teach the raw command. Change the doc that teaches it, in the same change, and build nothing.
- A step nobody repeats gets no script, however tidy it looks.

## Related

Skill `agent-scripts` carries the rule and says how to read the report. §1 covers testing what a tool reports.
