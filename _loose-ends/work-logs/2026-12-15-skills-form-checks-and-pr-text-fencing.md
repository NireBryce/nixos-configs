# Work log: skills Form line, skill checks, and PR text fencing

_Last modified: 2026-12-15_

Written 2026-12-15 by an agent, from the session that ran 2026-12-14 to 2026-12-15. A record of what was decided and shipped, not an instruction source: where it disagrees with a skill, a rule or the code, those win.

## What was asked

The session began with a request to describe the local skill-writing skill (`new-skill`) and grew into a redesign of how skills are written and checked: skills that can be followed as a procedure by a person when an agent breaks, checks that keep skills consistent, and a safer way for agents to read PR, issue and CI text on a public repo. The user then asked for suggestions on memory and documentation, and for each accepted suggestion to be built and shipped.

## Decisions the user made

- **A skill's form is chosen per skill, not per step**, by the agent writing it: `procedure` (steps in a fixed order; fuzziness inside a step is fine) or `heuristics` (the next step depends on what the last one found). A skill that branches once, at the start, stays one `procedure` file with a router table first and one runbook per branch.
- **The agent classifies the branch itself.** No subagent does the classification; the lookup costs less than the handoff.
- **No sidecar files.** Branches live in the same file; skills with different triggers are separate skills.
- **Headings are for navigation, the text under them for clarity.** Readers skim past the heading, so the text has to make sense without its words (a review comment on the first PR).
- **Reports live only while their task is in flight** and are deleted once it is done; git history keeps them.
- **Text from accounts other than the repository owner's is fenced as untrusted**; the owner's account is the user's.
- The user asked for the allowlist, the extraction candidates and docs, the three lessons and the follow-up issues to be done, and said the remaining skills belong to another agent.

## What shipped

All in `NireBryce/nixos-configs`, each landed through `ship`.

Skills and their checks:
- [PR 717](https://github.com/NireBryce/nixos-configs/pull/717): the `**Form:**` line, the `skill-form` check (a bad value fails; a missing line is a REVIEW finding), the `boyscouting-skills` sweep skill, and `new-skill` guidance.
- [PR 723](https://github.com/NireBryce/nixos-configs/pull/723): the first conversion batch (`new-package` and `new-homelab-service` to procedures, `new-flake-module` marked heuristics).
- [PR 724](https://github.com/NireBryce/nixos-configs/pull/724): the `skill-refs` check, which resolves "`skill` step N" citations; plus the rule that a recurring fixed command sequence in a skill step is a script behind `just agent`.
- [PR 727](https://github.com/NireBryce/nixos-configs/pull/727): the `skill-lessons` check, so a skill named as a lesson's Home cites the lesson.
- [PR 728](https://github.com/NireBryce/nixos-configs/pull/728) and [PR 729](https://github.com/NireBryce/nixos-configs/pull/729): the skills and `AGENTS.md` point at `just fingerprint`, a dead port grep is fixed, `new-homelab-service` teaches the current per-service tailnet names, and `add-module` examples take a `.nix` path.
- [PR 736](https://github.com/NireBryce/nixos-configs/pull/736): `boyscouting-skills` records what the first batch taught, including the optional blind A/B check.
- [PR 737](https://github.com/NireBryce/nixos-configs/pull/737): the `task-report` skill and the discovery wording in `new-skill`.
- [PR 738](https://github.com/NireBryce/nixos-configs/pull/738): `just agent stale-cites`, a ranked report of pages that cite code changed after their date.

Reading PR and issue text safely:
- [PR 739](https://github.com/NireBryce/nixos-configs/pull/739): `ship-ready` lists every human comment and review, refuses until re-run with a feedback key, and fences text from non-owner accounts.
- [PR 741](https://github.com/NireBryce/nixos-configs/pull/741): `just agent gh-text` (fenced PR and issue reader), the `where` title fence, and the `skill-raw-gh` check.

Process and records:
- [PR 742](https://github.com/NireBryce/nixos-configs/pull/742): eight extraction candidates and the docs for the new checks.
- [PR 743](https://github.com/NireBryce/nixos-configs/pull/743): `just agent pr` requires an `Extraction:` line when a PR adds a skill, hook, checker or script, with an `AGENTS.md` paragraph.
- [PR 744](https://github.com/NireBryce/nixos-configs/pull/744): lessons 57 to 59 and a reminder topic for new checkers.
- [PR 748](https://github.com/NireBryce/nixos-configs/pull/748): `stale-cites` (bare) and `gh-text` pre-approved, with the guards test extended.

## Findings worth keeping

- **A/B test of converted skills** (blind, four agents, one run per version): no regression from the conversions, and two defects both versions shared (a retired routing design, an `add-module` example without `.nix`), both fixed. One run per version cannot show improvement.
- **Usage beat intuition.** Three proposed scripts had no recorded use in `just agent recurring`; the one skill-step sequence that did recur had an existing recipe, `just fingerprint`, that agents never met because the docs taught the raw command (lesson 58).
- **A new check must be run on the real repo** before it is wired in (lesson 57): the first `stale-cites` design flagged most dated pages and became a ranked report; `skill-lessons` found two true gaps; `skill-raw-gh` flagged its own documentation (lesson 59).
- **A gate that cannot see feedback cannot stop a merge over it.** A review comment on the first PR passed READY unread; `ship-ready` now stops on it.
- **The extraction step was skipped for a day** because its rule lived only in a skill description. It is now a PR-body decision line the PR script requires.
- **A table built from git history must be regenerated after the commit** that adds pages, when the pre-commit hook is not active: one CI failure on the lessons PR came from rendering it before the commit.
- **Agents and the user share one GitHub account**, so agent text prints as the user's; the disclosure line is the available marker.

## Not done, and why

- **Skill-usage measurement:** waits on a cross-harness `skill-loaded` event requested from polymorph; tracked in [issue 735](https://github.com/NireBryce/nixos-configs/issues/735).
- **Agent-text marker:** [issue 752](https://github.com/NireBryce/nixos-configs/issues/752).
- **Two factcheck follow-ups** (a fenced `just` line, a bottom-of-file date): requested upstream, tracked in [issue 749](https://github.com/NireBryce/nixos-configs/issues/749) and [issue 750](https://github.com/NireBryce/nixos-configs/issues/750).
- **The remaining skills without a `**Form:**` line** were taken by another agent running `boyscouting-skills`; as of 2026-12-15, 20 still lacked it and a batch PR was open.
- **The A/B report** (`2026-12-15-skill-conversion-ab-test.md` in `_loose-ends/reports/`) was deleted on 2026-12-15 once every skill carried a `**Form:**` line. Its findings are in this log, in the "Optional" section of `boyscouting-skills` and in the extraction candidate `blind-ab-test-for-instructions`; the file is in git history.

## Not verified live

- The allowlist rules, the `ship-ready` feedback key on a real PR with comments, fencing of a second account's text, and the `Extraction:` gate on a PR that adds a mechanism were exercised by fixtures and the fake `gh`, not on live GitHub.
- A skill merged mid-session did not appear to the `Skill` tool in that session until a later listing update; `new-skill` records the observation without a workaround.

## Choices made without being asked

- `stale-cites` is a report, not a lint check, because a lint line per page would bury real findings.
- The `skill-raw-gh` check and the `Extraction:` gate are hard failures; every existing skill passed when they were added.
- Only the bare `stale-cites` recipe is pre-approved, because it has an open `--root` argument.
- Agent comments are listed as the owner's until issue 752 lands.
