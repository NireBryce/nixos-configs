# planted-defects in nixos-configs

**Needs:** bash-guards

- **Applies to** `factcheck`, a script under `flake/scripts/` that reports findings, and a
  bump of the flake input that provides one. A new checker's own tests go in its commit
  (§1), and it is also run on the real tree and its findings counted (§57).
- **The copy:** `just agent worktree scratch origin/experimental --name defects --root
  <scratchpad>` prints its path. Use `just agent worktree reset <path>` and `drop <path>`
  for step 7. The script does these, so the git guard does not ask at each step.
- **Two versions of `factcheck`:** check out the old pin and the new one in a clone, and run
  each with `python3 <clone>/bin/factcheck --root <worktree>`.
- **Step 1:** `flake/scripts/factcheck.sh checks` lists every registered check, with this
  repo's own plugins that `factcheck.toml`'s `[plugins] load` adds from `tools/docchecks/`.
  Cover at least those that CI relies on: `recipes`, `links`, `anchors`, `mirrors`,
  `skills`, `skill-files`, `docrefs`, `contents`, `generated`, `dates`, `conflicts` and
  `siblings` (the edit hook reads its output). Add one plugin check, such as `skill-form` or
  `lessons`.
- **Step 2, the smallest edits:** remove a recipe that a page names, point a link at a
  missing file, point an anchor at a missing heading, change one line inside a mirrored
  block, name a skill that does not exist, write a bare count of files, break a Contents
  block, add a conflict marker, edit inside a generated region, write a date in the future,
  or edit one half of a wiki pair only.
- **Step 3, why not to commit:** the pre-commit hook regenerates the recent-pages tables when
  a wiki page is staged, which overwrites a defect in them. It also runs the lint ratchet,
  and the commit asks the user to approve a signature that nobody needs.
- **Reading the result:** the exit status is §20, "no findings" is §22, checking the defect
  first is §3, and reporting the checker instead of widening the escape list is §23.
- **Step 8:** put the list and the result in the PR body.
- On 2026-12-21, nine planted defects in a copy of this repo showed that a `factcheck` change
  still reported every class of finding that this repo relies on. A clean run could not show
  that.
