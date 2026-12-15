# blind-ab-test-for-instructions

_Last modified: 2026-12-15_

- **Source:** `.agents/skills/boyscouting-skills/SKILL.md` ("Optional: check a conversion against the original")
- **General kernel:** to check that a rewritten instruction file still gets agents to the same end state, give isolated agents each version under a neutral name with the mapping hidden, the same fixture task and the same constraints; write the rubric before any run; judge the files each agent wrote, not its report; read one run per version as a regression check, not as proof of improvement; fix defects both versions share separately.
- **Strip/replace:** `isolation: "worktree"`, the fixture tasks (a package, a service), the repo's check commands as the end-state judge.
- **Evidence:** one run on two skills (2026-12-15) found no regression and two defects shared by both versions, both fixed.
- **Depends on:** a way to run isolated subagents; an end state the repo's own checks can judge.
- **Recorded:** 2026-12-15
