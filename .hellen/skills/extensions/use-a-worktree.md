# use-a-worktree in nixos-configs

**Needs:** bash-guards

- Run the skill's script as `just agent worktree <command>`, from any
  directory in the repo. It is the same script with the same arguments.
- Branch from `origin/experimental` (skill `ship`). `.hellen/config.toml` sets
  it, so leave `<base>` out. Name the branch `<type>/<name>` with a type skill
  `ship` step 1 lists.
- Leave `--root` out too. The default, `.claude/worktrees/`, is ignored by git
  here, and `EnterWorktree` can switch into it. A session entered in one
  worktree is refused when it runs git against another checkout, so make the
  next worktree from inside the current one.
- `just agent where` shows the branch, dirty paths and commits ahead of
  `origin/experimental`. Use it for the skill's step 3.
- `workflow-guard-pretooluse.py` asks before a commit, merge, rebase,
  cherry-pick, revert, `am` or branch creation in the shared checkout. When the
  user told you to work there, that ask is the place to approve it. Otherwise
  make the worktree.
- After `just agent ship-land`, the worktree is detached at
  `origin/experimental` and its branch is deleted. Run `ExitWorktree` with
  `action: "keep"` if you entered it, then `git -C <shared checkout> worktree
  remove <path>`.
- `just branches` says which local branches have landed, by patch-id, and `just
  branches prune` deletes only those.
- The git guard denies `git checkout -- <paths>` and `git restore` on a dirty
  tree, even after the user approved the discard. Use the skill's stash steps,
  then `git stash drop`.
- For a throwaway checkout use `just agent worktree scratch`, `reset` and
  `drop`. The guard asks on each hand-typed equivalent. For another clone, put
  `--repo <clone>` before `scratch`.
- §44 (`wiki/agent-lessons-learned/44-git-in-hooks-needs-c.md`) has the full
  account of the `GIT_DIR` hook failure.
