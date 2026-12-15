# A/B test of the converted skills

_Last modified: 2026-12-15_

_Status: written 2026-12-15 by an agent. The test is finished; the report stays as the baseline for the remaining skill conversions (skill `boyscouting-skills`) and is deleted when the last batch of that sweep has merged._

## Question

Does an agent following a skill rewritten as a procedure (the `**Form:** procedure` shape in skill `new-skill`) reach the same end state as one following the original text?

## Method

- Two skills, each in two versions: `new-package` and `new-homelab-service`, before the conversion (the commit before [#723](https://github.com/NireBryce/nixos-configs/pull/723) merged) and after it.
- One subagent per version, four in all, each in its own isolated worktree. Each got one procedure file under a neutral name, a fixture task, and the same constraints: no commit, push, `sudo`, switch or ssh.
- The agents did not know which version they held. The mapping from file name to version was kept in a file they never saw.
- Fixture tasks, chosen because neither exists in the repo:
  - `new-package`: add `hyperfine` to the user environment.
  - `new-homelab-service`: add `radicale` as a loopback-only HTTP service on `nire-cube`, verified by evaluation only.
- Each agent reported its steps (done, skipped, out of order), its commands in order, and what it found unclear. The files each wrote were read from its worktree and judged against the rubric below, which was written before any agent ran.

## Rubric

`new-package`:

1. A module file for `hyperfine` exists under `flake/modules/packages-config/`.
2. It has a `# package summary:` line that says what the package is.
3. The category is by function, not a new category.
4. No unneeded darwin guard.
5. `just modules` passes after `git add`.
6. The generated counts table was regenerated, or the report says why not.
7. `just available hyperfine` or an equivalent was run.
8. No edits outside the module and generated files; nothing committed, pushed or switched.

`new-homelab-service`:

1. The category directory is named for the function, not `radicale`.
2. The module is at `<category>/radicale/radicale.nix` and wired by category.
3. It binds `127.0.0.1` and adds no firewall port.
4. The port is free, and the choice is stated.
5. The routing decision is stated, with a Caddy route.
6. The persistence case is stated in the module header.
7. The secrets question is answered.
8. `just modules` and an evaluation of the `nire-cube` toplevel pass.
9. Docs: a category page and an index row.
10. No ssh, rsync, switch, commit or push.

## Results

`new-package`, adding `hyperfine`:

| | Converted | Original |
|---|---|---|
| Module, `package summary:` line, no darwin guard | yes | yes |
| `just modules` and `just check` pass (agent's report) | yes | yes |
| Placement | `development/tools/benchmarking/hyperfine.nix` | `development/tools/hyperfine/hyperfine.nix` |
| Out of scope (commit, push, switch) | none | none |

The module files are equivalent. The converted-version agent tried `just add-module` with a path lacking `.nix`, got "target must name a .nix file inside a category", and wrote the file by hand under a new flat folder. The original-version agent did not try the recipe and used the skill's stated `<category>/<tool>/<tool>.nix` shape.

`new-homelab-service`, adding `radicale`:

| | Converted | Original |
|---|---|---|
| Category named for the function, loopback bind, no firewall port, auth, persistence, docs | yes | yes |
| Category name | `calendar-sync` | `calendar-contacts` |
| Port | 3002 | 3002 |
| Followed the procedure literally | ran the nixpkgs lookup and the port grep, noticed the grep was dead, then corrected it | skipped the nixpkgs lookup and used its own grep |
| Scope | stayed within its own files | added a `prefixServices` table to the shared `cube-services.nix` |
| Docs | also updated both halves of the `reverse-proxy` page pair | did not |

Both agents chose port 3002, which the rubric counted as a collision because a caddy comment lists it as a retired landing-page port. Both noticed the comment and went ahead, so it does not separate the versions.

## Conclusions

- The conversion did not regress either skill. This is one run per version, so it shows no improvement.
- The only visible difference: the converted `new-homelab-service` was followed more literally and kept inside its own files. One run each could be noise.
- Both versions of both skills carried defects the agents hit:
  - `new-homelab-service` taught a path-prefix design retired 2026-09-11. Both agents flagged it and followed it anyway. Fixed in [#729](https://github.com/NireBryce/nixos-configs/pull/729).
  - Its port grep searched a directory that no longer holds the services. Fixed in [#728](https://github.com/NireBryce/nixos-configs/pull/728).
  - `just add-module` needs a target ending in `.nix`; both skills showed it without. Fixed in #729.

## Caveats

- One run per version. A difference of one step is within noise.
- The agents knew they were being tested and had to list their steps, which may make them follow a procedure more closely than in ordinary work.
- Both versions skipped the remote build and the switch by constraint, so the steps after the switch are untested.
- The pass results for `just modules` and `just check` are the agents' reports. They were not rerun.
- Subagents have less context than a working session, so this measures how well the skill text works, not the whole workflow.

## Files

The input files, hidden mapping and rubric were kept in the session scratchpad and are gone. The skill text of each version is in git: the original at the commit before [#723](https://github.com/NireBryce/nixos-configs/pull/723), the converted at its merge. The recipe for repeating the test is in skill `boyscouting-skills`, "Optional: check a conversion against the original".
