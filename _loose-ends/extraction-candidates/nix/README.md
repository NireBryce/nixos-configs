# Extraction candidates — general Nix

_Last modified: 2026-12-24_

One file per thing in this repo that would serve any Nix flake / NixOS /
Home Manager / nix-darwin config, not just this fleet — module patterns,
flake-parts machinery, lint and diff scripts, Nix-specific traps and the
skills that guard them — recorded for a general Nix repo. For skills
and their scripts, that is the `nix-flakes` plugin in
[helen](https://github.com/NireBryce/helen);
[`move-skill-to-helen`](https://github.com/NireBryce/helen/blob/main/.agents/skills/move-skill-to-helen/SKILL.md)
there does the move. Modules and lint scripts have no such repo yet
(2026-12-24). Nothing here gets copied anywhere without the user asking
(AGENTS.md, the paragraph "File issues and PRs only in `NireBryce/nixos-configs`").

Maintained by skills `extract-nix-tooling` (one candidate, as you go) and
`extract-nix-tooling-all` (whole-repo sweep). Entry shape comes from
`extract-agent-tooling`; non-Nix agent tooling goes in
`../agent-orchestration/` instead.

Candidates are the other `*.md` files here, one per candidate, named
`<short-name>.md` (kebab-case).
