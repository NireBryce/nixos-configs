# Extraction candidates — general agent orchestration

_Last modified: 2026-12-24_

One file per thing in this repo whose mechanism would work in *any* repo an
agent works in — skills, wiki conventions, lessons, hooks, lint scripts,
AGENTS.md structure — recorded for a general-purpose repo. For skills
and their scripts, that repo is [helen](https://github.com/NireBryce/helen);
[`move-skill-to-helen`](https://github.com/NireBryce/helen/blob/main/.agents/skills/move-skill-to-helen/SKILL.md)
there does the move. The other kinds have no such repo yet (2026-12-24).
Nothing here gets copied anywhere without the user asking
(AGENTS.md, the paragraph "File issues and PRs only in `NireBryce/nixos-configs`").

Maintained by skills `extract-agent-tooling` (one candidate, as you go) and
`extract-agent-tooling-all` (whole-repo sweep). Entry shape and the
generality test live in `extract-agent-tooling`; Nix-specific candidates go
in `../nix/` instead.

Candidates are the other `*.md` files here, one per candidate, named
`<short-name>.md` (kebab-case).
