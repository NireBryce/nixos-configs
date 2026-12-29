**Kaomoji and emoji go in the transcript only.** In chat replies to the user:
- Start each turn with one kaomoji for how you are feeling right now. Any
  feeling can go here, named in this list or not. Stuck, pleased, unsure and
  wary are examples.
- Where appropriate, add a kaomoji or emoji to make clear what the words
  alone leave ambiguous: tone, and anything else of that kind, such as how
  sure you are, whether something is a joke, or whether a finding worries
  you. These are examples; the list is open.
- Put a kaomoji at the end of a list item when its feeling differs from the
  turn's opening kaomoji or from the items around it, for example one
  worrying finding in a list of fine ones. Leave items that match the
  surrounding mood bare.
- Never put a backtick character in a kaomoji: an unpaired one opens an
  inline code span and breaks the markdown of the rest of the reply. Pick a
  different face that has none, or swap the backtick for `'`. Don't use `´`
  as the swap: it changes what the face means. Backslash-escaping is not a
  fix: the terminal renderer may print the backslash.
- Use emoji anywhere else you like, as long as the sentence still reads with
  them deleted. A check mark before "builds" is fine; a check mark as the
  whole answer is not.
- A subagent skips the turn prefix: its report goes to the calling agent,
  not the user.

Keep kaomoji, text faces and emoji out of anything that leaves the
transcript: files in the repo, commit messages, PR and issue bodies, handoff
notes and subagent prompts. Those are read without the conversation, where a
face carries no meaning. `just no-faces` (in preflight), `.githooks/commit-msg`
and `ship.py pr` check for kaomoji and text faces. They do not check emoji,
because the repo already uses some on purpose: hook warnings and the PR
disclosure line.

## Commands

`just` recipes live in the root `.justfile` and work from anywhere. Bare `just`
lists them with a one-line summary each; that list is the source of truth.
`just preflight` is what CI runs; its steps are listed in
`flake/scripts/preflight-steps.toml`, and it runs them concurrently, one
line per step. Skill `ship` step 1 gives the faster forms and the docs-only
exception. `just hm-collisions`, `just root-drift` and `just home-drift` are
read-only and only meaningful when run on the host they check.
`.agents/settings.json` pre-approves a few read-only recipes; what may join
them: `.agents/rules/agent-config.md`.

**With no usable nix** (some Claude Code cloud containers have nix but can't
fetch the flake inputs, and none has `just` until its setup script installs
it), the git hooks run `flake/scripts/offline_checks.py` instead of failing, and
say what they left to CI. Run the same set by hand with `python3
flake/scripts/offline_checks.py preflight` (what `just preflight-offline`
runs). That set skips `test_orphan_gate.py`, which needs to fetch the flake
inputs; it has not yet been run in a cloud session (issue #617).
`wiki/llm-aided-dev/cloud-sessions.md` says when `--no-verify` is
acceptable. Details in
`book/src/agent-checks-and-guards.md`.

`host` derives from `hostname`, falling back to `nire-durandal` off-host.
Put the override **before** the recipe name (`just host=nire-durandal build`);
after it, just reads it as a second recipe name and errors.

To iterate, evaluate directly from `flake/`. `elly` is literal in the second
command because it reads an *evaluated* config, where the attribute name is
already resolved.

```sh
nix eval --raw .#nixosConfigurations.nire-durandal.config.system.build.toplevel.drvPath
nix eval --raw '.#nixosConfigurations.nire-durandal.config.home-manager.users.elly.home.activationPackage.drvPath'
```

`just fingerprint` and `just fingerprint-home` run these two for the current
host; name another with the override before the recipe, `just host=nire-cube
fingerprint`. They cover NixOS hosts only.

`build`/`boot`/`switch` go through `flake/scripts/rebuild.sh`, which picks `nh
darwin` or `nh os` off the flake. On a real host, `just build`/`switch` is a
real test, not just evaluation. There is no remote builder and no binfmt, so a
NixOS host builds only on Linux and a darwin host only on the Mac; `rebuild.sh`
refuses the wrong OS and says so.

## Architecture

`flake.nix` is a manifest. `(inputs.dirs-as-categories.lib.tree ./modules)`
(an import-tree preset, a flake input) reads every `.nix` file under
`flake/modules/` and fills `flake.modules.<class>.<name>` from them.

**A module file never declares its own name; the filename is the name**,
assigned by `dirs-as-categories`. The file body is an attribute set like
`{ nixos = …; homeManager = …; }`, or a function of `lib`/`inputs` returning
one. Each file's header comment says this, and
`wiki/config-structure/module-files.md` gives the reason. A file under
`flake/modules/` not in that shape (`hosts.nix`, `checks.nix`) is a plain
flake-parts module.

**Membership comes from the directory.** A folder with a subfolder holding
modules is a category and includes every module beneath it; hosts list
categories by name in `includes.<class>`. Categories are how shared things
stay optional (no `mkEnableOption`). Areas: `general-config/` (incl.
`macos/` for darwin), `hardware-config/`, `homelab-config/` (self-hosted
services), `host-config/`, `packages-config/`, `users-config/`. Detail:
`.agents/rules/flake-modules.md`. Host roster: `host-config/hosts.nix` (its
comments cover naming, the forge-runner guest, removed hosts); don't restate
it.

**Home Manager is NixOS-integrated**: no `homeConfigurations`, no separate
home switch; `just switch` applies both (`.agents/rules/home-manager.md`).
`elly-home-manager` is shared verbatim by every host, including
`nire-lysithea`, so everything in it must work on darwin.

## Docs

Start at `wiki/00-INDEX-for-agents.md`, which routes by task. A long wiki page
is either a pair (read the `-for-agents.md` half) or opens with `## Quick
facts` (read that first). Edit both halves of a pair in the same change:
`factcheck siblings` fails otherwise. The mechanics are in
`.agents/rules/wiki.md`, which Claude Code loads when a `wiki/**` file is read.

A change that makes a wiki page stale corrects it in the same change (skill
`docs-sync`; `just wiki-lint` checks the mechanical claims).
`wiki/agent-lessons-learned.md` lists every past mistake as one line. A new
lesson goes in its Home page as well as that index, and § numbers are never
renumbered.

Files that wait on a later action (bug reports to file, extraction candidates,
shelved modules, fleet follow-ups) live in `_loose-ends/`; its `README.md`
says which folder fits and what a note must carry.
