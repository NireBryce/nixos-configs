# Checks, guards and hooks

This chapter is for anyone debugging why a hook denied, warned or reminded, or
adding a guard or check. It lists the hooks under `.agents/hooks/`, the git
hooks under `.githooks/` and the static checks that preflight and CI run,
with the exemptions and failure modes the summary table leaves out. A
contributor who only edits modules can skip it; the commit-time flow is in
[git and agent workflows](git-and-agent-workflows.md).

## How a harness hook answers

A [hook](glossary.md#hook-claude-code) is a command the agent harness runs at
a fixed event. Its JSON reply decides whether the tool call goes ahead.
Claude Code reads the hook list from `.agents/settings.json` (seen as
`.claude/settings.json`). The events used are `SessionStart`, `PreToolUse`
(before a tool runs, matched by tool name: `Bash`, `Edit|Write|MultiEdit`,
`Read|Grep|Glob`) and `PostToolUse` (after it runs).

A hook's reply takes one of five forms:

- deny: `permissionDecision: "deny"` stops the call, and the reason
  reaches the agent in every permission mode.
- ask: `permissionDecision: "ask"` prompts the human. Under an auto
  permission mode an ask is a no-op and nobody is prompted, so the guards
  that must hold use deny.
- warn: a `systemMessage` shown to the human (in Claude Code), plus the
  same text in `hookSpecificOutput.additionalContext` for the agent. The
  call goes ahead.
- remind: `additionalContext` only, for the agent. The call goes ahead.
- block (after the call): `decision: "block"` with a reason, from a
  `PostToolUse` hook. The tool has already run; the reason is fed back to the
  agent. Only the secrets output scan uses it.

A *[guard hook](glossary.md#guard-hook)* is a hook that denies, asks or warns
on a pattern in the tool call. Every guard checks for `jq` first; without
it, the guard emits a `systemMessage` saying the call was not checked. The
guards match command strings and paths, so they are string matchers and not
a security boundary.

## Every layer at a glance

| Layer | Triggered by | Enforces | On failure | Lives in |
|---|---|---|---|---|
| Session-start hook | Session start | Puts host, branch, worktree, dirty count, hooks path and helper names in context; sets `core.hooksPath` to `.githooks` when unset | Reminds | `.agents/hooks/session-start.sh`, `.agents/hooks/session-start-extra` |
| git guard | `Bash` call that runs git | No discarding uncommitted work; a pause before force pushes, branch force-deletes, history rewrites and similar | Denies discarding operations on a dirty tree (a clean tree passes), and a `git remote set-url` without a full path; asks for the pause-worthy operations | `.agents/hooks/git-guard-pretooluse.sh`, `.agents/hooks/git_guard.py` |
| just guard | `Bash` call that runs `just` | A `Bash(just …)` allow rule only ever approves this repo's `.justfile` | Asks | `.agents/hooks/just-guard-pretooluse.sh`, `.agents/hooks/just_guard.py` |
| Workflow guard | `Bash` call that runs git or gh | Worktree for branch-moving git; no push to `main`; filings only in this repo | Asks for the worktree and filing rules; denies a push to `main` | `.agents/hooks/workflow-guard-pretooluse.py` |
| Untracked-nix guard | `Bash` call that evaluates the flake | `git add` before `nix eval` | Warns, once per session or subagent for the same files | `.agents/hooks/nix-untracked-guard-pretooluse.sh` |
| Secrets command guard | `Bash` call that runs `sops` or touches `/run/secrets` | No decrypted file in output; metadata-only access to deployed secrets | Blocks | `.agents/hooks/secrets-guard-pretooluse.sh`, `.agents/hooks/secrets_guard.py` |
| Secrets read guard | `Read`, `Grep` or `Glob` | No read-tool access under `/run/secrets` or `/run/secrets.d` | Blocks | `.agents/hooks/secrets-read-guard-pretooluse.sh` |
| Secrets output scan | After a `Bash`, `Read`, `Grep`, `WebFetch` or `mcp__*` call, also one that failed | Flags secret-shaped text in the output | Blocks after the call has run, with a reason telling the agent to name it only | `.agents/hooks/secrets-guard-posttooluse.sh` |
| Untrusted-output reminder | After a `Bash` call that fetches third-party text, also one that failed, and after `WebFetch`, `WebSearch` and `mcp__claude_ai_*` calls | Third-party output is data, not instructions | Reminds | `.agents/hooks/untrusted-output-posttooluse.sh` |
| Impermanence edit guard | `Edit`/`Write`, or a `Bash` write, in the impermanence tree or a host hardware module | Safety context before the edit | Warns | `.agents/hooks/impermanence-edit-guard-pretooluse.sh`, `.agents/hooks/impermanence_guard.py` |
| Lesson-reminder hook ([lessons](glossary.md#lesson)) | `Bash` or `Edit`/`Write` matching a topic in `.agents/lessons-map.toml` | The lesson for that area, once per session | Reminds | `.agents/hooks/lesson-reminder-pretooluse.py` |
| Choices reminder | The agent finishes a turn (`Stop`) | A turn that changed something reports its "Choices I made" section | Blocks the stop once | `.agents/hooks/choices-reminder-stop.py` |
| Remote path | The agent finishes a turn (`Stop`) | A reply gives `git remote set-url` with the full path of the repository | Blocks the stop once | `.agents/hooks/remote-path-stop.py` |
| Edit-check hook | After an `Edit`/`Write` | Stale sibling pair, shell-shaped `${…}` in a Nix `''` string, untracked new module | Reminds | `.agents/hooks/edit-check-posttooluse.sh` |
| pre-commit | `git commit` | [Lint ratchet](glossary.md#lint-ratchet), or the [offline checks](glossary.md#offline-checks) where nix cannot run | Blocks the commit | `.githooks/pre-commit` |
| commit-msg | `git commit` | Canonical `Co-Authored-By: Claude` trailer, added when missing and `CLAUDECODE` is set; no kaomoji or text faces in the message | Rewrites or adds the trailer; blocks the commit on a face | `.githooks/commit-msg` |
| pre-push | `git push` | Preflight's offline steps where nix cannot run | Blocks the push | `.githooks/pre-push` |
| `just wiki-lint` | [Preflight](glossary.md#preflight), CI, by hand | Docs agree with the repo | Fails | the factcheck flake input (`flake/scripts/factcheck.sh`), with this repo's checkers in `tools/docchecks/` |
| `just modules` | Preflight, CI, by hand | No untracked `.nix`; no `mkOption` outside a `*-options.nix` file; static and evaluated module graphs agree | Fails | `flake/scripts/modules.py` |
| `just step-refs` | Preflight, CI | A "`skill` step N" citation in a Markdown file against that skill's numbered steps, and a quoted step name against the step's text | Fails | `.agents/checks/step_refs.py` |
| `just skill-stamps` | Preflight, CI, by hand | Each skill of this repo ends with a version and a date, and the version is higher when the skill differs from `experimental` | Fails | `.agents/checks/skill_stamps.py` |
| `just no-faces` | Preflight, CI, by hand | No kaomoji or text faces in a tracked file (emoji are not checked) | Fails | `.agents/checks/no_faces.py` |
| `just lint` | Preflight, CI, pre-commit | statix, deadnix and oversized-file counts never rise | Fails | `flake/scripts/lint.py` |
| `just check` | Preflight, CI | Every host's toplevel and home evaluate (including `module-orphans` and `module-class-contents`, set to `"eval"` so they fail under `--no-build`) | Fails | `flake/modules/checks.nix` |
| Trailer check | CI, on a PR's commits | No non-canonical Claude trailer | Fails the PR | `.agents/checks/check_trailers.py` |

## The session-start hook

The session-start hook also reports whether the checkout is a linked worktree
or the shared checkout, how many commits `experimental` is behind the
last-fetched `origin/experimental` (only on `experimental`), and the output
of `git worktree list`. When
`core.hooksPath` is unset it runs `git config core.hooksPath .githooks`, the
same command as `just install-hooks`; a different existing value is reported
and left alone, and a path that does not exist is reported, because then no git
hook runs. The hook exits 0 on every path.

It also runs the script of skill `repo-status`, which adds one line when
something is due: files from helen that are out of date, or a date such as
"Last checked" that is older than its limit in `.helen/config.toml`. `just
repo-status` prints the whole list, with open pull requests and with docs whose
cited files changed.

`session-start.sh` comes from [helen](https://github.com/NireBryce/helen). It
runs `session-start-extra`, which has what only this repo says: the `just agent`
helper names and the note about the Bash guards.

## The git guard

The guard comes from [helen](https://github.com/NireBryce/helen), with this
repo's settings in `.helen/config.toml`. It works in two tiers, and has one
rule that applies before them.

- State-checked tier: `reset --hard`, `checkout .`, `clean -f`, a forced
  `checkout` or `switch`, `checkout` onto paths, a `restore` that writes files,
  `rm -f` and `mv -f`. The guard runs
  `git status --porcelain` in the repository the command targets. A clean tree
  passes with no message; a dirty tree is denied with the dirty paths listed and an instruction to ask
  the user.
  `checkout --ours` and `--theirs` pass on a path in conflict that the command
  names, during a rebase, merge, cherry-pick or revert.
  When the guard cannot tell which repository the command acts on (anything
  beyond plain `cd <path>` and `git [-C <path>] <subcommand> <args>`
  segments), it asks. A path held in a variable counts as known only when
  the command assigns the variable a plain path at its start, before
  anything else runs (`.agents/hooks/shell_vars.py` substitutes it in);
  any other variable leaves the repository unknown. The guard splits a
  command into words as the shell does (`.agents/hooks/git_guard.py`). Text
  that is only printed or searched, such as in `grep`, `echo` or the message
  of a commit, is no command. When something on the same line could run the
  text, such as `| bash`, the guard reads it as commands. It reads a heredoc
  that feeds a shell or an interpreter in the same way. The body of a heredoc
  for `just agent commit` or `git commit -F -`, alone on the line that opens
  it, apart from a trailing `|| exit N`, with a quoted delimiter such as
  `<<'EOF'`, is a message, and `.agents/hooks/heredoc_data.py` drops it.
- Ask tier: a force push without `--force-with-lease`, a remote branch
  deletion, `push --mirror`, `branch -D`, `filter-branch` or `filter-repo`,
  `stash drop` or `clear`, `restore` onto the worktree, `read-tree -u`,
  `worktree remove --force`, `reflog expire` or `delete`, `gc --prune=<when>`,
  `update-ref -d`, resetting an existing branch pointer, and a `reset --hard`
  that would leave commits in no branch, tag or remote branch.

The rule before the tiers denies a `git remote set-url` that does not name
its repository with a full path, as in `git -C /full/path remote set-url
origin <url>`. Git prints nothing when such a command changes the wrong
repository, and the next push then goes to another project. When the command
is only in the text of another program, such as `bash -c`, the guard asks. If
it has another reason to ask about the same call, it gives both.

The status checks run with `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE`
cleared and `core.fsmonitor` off, so the check never runs a program the
repository's config names.

## How the guards read a command

The just, workflow, secrets and impermanence guards share one reader,
`.agents/hooks/shell_calls.py`, which uses the one of the git guard. It splits
a command as the shell does: over several lines, at `;`, `&&` and `|`, inside
`$(...)`, `bash -c '...'` and a heredoc for a shell. It takes away what is in
front of a program (`timeout 5`, `env`, an assignment) and follows `cd`. A
comment, a quoted message and the target of a redirection are no command.
The just and workflow guards also follow a path in a variable, under the same
conditions as the git guard: a lowercase name, set to a plain path at the start
of the command.

## The just guard

`just` runs the nearest justfile above its working directory, and an allow
rule matches only the command text. The guard resolves which justfile each
`just` call would use and asks when:

- the justfile is not the repo's own `.justfile`;
- an option picks a justfile, directory, shell or dotenv;
- a `JUST_*` variable is set, in the environment or in front of the call;
- it cannot tell the directory, or the shell could not read the command.

The guard asks and never denies.

## The workflow guard

`workflow-guard-pretooluse.py` makes three of `AGENTS.md`'s rules checks, for
each command of a call.

- `git commit`, `merge`, `rebase`, `cherry-pick`, `revert`, `am`, and creating
  a branch with `checkout -b` or `switch -c`, in this repo's main checkout
  (not a linked worktree) ask. The user answers the ask when they have said to
  work in the shared checkout.
- A `git push` whose destination is `main` (a refspec, `--all` or `--mirror`, or
  a bare push while `main` is checked out) is denied. A deny, not an ask, because an ask does
  nothing under `--permission-mode auto`.
- `gh issue|pr|release|label|repo` commands that create or change something,
  and mutating `gh api` calls, ask when the repo they target (`-R`/`--repo`,
  a URL, the endpoint path, `GH_REPO`, or the origin of the working directory) is not
  `NireBryce/nixos-configs`. `gh pr create --base main` asks too.

## The untracked-nix guard

A flake in a git repository ignores untracked files, so a module written
minutes ago does not exist for the evaluation. The guard matches `nix eval`,
`build`, `run`, `develop`, `profile` and `flake`, `nh os|home|d`, and the
`just` recipes that evaluate (`build`, `boot`, `switch`, `check`, `update`,
`diff`, `fingerprint`, `fingerprint-home`), including with options before
the subcommand (`nix --option x y eval`) and `name=value` overrides before
the recipe (`just host=nire-cube build`). It runs `git ls-files --others` in
the repository containing the call's working directory, so it is correct
inside a worktree. It warns and never asks, because untracked files are often
intended. For the same set of files it says so once per session or subagent; a changed
set says it again.

## The secrets guards

- Command guard (`Bash`). It denies a `sops` decrypt that
  prints the whole decrypted file, `sops exec-env` and `exec-file`, and any
  command touching `/run/secrets` other than a metadata command (`ls`,
  `stat`, `test`, a plain `find`). The deny reason names the narrower form
  that answers the same question, such as `just read-sops-names` for key
  names. A search for one of those texts, or a commit message about it, passes.
- Read guard (`Read|Grep|Glob`). It denies a call whose normalized target is
  under `/run/secrets` or `/run/secrets.d`, and a Grep rooted at `/` or
  `/run`. In Claude Code, `permissions.deny` in `.agents/settings.json` has
  matching `Read(...)` rules; the hook also covers Grep and Glob.
- Output scan (`PostToolUse` and `PostToolUseFailure`; `Bash`, `Read`, `Grep`,
  `WebFetch` and `mcp__*`). It reads every string in the tool's response or
  error, and matches Tailscale, age, GitHub, Anthropic and AWS key shapes,
  private key blocks, and a value after a name from `secrets.yaml`. Reading a file that holds a fake fixture of one of those shapes
  (`tests/test_guards.py`) trips it. On a hit it tells the agent to stop,
  refer to the value by name only, and flag rotation. Ciphertext
  (`ENC[...]`) is not flagged.

See the skill `secrets-hygiene` for what to do after a leak.

## The impermanence edit guard

The guard covers `flake/modules/general-config/impermanence/` and host
hardware modules under `flake/modules/host-config/*/hardware/`. The warning
says what the code there does on boot and points at `AGENTS.md`'s Safety
section and the skill `impermanence-initrd`. For a host hardware module it
also recommends `just boot` over `just switch`.

It warns and does not ask, because most edits there are ordinary
maintenance. It matches paths, as seen from the folder that a command runs in.
A `Bash` command counts when a program that writes files (`sed -i`, `tee`,
`cp`, `mv`, `rm`, `git checkout`, ...) names one of those paths, or a
redirection writes there; a write through a variable is not seen. It also delivers the `impermanence` topic of the lessons
map; that topic names the guard in `delivered_by`, so the lesson-reminder
hook skips it.

## The choices reminder

`choices-reminder-stop.py` runs when the agent finishes a turn. If the turn
edited a file, or ran `git commit|push|merge|rebase`, `gh pr|issue create|...`,
`just switch|boot`, `just agent commit|pr|ship-land`, `ship.py open|land`,
`sed -i` or a `tee` into a file, and no assistant text in the turn contains
"Choices I made", it blocks the stop once with a reminder. The
second stop (`stop_hook_active`) passes, so it cannot loop; an agent with no
choices to list finishes again unchanged.

The hook reads the transcript the harness names in `transcript_path`, and
takes every entry after the last user message that is not a tool result.
Limits:

- It cannot tell "no choices" from "forgot the section". `AGENTS.md` says to
  omit the section when there are no choices, so a clean change costs one
  extra model turn: the block, then a second finish.
- It matches the phrase "Choices I made" and does not read what follows, so
  an empty heading passes.
- A turn that only reads, or only answers a question, passes.
- A payload or transcript it cannot parse passes silently, so a change in
  Claude Code's transcript shape turns the reminder off without a message.
  The fixtures use synthetic transcripts in the shape this hook expects.
- Not verified in a live session: that Claude Code sends `transcript_path`
  and `stop_hook_active` as described, and that a block reason reaches the
  model as a reminder. Check the first real stop after changing this hook.

To remove it, delete the `Stop` entry in `.agents/settings.json` and the
script together: the wiring test fails when a hook script on disk is not
wired.

## The remote path reminder

`remote-path-stop.py` comes from helen and runs when the agent finishes a
turn. The git guard sees only the commands that an agent runs, and not one
that a reply asks you to paste. In the wrong terminal, a `git remote set-url`
changes another repository, and git prints nothing.

When a reply in the turn has such a command with a URL and without a full
path after `-C` or `--git-dir`, the hook blocks the stop once and asks the
agent for the command with the path. The first reply is on your screen by
then, so use the command that follows it. The second stop passes, and so does
a transcript that the hook cannot read.

Claude Code does not say which hook blocked the first stop. When the choices
reminder did, this hook does not read what the agent adds after that. Look for
the path yourself before you paste such a command.

## The lesson-reminder hook

The hook reads `.agents/lessons-map.toml` from the nearest ancestor of the
edited file (or the Bash call's working directory), so a worktree uses its
own map. A topic matches an edit by its `paths` globs, or a Bash command by
its `command` regex. `remind_on` narrows a path topic to file creation, or
switches the reminder off for topics too broad to remind on.

The hook never decides whether a call runs. Most errors become one
`systemMessage` and the call goes ahead; a state-file error, or a python3
older than 3.11, produces no message.

## The edit-check hook

The hook runs three checks after a write:

- Under `wiki/`: `factcheck siblings`, filtered to that page's pair.
- A `.nix` file: `.agents/hooks/nix_shell_interp.py`, which flags
  shell-shaped `${…}` inside a Nix `''` string that cannot be working Nix
  (`${x[1]}`, `${x:-y}`, `${#x}`). A bare `${VAR}` is not flagged, because
  only evaluation can say whether it is in scope.
- A new untracked `.nix` file under `flake/modules/`: the `git add` reminder.

The edit has already happened, so the hook never blocks.

## Git hooks

The hooks in `.githooks/` run only once `core.hooksPath` points at that
directory. `just install-hooks` sets it, and the session-start hook sets it
when it is unset. The setting lives in the shared `.git/config`, so it covers
every worktree. The commit-time flow is in
[git and agent workflows](git-and-agent-workflows.md).

- `post-merge` prints the `repo-status` line after a `git pull` that brought
  something new. It never fails.
- `pre-commit` runs the [lint ratchet](glossary.md#lint-ratchet)
  (`lint.py check`) through `flake/scripts/with-nix-tools.sh`, which enters
  the dev shell when statix and deadnix are not on `PATH`. When the ratchet
  improves, `lint.py` rewrites `flake/scripts/lint-baseline.json` and the hook
  stages it. When `with-nix-tools.sh` exits 75 (no nix, or the flake inputs
  cannot be fetched), the hook runs `offline_checks.py staged` instead.
- `commit-msg` rewrites a `Co-Authored-By: Claude …` trailer that carries a
  model name or email into the canonical `Co-Authored-By: Claude`. It never
  rejects a trailer. Other agents' trailers pass through untouched. It does
  reject a message containing a kaomoji or text face (`no_faces.py
  message`): those belong in the chat transcript only (`AGENTS.md`,
  Conventions).
- `commit-msg` also appends `Co-Authored-By: Claude` to a message that has
  no `Co-Authored-By` line when `CLAUDECODE` is set, which Claude Code sets
  for every command it runs.
- `pre-push` does nothing where nix works. Where `with-nix-tools.sh`
  exits 75 it runs `offline_checks.py preflight`.

The [offline checks](glossary.md#offline-checks) have two modes:

- `staged` compiles staged `.py` files, runs `bash -n` on shell scripts and
  hooks, parses `.json` and `.toml`, runs `nix-instantiate --parse` on
  `.nix`, and runs the wiki lint without its nix-dependent `generated` check.
- `preflight` runs the preflight steps' `python3` commands, except those the
  script lists as needing nix, and names the steps left to CI.

## Where the hooks are enforced

| Harness | Hooks enforced | Evidence |
|---|---|---|
| Claude Code, including through the Claude Agent SDK (t3code) | Yes | Fires for every tool call; a hook added mid-session fires without a restart; `Monitor` fires hooks. Observed in a live t3code session with polymorph's discovery logger (its notes: polymorph's `docs/observed-t3code.md`). |
| ZCode | No (support shelved) | `_loose-ends/shelved/zcode/` holds the hook config, the canary and the observations. |
| Any other harness | No | Nothing runs the hooks. Use `guard-check` (below), an honor system. |

Two behaviours of the post-call scan to know: a background `Bash` command or
`Monitor` fires its `PostToolUse` when it is launched, not when it finishes, and
a background task's completion fires no hook. The secrets scan of command
output therefore sees a background command's launch, not its output.

[polymorph](https://github.com/NireBryce/polymorph) is the tool being built to
generate hook configs for more harnesses from `.agents/settings.json`. It is
experimental and unvetted, and none of its mappings has been shown to deny a
command in a live session, so it adds no enforcement to the table. The open
work is [polymorph issue 1](https://github.com/NireBryce/polymorph/issues/1).

## Running the guards by hand

The hook scripts run only inside Claude Code, and only on their
`Bash` tool. For any other harness, shell or tool,
`just agent guard-check -- '<command>'` (`guard_check.py` in helen's skill
`guards-without-hooks`) builds the same `PreToolUse` payload and pipes it
through every hook that
`.agents/settings.json` attaches to the `Bash` matcher, so a hook added there
is covered with no edit to the script. It executes nothing itself, and it
never hands a `settings.json` entry to a shell: an entry must be a bare
script under `.agents/hooks/` or `.claude/hooks/`, or it is refused and counts
as a hook that could not run, because the script may be run in a checkout
nobody has vetted.
Hook output is printed with control characters replaced. Its exit
status is 0 for no objection, 2 for a deny, 3 for an ask and 4 when a hook
could not run (a missing `jq` counts, because the command was then not fully
checked). It is an honor system, and it covers only the pre-call `Bash` hooks:
the output scan for secrets and the edit and read guards have no manual form.
The skill `guards-without-hooks` tells an agent when to call it.
helen has the tests of the script. `test_guards.py` checks that it can ask every
`Bash` hook of this repo.

## Static checks

All of these run inside [preflight](glossary.md#preflight). factcheck
(`just wiki-lint`) is a set of registered sub-checks, and `factcheck
check` runs them all; the repo-specific sub-checks and the generated
regions are this repo's plugins under `tools/docchecks/`.

**factcheck is experimental** (it replaced
`wiki/meta/scripts/check_docs.py`, and is young upstream). It was
adopted only after parity verification -- identical findings to the
checker it replaced, on an untouched tree and with defects injected --
but it has not yet guarded this repo through real merges, and the
tool's API will still move. Until
it has a track record here: read a finding before acting on it, treat an
unexpected one as a prompt to check the tool before the doc, and if it
misbehaves, revert or pin the `factcheck` flake input -- the checker is
upstream, and this PR is the revert for the adoption.

| Sub-check | What it compares |
|---|---|
| `imports`, `table` | A category page's "Imported by" text against the hosts that import it |
| `counts` | Host-count phrases against `hosts.nix` |
| `secrets` | The enrollment sentence against `.sops.yaml` |
| `routes` | Routed URLs against the Caddy config |
| `recipes` | `just <recipe>` mentions against the `.justfile` |
| `skills` | Skill mentions against `.agents/skills/` |
| `docrefs` | `just agent <helper>` names, skill paths, quoted section headings, moved directories, and bare counts of files, subdirectories, modules, hosts, recipes or skills |
| `links`, `anchors` | Every relative link resolves; every `#fragment` matches a heading's slug |
| `contents` | The `## Contents` block against the headings |
| `dates` | A well-formed, non-future `_Last modified:_` line |
| `siblings` | Pairs link each other, and a sibling is not older than its source |
| `generated` | Each `wiki_gen.py` region against a fresh render |
| `skill-files` | Skill frontmatter shape, and the same name and link lookups inside skills |
| `skill-form` | Each skill's `**Form:**` line: a valid value under the title, one per skill; a missing line is a REVIEW finding |
| `skill-lessons` | A skill named as a lesson's Home in the lessons index against the `§N` citations in that skill |
| `skill-raw-gh` | A skill line that runs a raw `gh` read of other accounts' text (PR comments, issue view, comments or reviews through the API, a CI log) without `just agent gh-text`, `just agent untrusted` or `just threads` |
| `rules` | Rules-file frontmatter and globs |
| `lessons` | The lessons index against `.agents/lessons-map.toml` |

The `skill-form`, `skill-lessons` and `skill-raw-gh` rows are
this repo's plugins under `tools/docchecks/`, not part of factcheck itself.

The other static checks:

- `just agent stale-cites` is a report, not a check. It runs helen's
  `doc_drift.py`, which ranks the docs that cite files changed after the doc's
  `_Last modified:` date, and weights a file that many docs cite less. `just
  repo-status` names the first ones. It would flag many pages as a lint check,
  so it is read on demand (`boyscouting-skills` runs it).
- `modules.py` (`just modules`) reports untracked `.nix` files, option declarations outside a
  `*-options.nix` file, and drift
  between the module graph wiki-lint reads from the files and the evaluated
  `moduleGraph`.
- `lint.py` (`just lint`) is the lint ratchet: statix, deadnix and an
  oversized-file check, compared against `flake/scripts/lint-baseline.json`.
  A commit may lower a count and never raise it.
- `check_trailers.py` fails when a commit in a range carries a Claude
  `Co-Authored-By` trailer other than the canonical one. CI runs it over a
  PR's own commits (`HEAD^1..HEAD^2` of the merge ref), so it catches clones
  that never installed the commit-msg hook.
- `checks.nix` defines the flake checks `just check` evaluates with `nix
  flake check --all-systems --no-build`: every host's toplevel (NixOS and
  darwin), every Home Manager home, `module-orphans`, `module-class-contents`, and unit
  checks of the `flake.lib` helpers. All of them fail at evaluation, which
  `--no-build` still performs: the two library checks are set to `"eval"`
  ([adding a module](adding-a-module.md), Step 5).

## Tests for the guards

A checker is tested against a case it should catch, in the same commit that
adds it ([lesson 1](../../wiki/agent-lessons-learned/1-success-is-not-tested.md)).
The lessons-map `scripts` topic reminds an agent of this when it creates a
script. `flake/scripts/tests/test_guards.py` (`just guards-test`, in
preflight and CI) holds the fixtures for the hooks:

- each hook driven with synthetic JSON input, against throwaway git
  repositories where the verdict depends on git state;
- each hook again with `jq` off `PATH`, which must warn rather than allow;
- `.githooks/commit-msg` against a temporary message file, and `bash -n`
  over every hook;
- wiring: every hook script on disk is executable and named in
  `.agents/settings.json`, and every hook the settings name exists.

A guard's path patterns and its fixtures change together. When an existing
check fires on new work, fix the check's model before reaching for its
escape flag ([lesson 23](../../wiki/agent-lessons-learned/23-fix-the-checks-model.md)).
A new wiki check is registered with `@check` and gets a fixture test that
fails without it.

## `permissions.allow` and wildcard rules

`permissions.allow` in `.agents/settings.json` pre-approves a short list of
read-only commands. Only commands with a closed argument surface may join it:

- An exact recipe (`Bash(just wiki-lint)`) qualifies.
- A wildcard rule (`Bash(just threads *)`) qualifies only when the recipe is
  marked `[positional-arguments]`, so its arguments reach the script
  unparsed and never pass through the recipe's shell line. A `just agent`
  recipe qualifies through the agent module's `set positional-arguments`
  (`Bash(just agent gh-text *)`), and its script has to refuse an argument
  that could reach beyond what the recipe reads: `gh-text` accepts only a
  numeric PR or issue number, for that reason. A script with an open
  argument such as `--repo DIR` gets an exact rule instead
  (`Bash(just agent stale-cites)`).
- A rule for `nix` itself never qualifies, because its flags and `--expr`
  reach far beyond evaluating this flake. `just fingerprint` is the
  pre-approved way to get a `drvPath`.

`test_guards.py` enforces this (skipped where `just` is not on `PATH`). It
fails on any `Bash(nix …)` rule, on a wildcard outside the
`Bash(just <recipe> *)` form, and on a wildcard recipe that `just --show`
does not mark `[positional-arguments]`. Claude Code allows read-only git
forms itself, and a hook's deny outranks an allow rule.

## Sources

- `.agents/settings.json`, `.agents/lessons-map.toml`
- `.agents/hooks/` scripts named in the table; `.agents/hooks/lessons_map.py`,
  `.agents/hooks/nix_shell_interp.py`
- `.githooks/pre-commit`, `.githooks/commit-msg`, `.githooks/pre-push`
- `.agents/rules/agent-config.md`, `.agents/rules/scripts.md`
- `.agents/skills/secrets-hygiene/SKILL.md`
- `flake/scripts/tests/test_guards.py`, `flake/scripts/offline_checks.py`,
  `flake/scripts/with-nix-tools.sh`, `flake/scripts/modules.py`,
  `flake/scripts/lint.py`
- `.agents/checks/`, which helen writes (`[checks]` in `.helen/config.toml`)
- `tools/docchecks/` (this repo's factcheck plugins),
  `wiki/meta/scripts/wiki_gen.py`, the factcheck flake input
- `flake/modules/checks.nix`, `.justfile`, `.github/workflows/check.yml`
- [agent-lessons-learned.md](../../wiki/agent-lessons-learned.md)
