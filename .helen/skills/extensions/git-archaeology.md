# git-archaeology in nixos-configs

- Run the skill's script as `just agent find-change '<text>'`, from any
  directory in the repo.
- This repo renames whole areas, so a file's current path often postdates the
  change, sometimes by a day. `modules/system` became `modules/config-system`
  in `e03027a0` (2026-09-14), and that became `modules/general-config` on
  2026-09-27. The homelab categories were consolidated on 2026-08-27.
- Use the skill for the hashes that skill `trim-history` keeps and skill
  `fact-hygiene` records, and to find where a secret came from for skill
  `triage-flagged-secrets`.
- PRs land by rebase when they have one commit, so cite the committer date
  (`%cs`), which the script prints.
- Read each hit before you name it. A search on 2026-09-15 for the commit that
  took a retired host's name out of the bash module's comment also listed
  `b73672c6` (2026-08-28), a prose pass that put the name back. The commit that
  removed it for good was `216a5ae7` (2026-09-03).
- Record hash and date together, as `.agents/known-dead-secrets.md` does.
