---
name: planted-defects
description: Tests a checker by planting one known defect per check in a throwaway copy of the repo; use it when changing or bumping a checker whose clean run proves nothing.
when_to_use: Bumping factcheck or another lint input, refactoring a checker, a new checker version reports no findings, comparing old and new checker output, asked whether a check still catches anything.
---

# Testing a checker with planted defects

**Needs:** bash-guards
**Form:** procedure

## Applies to

- A change to a checker this repo runs (`factcheck`, a script under
  `flake/scripts/` that reports findings), or a bump of the flake input that
  provides one, when the run on the real tree reports no findings.
- Comparing two versions of a checker: the old pin against the new one, or
  main against a branch.

It does not apply to a new checker's own fixture tests: those go in the same
commit as the checker (§1), and a new checker is also run on the real tree and
its findings counted (§57). This skill is for a checker that already passes
its tests and the real tree.

## Why this exists

"No findings" on the real tree means either the tree is clean or the checker
stopped looking. The two print the same thing (§22). A checker's own tests
use its own fixtures, so they miss a change in how it reads this repo's
config, paths or justfile. On 2026-12-21, nine planted defects in a copy of
this repo showed that a factcheck change still reported every class of finding
this repo relies on, which a clean run could not show.

## Before you start

- Work in a throwaway detached worktree. The defects are edits nobody may
  ship, so never plant them in the shared checkout or in a branch's worktree:
  `just agent worktree scratch origin/experimental --name defects --root
  <scratchpad>` prints its path. It is made, reset and removed by the
  script, so the git guard does not ask at each step (skill
  `use-a-worktree`).
- Have both checker versions runnable. For `factcheck`, check out each rev
  (the old pin and the new one) in a clone and run it against the worktree
  with `python3 <clone>/bin/factcheck --root <worktree>`.
- Run the checker on the unmodified worktree first, with each version, and
  save both outputs. Expect no findings from either; if one reports
  findings, plant nothing until that is understood.

## Steps

1. **List the checks to cover.** Take them from the checker itself, not
   from memory: for `factcheck`, `flake/scripts/factcheck.sh checks` lists
   every registered check, including the repo's own plugins that
   `factcheck.toml`'s `[plugins] load` adds from `tools/docchecks/`. Cover at
   least the checks this repo relies on in CI: `recipes`, `links`,
   `anchors`, `mirrors`, `skills`, `skill-files`, `docrefs`, `contents`,
   `generated`, `dates`, `conflicts` and `siblings` (the edit hook reads its
   output), plus one plugin check such as `skill-form` or `lessons`, which
   exercises the plugin interface.
2. **Write one defect per check, each in a different file.** Each defect is
   the smallest edit the check exists to catch: remove a recipe a page names,
   point a link at a missing file, point an anchor at a missing heading,
   change one line inside a mirrored block, name a skill that does not exist,
   write a bare count of files, break a Contents block, add a conflict
   marker, edit inside a generated region, write a date in the future, edit
   one half of a wiki pair only. Record each as `check, file, expected
   finding` in a scratchpad file before running anything.
3. **Plant all of them and stage them** in the throwaway worktree with
   `git -C <worktree> add -A`. `factcheck` lists files with `git ls-files`,
   which reads the index, so a staged tree is what it sees. Do not commit:
   the pre-commit hook regenerates the recent-pages tables when a wiki page
   is staged (overwriting a defect planted in those tables) and runs the
   lint ratchet, and the commit opens a signing prompt for nothing.
4. **Run each checker version** on the worktree and save each output to the
   scratchpad. Read the real exit status, not a piped one (§20): expect
   non-zero from both.
5. **Match the output against the list from step 2.** Every planted defect
   should appear once, named by its check and file. A missing one is the
   finding this skill exists for. An extra one is either a second real defect
   the edit caused, or the checker reading the tree differently from before.
6. **Diff the two versions' outputs** (`diff old.txt new.txt`). Expect them
   to match, apart from changes the upstream commits announce (a reworded
   finding, a path printed relative). Every other difference is a change in
   behavior to explain in the PR.
7. **Remove the worktree**: `just agent worktree drop <worktree>`. The
   staged defects go with it; nothing was committed. To plant a second set
   first, `just agent worktree reset <worktree>` returns it to the commit it
   was made from, staged edits included.
8. **Say which rung you reached.** All defects reported by both versions,
   with matching output, means the checker still catches each class of
   defect planted, on this repo's config. It says nothing about a class not
   planted. Put the list from step 2 and the result in the PR body.

## If something fails

- A planted defect is not reported: check the defect first (§3). Read the
  check's source for what it matches and confirm the edit is that shape (a
  link in a fenced code block is not a link). If the edit is right, the
  checker stopped looking; that is a bug in the checker, not in the plant.
  Report it instead of widening the escape list (§23).
- Both versions miss the same defect: the check never caught it here. Record
  it in the PR as a gap, not as a regression.
- The unmodified worktree reports findings: the worktree is not a copy of
  what CI checks (an untracked file, a different base). Drop it, make it
  again from `origin/experimental`, and go back to "Before you start".
- The run hangs or takes far longer than on the real tree: the checker may
  be walking `.git` or a symlinked directory. Compare its runtime on the
  unmodified worktree with the other version's.

_Last modified: 2026-12-21_
