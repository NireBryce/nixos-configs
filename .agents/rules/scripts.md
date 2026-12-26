---
paths:
  - "**/*.sh"
  - "**/*.py"
  - "**/*.just"
  - ".justfile"
---

# Scripts and recipes here

The rules that hold in any repo are in `helen/scripts.md` beside this file.

- Python goes in a real `.py` in `flake/scripts/`, never inside a bash script
  (`modules.py` is the precedent). A bash-wrapping-Nix-wrapping-Python checker
  here shipped both bugs the shape invites.
- **Default to bash, or ideally Python.** Suggest another language (`awk`,
  `nu`, a Nix expression) only when it is a clear win, in one sentence, and
  let the user decide: each one adds a toolchain every host must build and
  isn't covered by `just short-names`, `ruff` or the tests. Skip the
  suggestion for a few-line script or one that extends an existing file.
- `.agents/scripts/` (behind `just agent`) is the exception: agent-written
  scripts for recurring lookups, any language. Adding one: skill
  `agent-scripts`.
- **A script's entry point is a `just` recipe**, not a path typed by hand: a
  one-line recipe in `.justfile` for `flake/scripts/`, or in
  `.agents/scripts/agent.just` for agent scripts. The recipe is what shows
  up in bare `just` and in permission prompts. The recipe only points at the
  script; logic stays in the script. If a recipe needs real logic, ask the
  user when you propose the script.
- **A new checker is run on the real repo before it is wired into lint, and what
  it flags is counted** (§1, §57). A handful of real findings: fix them
  and make the check a hard failure. A few dozen: a REVIEW finding or a ranked
  report. Most of the tree: its model is wrong (§23), so change what it
  counts. Put the count in the PR body.
- `flake/scripts/tests/test_git_config_isolation.py` (in preflight) fails a test
  file that commits in a temp repo without ignoring the user's git config. The
  user's config signs commits through an SSH agent, so the commit would wait on
  an approval prompt. `-c commit.gpgsign=false` is enough too.
- A step in `flake/scripts/preflight-steps.toml` must use literal paths, not
  `{{scripts}}`: `.agents/scripts/preflight-brief.py` runs each step's `run`
  verbatim, without substitutions. A recipe a step calls (`just <recipe>`) may
  use only the variables in `SUBS` in `flake/scripts/preflight_steps.py`, plus
  `*args`/`+args` parameters, which expand to nothing: the offline preflight
  substitutes nothing else. `just preflight-mirror-test` fails on either.
- `just preflight` (`preflight-brief.py`) runs the steps concurrently. A
  step that writes into the repo tree (as `just lint` rewrites its baseline
  while `just check` hashes `flake/`) gets `serial_last = true` in the steps
  file, so it runs after the rest; the script's header says how the other
  steps were shown not to write. A step that evaluates the flake gets
  `group = "nix"`, which `PREFLIGHT_NIX_JOBS` limits.
- **No one-character names** also covers import aliases. `just short-names` (in
  preflight) fails a Python file that gains one; `just short-names list <file>`
  shows where. Files not yet cleaned are in
  `flake/scripts/short-names-baseline.json`, whose counts
  may only fall: after cleaning one, `just short-names update`. When renaming,
  edit by syntax tree rather than text (`just agent rename-names`), then run
  `ruff check` (F821 is in the pinned set) and the file's tests, and grep for callers passing
  the old parameter name as a keyword (`rename-names callers` does; §54).
- **Python style the repo lints for** (`flake/scripts/py_style.py`
  checks these with ruff in preflight and CI; run it with `just py-style`).
  The rule list is the root `ruff.toml` (F401, F541, F821, F841, E702, E731),
  which `py_style.py` passes with `--config`; bare `ruff check` reads the same
  file and matches the preflight:
  - one statement per line: no `a; b`, no `if x: return` on one line (E702);
  - `def` for a named function, never `name = lambda ...` (E731); an inline
    `key=lambda item: ...` is fine;
  - no unused imports (F401), undefined names (F821), unused locals (F841) or unused loop variables
    (B007: name it `_` or iterate `.values()`; the check does not run B007);
  - an f-string has a placeholder, otherwise it is a plain string (F541);
  - no trailing whitespace in `.nix` and `.py` files (`.editorconfig`;
    `py_style.py` checks it too).
