# wiki-fact-check in nixos-configs

**Needs:** bash-guards

- Skill `book-fact-check` uses this procedure for the book, and adds what is specific to it.
- **Links, dates, siblings and counts** are for `just wiki-lint`, which checks only mechanical
  claims.
- **Why the agents only read:** on 2026-10-28 four agents fact-checked the book (about 600
  claims across thirteen files) and found about 45 claims to correct, most of them overstated
  or incomplete rather than wrong, plus one real defect in the repo.
- **Step 1:** keep an `X.md` with its `X-for-agents.md` and `X-history.md`. `just agent
  doc-partition --agents N` balances the whole in-scope set; for a subset, such as
  `wiki/fleet/`, group by area with `wc -w`.
- **Step 3, add to the prompt:** decrypt no secrets (`sops -d` is forbidden), and run no nix
  command that needs network. Name the branch too. The real sources are scripts, hooks,
  modules and recipes.
- **Step 5:** mark what cannot be checked from the repo `UNVERIFIED`, by skill `fact-hygiene`.
- **Step 6:** run `just wiki-lint`. Where nix is unavailable, the command is `nix develop
  ./flake -c factcheck check`. Make one push for the one commit, because CI runs on every
  push.
- **Step 7:** name the rung by "Before calling it done" in `AGENTS.md`.
