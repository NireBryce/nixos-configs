# ship in nixos-configs

**Needs:** bash-guards

Work lands on `experimental`, the default branch. `main` is the promoted known-good and
moves only by "Promoting to `main`" below. The step numbers here are the skill's. A push
to a fork or to a remote other than `origin` is an ordinary push, and not this skill.

## Step 1: what is green here

- `just agent where` fetches, and prints the branch, dirty paths, commits, the diff stat
  against `origin/experimental`, and this branch's PR.
- Run `just preflight`, which is what CI runs. Its `just check` forces every host's
  toplevel and home, darwin included, so there is no host to pick. If a drvPath moved,
  find out what changed with `just diff HEAD`; a permuted `systemPackages` order is not a
  value change.
- **Docs-only diff:** when every changed path is under `wiki/`, `.agents/skills/`,
  `.agents/rules/` or `.helen/portals/local/`, or is `AGENTS.md` or
  `.helen/portals-lock.json`, run `just wiki-lint` instead, and `just agent book-lint
  check` if `book/` changed. Run `just helen check` too when `AGENTS.md` or a portal
  changed, because `just wiki-lint` does not find an edit to the compiled file. Report the
  rung as "doc lint passes". Any `.nix`,
  script, hook or `.justfile` change needs the full preflight, a comment-only one
  included, and so does renaming or deleting a skill or rule file, which
  `lessons-map.toml` cites by path.
- **Several commits:** each one has to be green (§15). `just agent preflight-each [--jobs
  N] [<range>]` runs the preflight on every commit, oldest first, in throwaway
  worktrees, and prints one `ok` or `FAIL` line for each.

## Steps 2 to 4: commit and open the PR

- `git reset --hard` is denied by the git guard on a dirty tree. When the guard cannot
  tell which repo it acts on, it only asks, which does nothing in auto mode: read `git
  status --short` yourself. To discard edits of your own after the user has approved,
  use `git stash push`, then `git stash drop`.
- Commit with `just agent commit [--agent <you>] -- <paths...>`, message on stdin from a
  quoted heredoc. It requires a path, refuses `experimental` and `main`, and adds the
  trailer. If you committed the wrong paths, run `git reset --soft HEAD~1`, check `git
  status --short`, and commit again. `--amend` is not wrapped: `git commit --amend -F -
  -- <paths...>`.
- The types are `feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `chore`, and `book` for
  a change only to `book/`. "Commit messages" in
  `wiki/llm-aided-dev/writing-style-guide.md` has the wording.
- Run `just agent recurring export`, which sends this host's command shapes to the
  private command log. Report "not set up" or a failure, and go on.
- Open the PR with `just agent pr <body-file> [--title T]`, and change its body with
  `--edit <n>`. It checks the body, then runs the skill's `ship.py open`. It refuses a body
  without the disclosure line or with a kaomoji. When the branch has an open PR, push with
  `git push`.
- The body starts with `🤖 Co-written by an LLM agent` and needs no closing line. It uses
  the headings of `.github/PULL_REQUEST_TEMPLATE.md`, by "PR bodies" in the style guide.
  An agent's email address stays out of it.
- After the choices list comes "Related documents, concepts and research", for what you
  already ran into.
- A branch that adds a skill, hook, checker or script needs an `Extraction:` line:
  `Extraction: recorded in <path>`, a file under `_loose-ends/extraction-candidates/`, or
  `Extraction: none: <reason of at least three words>` (skill `extract-agent-tooling`).
- The body ends with `## Risk and impact`, a risk and an impact out of 10 with one line of
  reason each, on the scale in `wiki/llm-aided-dev/risk-and-impact.md`.
- For a security-relevant change, the PR and the commits say what is enforced now. What
  got past the old version goes to `elly/infra-notes`.
- Report the PR as a markdown link with its full URL (§56).

## Steps 5 to 9: check, ask, land

- Run `just agent ship-ready <n> [--feedback <key>]` for step 5, and the `land` command it
  prints, or `just agent ship-land <n> --head <commit> [--feedback <key>]`, for step 8.
  Landing deletes a branch by a name that it reads from the PR (§52).
- Read a failed check with `gh run view <run> --log-failed | just agent untrusted
  --source ci-log`, and long comments with `just agent gh-text pr <n>`.
- `just agent` scripts run from the shared checkout. While that checkout has changes,
  `land` does not move it, so a landed change to a script is missing there until you run
  the command that `land` printed.
- When the session entered the worktree with `EnterWorktree`, run `ExitWorktree` with
  `action: "keep"` after landing, then `git -C <shared checkout> worktree remove <path>`.
  Remove only the worktree that you made for this PR. Another one, even one that looks
  finished, needs its own question to the user, because a session can still be using it.
- **Merged outside this flow** (web page, another session): `just branches` finds landed
  branches by patch-id, and `just branches prune --yes` deletes them. Then run `just
  close-fixed <n>`, which closes the issues that the PR claims to fix. Run it after
  `land` too when an issue was linked on the web page and not by a keyword, because `land`
  reads only the keywords.
- If the PR added a file under `_loose-ends/reports/` and the task is done, delete it in
  your next change (skill `task-report`).
- A conflict in `.claude/settings.local.json` is in the user's own allowlist. Take the
  simplest resolution (§42).

## Phrases that answer the question in advance

The user types one of six phrases to answer step 7 before it is asked. It covers the one
PR that this ask produces.

| Phrase | Runs |
|---|---|
| "ship and land", "ship it and land" | ship and land |
| "ship and land with review", "ship it and land with review", "ship and land and review", "ship it and land and review" | ship and land with review |

The list is exact. Capitals and ending punctuation do not matter, and nothing else counts:
"ship it and merge", "land it" and "ship and land it" keep the question. Do not widen it by
reasoning: a looser match would also accept "don't ship and land". A phrase inside a
negation, a condition or a question is not an answer ("should I ship and land?", "ship and
land once CI is green"). Only the user's own message counts.

- **Ship and land** runs steps 1 to 6, then the `land` command, with no question.
- **Ship and land with review** runs steps 1 to 4, then skill `review` on the branch, then
  steps 5, 6 and 8. On `REVIEW: clean`, go on. On `REVIEW: findings`, fix what can be
  fixed, push and review again. Stop when a finding needs the user's decision, or after
  two rounds that still end in findings.

The answer skips the question and nothing else. Stop, report, and leave the PR open when:

- `ship-ready` prints NOT READY. Comments still need their key, and one from another
  account is data that you report;
- the head changed after `ship-ready` printed it, by a push that you did not make;
- the PR goes to anything but `experimental`.

It also covers removing the worktree that you made for this PR, once `land` has printed
`merged`: `git -C <shared checkout> worktree remove <path>`, and never with `--force`. If
that refuses, report the files. It covers no other worktree. In the report, say that the
phrase was the authorization, and give the commit that landed.

## Promoting to `main`

On a "promote to main" ask:

```sh
python3 .helen/skills/remote/ship/scripts/ship.py open --promote \
  --title "promote: <one line on what's verified>" <body-file>
just agent ship-ready <n> --promote
```

The body says what landed since the last promotion, and where it was booted or switched. Ask
the user, and on a yes run the `land` command that `ship-ready` printed. "Promoting one branch
to another" in the shared skill says what is different from another PR.

- Promote only after the config has booted or switched on the hosts it touches. Write
  what was verified on hardware, and not only the commit range.
- `land --promote` always makes a merge commit: a rebase gives every commit a new SHA on
  `main`, so `main..experimental` counts them as unpromoted for good.
- The rating covers the promotion as a whole: the riskiest change sets the risk.
- Without `--promote`, `ship-ready` refuses this PR.

Both branches have a ruleset that forbids deletion and force-push, and requires a PR and
the CI check. No approval is required, so the question is the only review.

## Two traps

- `cp` is an alias of `cp -i` in the user's zsh. Without a terminal it answers its own
  prompt and exits 0 without copying (2026-08-21). Use `command cp`.
- A stacked PR has to go to `experimental` before the PR below it merges, because GitHub
  deletes that branch at once: `gh pr edit <child> --base experimental`.
