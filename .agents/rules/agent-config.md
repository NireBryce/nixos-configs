---
paths:
  - ".agents/settings.json"
  - ".agents/hooks/**"
  - ".githooks/**"
  - "flake/scripts/tests/test_guards.py"
---

# Agent settings, permissions, and guard hooks

- `.agents/settings.json`'s `permissions.allow` pre-approves a short list
  of read-only recipes for every clone and agent. **Only read-only commands
  with a closed argument surface go on it**: exact recipes, or
  `just <recipe> *` only when the recipe is `[positional-arguments]`, so
  arguments reach the script unparsed (`just agent <recipe> *` counts when
  the agent module sets `positional-arguments`, and the script must refuse
  an argument that reaches beyond what the recipe reads). Never `nix` itself: its flags and
  `--expr` reach far beyond evaluating this flake, so it stays a prompt;
  `just fingerprint` is the pre-approved drvPath. `test_guards.py` enforces
  both rules.
- `just` runs the nearest justfile up from its cwd, so
  `.agents/hooks/just-guard-pretooluse.sh` asks whenever that isn't this
  repo's `.justfile`; an exact rule like `Bash(just preflight)` only ever
  pre-approves this repo's recipe.
- Read-only `git` forms are already allowed by Claude Code itself. The
  guard hooks run first and a hook's deny wins over an allow rule, but they
  are string matchers, not a boundary.
- `attribution.commit` in `.agents/settings.json` makes Claude Code ask for
  `Co-Authored-By: Claude`. `.githooks/commit-msg` (wired by
  `just install-hooks`, or by the SessionStart hook) is the backstop: it
  auto-corrects only the `Claude <model> <email>` shape; any other agent's
  trailer passes through.
- `skillOverrides` in `.agents/settings.json` turns off one of Claude
  Code's own built-ins, listed as `ship-local (ship)`, by its key
  `ship-local`. It took the name `ship`, so the repo's own
  `.agents/skills/ship` disappeared from the listing and "ship it" stopped
  triggering it (2026-11-28). The key names the built-in only, never the
  repo's `ship`. Confirmed 2026-12-15: a session's skill listing shows the
  repo's `ship` and no `ship-local`.
- Guard fixtures live in `flake/scripts/tests/test_guards.py` (`just guards-test`);
  a guard's path patterns and its fixtures change together.
- helen writes `git-guard-pretooluse.sh`, `git_guard.py`, which that file starts and
  which decides, its modules `shell_vars.py` and `heredoc_data.py`, `session-start.sh`, `choices-reminder-stop.py`,
  `remote-path-stop.py`,
  `nix-untracked-guard-pretooluse.sh` and `untrusted-output-posttooluse.sh`.
  `just helen check` fails on an edit to one: change it in `NireBryce/helen`,
  with its test there, then run `just helen hooks sync --update`. The settings
  are in `.helen/config.toml`. The
  reasons and incidents that this repo's own copies recorded are in git: `git
  show 27b4b9e3:.agents/hooks/git-guard-pretooluse.sh`, and `session-start.sh`
  beside it.
- `session-start-extra` is this repo's own part of the session-start hook, which
  runs it and adds what it prints. It has no `.sh`, because the wiring tests
  expect each `.sh` file in `.agents/hooks/` in `settings.json`.
- `git_guard.py` runs a command through `shell_vars.py` (a module
  beside the hooks, not a hook) before reading it: a lowercase variable the
  command assigns a plain path at its start is substituted in, so `t=/abs`
  then `git -C "$t" ...` is checked against `/abs`. Any shape it is unsure
  of comes back unchanged and asks as before; its header lists them, and
  `ShellVars` in `test_guards.py` holds one fixture per shape. Widen it
  only with a fixture for the new shape.
- `git_guard.py` first runs a command with a heredoc through
  `heredoc_data.py` (a module beside the hooks, not a hook). It drops the
  body of a heredoc whose opening line is only `just agent commit ...` or
  `git commit ... -F -`, optionally ending in `|| exit N`, and whose
  delimiter is quoted (`<<'EOF'`; a bare `<<EOF` still expands `$(...)` in
  the body), so a commit message quoting
  a discarding git command is not read as one. `git_guard.py` reads any other
  heredoc as commands when something on the line could run it, such as
  `bash <<EOF` or `python3 - <<EOF`;
  `HeredocData` in `test_guards.py` holds the shapes. A command of this repo
  that reads a message goes in `message-commands` in `.helen/config.toml`,
  and only if it never runs its input.

- ZCode hook support was removed on 2026-12-15 and shelved in
  `_loose-ends/shelved/zcode/`. Hooks are wired in `.agents/settings.json`
  for Claude Code only.

- `workflow-guard-pretooluse.py` (matcher `Bash`) is a Python hook for the
  rules git-guard does not hold: branch-moving git in the main checkout asks,
  a push to `main` denies, and a mutating `gh` command aimed at another repo
  asks. `choices-reminder-stop.py` (the `Stop` event) blocks a stop once when
  a turn changed something and reported no "Choices I made" section; it
  passes when `stop_hook_active` is set, and on any transcript it cannot
  parse (it fails open). Its payload and transcript shape are not verified
  live; its limits are in the book chapter.
  `remote-path-stop.py` reads the transcript in the same way. It blocks a stop once
  when a reply shows a `git remote set-url` without a full path. The
  wiring test accepts `*-pretooluse.py`, `*-posttooluse.py` and `*-stop.py`.
- **A guard that reads a shell command gets its calls from `shell_calls.py`**, a module
  beside the hooks. It reads the command as the shell does, with the reader of helen's
  `git_guard.py`, and gives each call with its program, words, redirections and folder.
  Do not split the text by lines or separators, with `shlex`, or with a regex: a command
  can go over several lines, and a line can hold text that is no command. A fixture for a
  new guard has the command on the second line of a call, and one that only names it. When
  a sync from helen changes the reader, the fixtures of these guards show it.
- `secrets_guard.py`, `just_guard.py` and `impermanence_guard.py` decide for the `.sh` hook
  of the same name, which starts them through `run_python_guard` in `hook-lib.bash`. That
  function says so when Python is missing or the guard fails. They need Python 3.9 and no
  `jq`.
- The other shell hooks source `hook-lib.bash` (`require_jq <name> <what was not
  checked>`) for the no-`jq` warning. It is not a hook and is not in
  `settings.json`. Every hook entry in `settings.json` carries a `timeout`.
- `lesson-reminder-pretooluse.py` (matchers `Bash` and
  `Edit|Write|MultiEdit`, #460) is a Python hook, named `*-pretooluse.py`
  so the wiring tests count it as one; its imported modules
  `lessons_map.py` and `reminder_state.py` are not hooks. It reads `.agents/lessons-map.toml` from
  the edited file's own tree (a worktree's map, not the main checkout's)
  and puts each matching topic's reminder in `additionalContext` only --
  context for the agent, not a banner for the human -- once per topic per
  session (state keyed by the payload's session id and, in a subagent, its
  `agent_id`, because a subagent has a context of its own). A topic counts as shown
  once its call has run: the pre hook records it as pending under the call's
  `tool_use_id`, and `lesson-reminder-posttooluse.py` (PostToolUse, plus
  PostToolUseFailure) confirms it. A denied call
  never confirms, so its reminder comes again. Reminders also come again
  after a compaction: session-start-extra runs the pre hook with `--forget` for
  a SessionStart `source` of `compact`, which clears that session's
  records. It never decides; a
  broken map is one `systemMessage` and the call goes ahead. A guard that
  already warns on a topic's paths names itself in that topic's
  `delivered_by`, and a fixture checks it covers every glob.
- A hook's `systemMessage` reaches only the human (Claude Code's UI).
  Anything the agent must read -- a
  warning, or a decision's reason -- also goes in
  `hookSpecificOutput.additionalContext`; `test_guards.py` checks it for
  each warn, ask, and the #458 deny emitters.
- `untrusted-output-posttooluse.sh` (PostToolUse; matchers `Bash` and
  `WebFetch|WebSearch|mcp__claude_ai_.*`) adds a
  reminder to `additionalContext` after a command that returns third-party text
  (`gh issue|pr|repo view|list`, `gh api`, `curl`, `journalctl`, `dmesg`,
  `ssh`, ...; prefixes and paths do not hide them), and skips only by command
  (a pipe into `untrusted`, or `just threads` / `just agent journal` alone),
  never by a fence string in the output, which is attacker text. It never
  decides. `wiki/llm-aided-dev/untrusted-text.md` has the whole
  picture and the fenced readers.
- `.claude/` is a real directory. Its `settings.json`, `skills` and `rules`
  are symlinks into `.agents/`. Don't replace `.claude` itself with a
  symlink: Claude Code then refuses to create subagent worktrees.
