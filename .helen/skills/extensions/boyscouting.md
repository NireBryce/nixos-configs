# boyscouting in nixos-configs

- A missing `.gitignore` entry next to the code you are changing also qualifies.
- Correct a claim in `wiki/` or `AGENTS.md` that your change made stale with skill
  `docs-sync`, in the same change. To make text shorter, use skill
  `trim-docs`. To make it easier to understand, use skill `plain-prose`.
- When you cannot tell that a fix leaves behavior alone, verify it as you would the
  main change: "Bugs here serialize" in `AGENTS.md` says why.
- Mention a violation of the module style guide that you see while only reading a
  file, and do not fix it.
- This repo has one reviewer, and `ship` expects a branch with one purpose.
