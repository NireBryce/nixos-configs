# Skills index

_Last modified: 2026-11-03_

Every skill in `.agents/skills/`, with what it does and when it fires. The
table is generated from each skill's frontmatter, so it cannot disagree with
the skills themselves. The task-to-skill routing for common mistakes is in
[traps-and-skills.md](traps-and-skills.md).

## Contents

- [Quick facts](#quick-facts)
- [How skills are found](#how-skills-are-found)
- [Naming](#naming)
- [Adding or changing a skill](#adding-or-changing-a-skill)

## Quick facts

<!-- generated:skills-index -- from the frontmatter of each .agents/skills/*/SKILL.md, by `just wiki-gen`; change the source, not this table -->

| Skill | Does | Use when |
|---|---|---|
| [`agent-scripts`](../../.agents/skills/agent-scripts/SKILL.md) | Finds command patterns agents keep re-typing and turns them into scripts behind `just agent`. | Periodic sweep for recurring commands, or mid-task when you're assembling the same pipeline again or writing a command too long to read in a permission prompt. |
| [`book-fact-check`](../../.agents/skills/book-fact-check/SKILL.md) | Fact-checks the mdBook chapters against the repo with read-only agents, applies the verified corrections, and rebuilds the book. | Asked to fact-check, lint or proofread the book, or after code or docs that the book describes change. |
| [`boyscouting`](../../.agents/skills/boyscouting/SKILL.md) | Fixes small, local problems in files you are already editing, as part of the main task. | Noticing a stale comment, dead import, unused variable or similar small flaw in a file you are changing for another reason. |
| [`boyscouting-all`](../../.agents/skills/boyscouting-all/SKILL.md) | Sweeps a whole repository for small, local cleanups and lands them as one scoped change. | Asked to boyscout the repo or to clean up the small stuff everywhere, as a task of its own and not as a fix noticed during other work. |
| [`boyscouting-skills`](../../.agents/skills/boyscouting-skills/SKILL.md) | Sweeps the skill files for conformance problems and procedure-conversion targets, and lands the fixes as one scoped change. | Asked to boyscout, audit or conform the skills, to add Form lines, or to convert skills to procedure form. |
| [`cod-completions`](../../.agents/skills/cod-completions/SKILL.md) | Adds ble.sh menu descriptions to cod's completions and keeps the curated description table current. | Candidates for a command show no descriptions in the ble.sh menu, adding a command to cod's coverage, or changing the cod-desc table. |
| [`comment-wrap`](../../.agents/skills/comment-wrap/SKILL.md) | Finds over-long comment blocks in the modules and re-flows them with the repo's checker and fixer. | A comment block runs past the column, a comment insert broke an existing wrap, or asked to re-wrap, reflow or sweep comment widths. |
| [`docs-audit-all`](../../.agents/skills/docs-audit-all/SKILL.md) | Audits every doc, rule file and skill of a repository against its code, with parallel agents that each own separate files. | Asked to audit the docs, or to find stale or wrong docs everywhere, as a pass over the whole repository. |
| [`docs-sync`](../../.agents/skills/docs-sync/SKILL.md) | Checks whether a change left a doc, a wiki page, a skill or agent instructions stale, and fixes them in the same change. | At the end of any change to behavior, a name, a command, an option, an error message, a path or the file layout, before committing it, or when asked to sync the wiki or the docs with the code. |
| [`explain-tricky-code`](../../.agents/skills/explain-tricky-code/SKILL.md) | Writes comments for a module or function whose design isn't obvious, covering what it does, why it's shaped that way, and what breaks if it changes. | Asked to explain code like a talk, make comments clearer for newcomers, or redo a comment rewrite that is still confusing. |
| [`extract-agent-tooling`](../../.agents/skills/extract-agent-tooling/SKILL.md) | Records a skill, lesson, wiki convention, script or hook as an extraction candidate when its mechanism would work in any agent-run repo. | Writing or changing a skill, lesson, wiki convention, AGENTS.md section, checker script or hook whose mechanism isn't specific to this repo. |
| [`extract-agent-tooling-all`](../../.agents/skills/extract-agent-tooling-all/SKILL.md) | Sweeps the repo for skills, lessons, conventions, scripts and hooks that would work in any agent-run repo, and updates the extraction candidates folder. | Asked what here is worth extracting, what would work in other repos, or to refresh the agent-orchestration extraction candidates. |
| [`extract-nix-tooling`](../../.agents/skills/extract-nix-tooling/SKILL.md) | Records a Nix pattern or trap as an extraction candidate when it would work in any flake config. | Writing or changing a module, flake script, or Nix-related skill or lesson whose pattern isn't specific to this repo. |
| [`extract-nix-tooling-all`](../../.agents/skills/extract-nix-tooling-all/SKILL.md) | Sweeps the repo for Nix patterns, scripts and traps that would work in any flake, and updates the extraction candidates folder. | Asked what Nix patterns here are reusable, or to refresh the Nix extraction candidates. |
| [`fact-hygiene`](../../.agents/skills/fact-hygiene/SKILL.md) | Keeps facts, dated status, cross-references and copied values from going stale when you write them. | Writing a claim about an external system or live state, a status as of a date, a comment stating something about other code as current fact, or a count, version or config value copied from another file. |
| [`git-archaeology`](../../.agents/skills/git-archaeology/SKILL.md) | Finds the commit that added, changed or removed something, even when the file has since been renamed or moved. | Asked when or why something changed or was removed, checking a date or commit a comment cites, git log on a file's current path comes back empty, or about to conclude no commit ever touched something. |
| [`guards-without-hooks`](../../.agents/skills/guards-without-hooks/SKILL.md) | Asks the repository's guard hooks about a shell command by hand, for a program that does not run the hooks itself. | Working in a program other than Claude Code, or with a shell tool other than Bash, in a repository that has guard hooks. Also when a skill needs bash-guards and you are not sure that the hooks run. |
| [`handling-contributions`](../../.agents/skills/handling-contributions/SKILL.md) | Reviews a pull request from somebody else, adds the maintainer's own fixes on top of it, and merges it so that the contributor stays the author of their commits. | Somebody else opened a pull request, a PR comes from a fork, or the user asks to review, fix up or merge a contributor's PR, to check it for anything malicious, or to give a contributor credit. |
| [`handoff`](../../.agents/skills/handoff/SKILL.md) | Hands work to a fresh session by committing it to a branch and opening a pull request whose body is the handoff note. | Asked for a handoff, to end or wrap up the session, or to continue in a fresh session, or after a task finishes and the next one is unrelated. Also when asked to continue from a handoff. |
| [`home-manager-dotfiles`](../../.agents/skills/home-manager-dotfiles/SKILL.md) | Edits Home Manager shell and dotfile modules and reads a generated dotfile back correctly. | Editing zsh, bash or starship rc content, home.file or home.sessionPath, or a generated dotfile looks wrong or empty. |
| [`impermanence-initrd`](../../.agents/skills/impermanence-initrd/SKILL.md) | Edits impermanence and initrd config and reads real disk and mount state on a host that wipes /root on boot. | Touching boot.initrd options or impermanence config, or before trusting lsblk, findmnt or /etc output on a host that wipes /root on boot. |
| [`investigate-bug`](../../.agents/skills/investigate-bug/SKILL.md) | Takes a reported bug from a search for an existing record, through a real reproduction, to a failing test and a fix. | Someone reports a bug, an error, a crash or output that looks wrong, before reproducing or diagnosing it. |
| [`keybinding-cheatsheet`](../../.agents/skills/keybinding-cheatsheet/SKILL.md) | Generates a normalized keybinding cheat sheet for a tool, and shows how to teach the generator a new input format. | Asked what a chord does in kitty, zsh, or bash with ble.sh, or to merge upstream keybinding defaults with this repo's overrides. |
| [`low-side-secrets`](../../.agents/skills/low-side-secrets/SKILL.md) | Adds and maintains a sops file keyed to a personal SSH key, for secrets that don't need activation-time decryption. | Adding a secrets file for an ad hoc secret whose recipient is a personal SSH key (via ssh-to-age). Not the main secrets.yaml. |
| [`maintenance-schedule`](../../.agents/skills/maintenance-schedule/SKILL.md) | Keeps a page that lists the tokens, keys and certificates which expire or need rotation, with how to renew each one. | Asked what is due or what expires soon, or a change adds, renews or removes a token, a key, a certificate or a password that somebody has to renew. |
| [`new-flake-input`](../../.agents/skills/new-flake-input/SKILL.md) | Adds or bumps an external flake input, locks only that input, and proves that a check it provides really runs. | Adding an entry to a flake's inputs, using another flake's package or check, or updating one input to a newer revision. |
| [`new-flake-module`](../../.agents/skills/new-flake-module/SKILL.md) | Creates, renames and wires a module in the flake modules tree. | Adding, renaming or moving a .nix file under the flake modules tree, making or removing a category, or a module that doesn't seem to apply. |
| [`new-homelab-service`](../../.agents/skills/new-homelab-service/SKILL.md) | Adds a self-hosted network service to a host and verifies it works after the first switch. | Adding a service that listens on a port and is reached from another machine, before creating its category. |
| [`new-host-config`](../../.agents/skills/new-host-config/SKILL.md) | Adds a new host to the repo. | Adding a machine, or a host entry point, host module directory or hosts.nix line. |
| [`new-package`](../../.agents/skills/new-package/SKILL.md) | Adds a package to the user environment and verifies it on the target host. | Adding a package to the Home Manager package set, before writing the module. |
| [`new-skill`](../../.agents/skills/new-skill/SKILL.md) | Writes a new SKILL.md, or fixes the frontmatter of an existing skill. | Add a skill, write a SKILL.md, make a skill trigger more reliably, fix a skill that never loads, rename a skill, or edit a description or when_to_use line. |
| [`new-tailscale-service`](../../.agents/skills/new-tailscale-service/SKILL.md) | Gives a homelab service its own Tailscale Services hostname, with Caddy terminating TLS. | A homelab web service needs its own tailnet hostname, or is being moved off a path prefix under the host's shared name. |
| [`new-wiki-page`](../../.agents/skills/new-wiki-page/SKILL.md) | Creates a wiki page in the right place, in the wiki's own form, and links it from where readers will look. | Creating any new page in a repository's wiki or docs folder, such as a topic page, a how-to, a runbook or an index. |
| [`package-platform-support`](../../.agents/skills/package-platform-support/SKILL.md) | Checks whether nixpkgs builds a package on darwin and whether Homebrew already installs it, for adding or platform-gating a package. | Before adding a package module, adding an isDarwin or platform guard, or deciding whether a cask duplicates a nixpkgs package. |
| [`plain-prose`](../../.agents/skills/plain-prose/SKILL.md) | Rewrites sentences in docs, skills, comments and messages so that a reader understands them on the first read, without changing what they say. | Having written or rewritten a doc, a wiki page, a skill, an issue or a pull request body, before committing or sending it. Also when asked to make text plainer, or to lint prose that is mannered, indirect, unclear or sounds like an LLM. |
| [`planted-defects`](../../.agents/skills/planted-defects/SKILL.md) | Tests a checker by planting one known defect for each of its checks in a throwaway copy of the repository. | Changing, refactoring or updating a linter or checker whose run on the real tree reports nothing, comparing the output of two versions of a checker, or asked whether a check still catches anything. |
| [`plasma-manager`](../../.agents/skills/plasma-manager/SKILL.md) | Changes, removes or captures plasma-manager declarations so the KDE rc files on the host end up as intended. | Editing plasma-tenacity.nix, undoing a Plasma setting declared in Nix, adding a mouse or touchpad entry, or a KDE setting that comes back or vanishes after a switch. |
| [`propose-issue`](../../.agents/skills/propose-issue/SKILL.md) | Proposes a GitHub issue for a real bug that you found in a repository while working on something else. | Noticing a defect outside the current task, such as a command in a doc that fails, a check that misfires, a missing test, or a claim the code contradicts. |
| [`repo-status`](../../.agents/skills/repo-status/SKILL.md) | Lists what a repository is waiting for, such as newer files in helen, dates that have passed, pull requests that stay open, and docs whose code changed. | Asked what is outstanding, due, overdue or out of date in a repository, or for its status. Also when the line repo-status at the start of a session says that something is due, and when setting up that reminder. |
| [`review`](../../.agents/skills/review/SKILL.md) | Reviews a change using this repo's own checks and known traps. | Reviewing a PR, branch or commit, or before saying your own change is done. |
| [`secrets-hygiene`](../../.agents/skills/secrets-hygiene/SKILL.md) | Keeps sops-managed secret values out of the conversation, and covers what to do when one leaks. | Running any sops command, reading /run/secrets, asking which secrets exist, running env, printenv or journalctl near a unit that takes a secret, or a secret value showing up in output. |
| [`security-release`](../../.agents/skills/security-release/SKILL.md) | Suggests a release after a security fix, so that the people and repositories that use the code can get it, and makes the release when the user agrees. | You fixed a security issue, or a security fix landed, such as in a guard, a permission, a workflow or a vulnerable dependency, and it is not released yet. Also when asked for a security release or a point release. |
| [`ship`](../../.agents/skills/ship/SKILL.md) | Lands work through a branch, a pull request, one question to the user, the merge, and deleting the branch. | A bare push, ship it, land this, merge this, ship and land or ship it and land, also with a review, or any ask to get changes onto the branch that work lands on. Never push to that branch directly. |
| [`sort-portals`](../../.agents/skills/sort-portals/SKILL.md) | Sorts the rules of an AGENTS.md into portals that helen shares and portals of the repository, and decides which text to keep when the two differ. | helen.py prints a finding that starts with REVIEW, or a repository starts to compile its AGENTS.md from portals. Also when asked which of two versions of a rule is right, the repository's or helen's. |
| [`suggest-features`](../../.agents/skills/suggest-features/SKILL.md) | Suggests features for the tools that a task used, when a missing one cost the agent steps that every later session repeats. | At the end of a task in which a tool, a script, a check or a skill made you write a workaround, copy logic, or repeat a step by hand. Also when asked which features you would request. |
| [`task-report`](../../.agents/skills/task-report/SKILL.md) | Writes a report for evidence that has to outlive one chat turn, and deletes it once the task it belongs to is done. | A task gave results that are too long for the pull request body, such as an experiment table or an audit, or a finished task left a report behind. |
| [`triage-flagged-secrets`](../../.agents/skills/triage-flagged-secrets/SKILL.md) | Decides whether a secret flagged by the guard hooks is a fresh leak or one already confirmed dead in old git history. | The secrets guard hook flags a Tailscale auth key, age key or private key block in tool output, before calling it a fresh leak. |
| [`trim-docs`](../../.agents/skills/trim-docs/SKILL.md) | Tightens docs, skills and agent instructions without losing a fact that matters or breaking what checks and links rely on. | Asked to tighten, trim, shorten, lint or make more concise a README, a wiki, a skill or AGENTS.md. |
| [`trim-history`](../../.agents/skills/trim-history/SKILL.md) | Compresses a .nix module's bottom-of-file history section to the facts the module body doesn't already state, and shows the result side by side before landing. | Asked to compress, trim or shrink the history section at the bottom of a .nix module. |
| [`use-a-worktree`](../../.agents/skills/use-a-worktree/SKILL.md) | Sets up an isolated git worktree so work does not happen in a checkout another session may share. | Before any task that will branch, commit, merge or check out, at the first git command that moves a branch or changes what is checked out. |
| [`wiki-concepts`](../../.agents/skills/wiki-concepts/SKILL.md) | Records new concepts on a page of recent concepts, moves old ones into a glossary, and has a small model check the entries when the user agrees to it. | A change introduces a new term, convention or mechanism, a check reports a problem with the concept pages, or asked whether the concept pages or the glossary are still right or complete. |
| [`wiki-fact-check`](../../.agents/skills/wiki-fact-check/SKILL.md) | Checks the claims in a chosen set of docs against the code with parallel read-only agents, then verifies and applies the corrections. | Asked to fact-check or verify some wiki pages, a section of the docs, or a set of pages against the repository. |
| [`wiki-history-sweep`](../../.agents/skills/wiki-history-sweep/SKILL.md) | Moves the story of a solved problem off a wiki page into a history page beside it, and finds the pages that need it. | A wiki page carries the story of a problem that is fully solved, a replaced design or a finished checklist, or asked to sweep the wiki for history. |

<!-- /generated -->

## How skills are found

A session lists every skill by name, `description` and `when_to_use`, and
loads a skill's body only when the task matches. The listing is the only
thing the model has when it decides, so a trigger that is missing from a
skill's frontmatter is a skill that does not fire. Everything else in a
`SKILL.md` costs nothing until the skill loads.

The directory is flat on purpose. Skill discovery expects
`.agents/skills/<name>/SKILL.md` directly under the skills directory
(`.claude/skills` is a symlink to it), and the `skill-files` check, the
`skill` field in `.agents/lessons-map.toml` and the cross-references between
skills all use that path. Category folders and a routing skill that points to
the others have not been tried (2026-11-03): a folder level risks hiding
skills from discovery, and a routing skill adds a loading step before the
real skill, with a second trigger that can be missed. Prefixes group skills
instead.

## Naming

- `new-*` adds a thing to the repo: a module, package, host, service, flake
  input, wiki page or skill.
- `extract-*` records, or sweeps for, patterns that would work in other
  repos. A `-all` suffix means the repo-wide sweep of a single-purpose skill
  (`boyscouting` and `boyscouting-all`; `extract-nix-tooling` and
  `extract-nix-tooling-all`).
- `wiki-*`, `trim-*`, `docs-audit-all` and `book-fact-check` work on
  documentation.
- Names without a shared prefix are single-purpose workflows (`ship`,
  `review`, `use-a-worktree`).

## Adding or changing a skill

Follow `new-skill`. After adding a skill or editing a `description` or
`when_to_use`, regenerate the table:

```sh
just wiki-gen
```

`just wiki-lint` fails with a `STALE GENERATED` finding while the table is
out of date.
