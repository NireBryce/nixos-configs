# planted-defects

_Last modified: 2026-12-21_

- **Source:** `.agents/skills/planted-defects/SKILL.md`
- **General kernel:** a checker that reports no findings on the real tree is tested by planting one known defect per check in a throwaway detached worktree, writing the expected finding for each before running, and diffing two checker versions' outputs on the same planted tree.
- **Strip/replace:** the `factcheck` check names and invocation, the `origin/experimental` base, the scratchpad path, and the lesson citations.
- **Evidence:** 2026-12-21, nine planted defects in a copy of this repo were all reported, with identical output, by factcheck main and by a branch with six fixes, which a clean run on the real tree could not show.
- **Depends on:** none; needs `git worktree` and a checker that can be pointed at a directory.
- **Recorded:** 2026-12-21
