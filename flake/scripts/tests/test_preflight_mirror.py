#!/usr/bin/env python3
"""Fail when .github/workflows/check.yml stops running `just preflight`
itself, or starts running checks of its own beside it.

History, since the name no longer says it: until 2026-09-29 check.yml
listed preflight's steps a second time, by hand, and this script diffed
the two lists (a step on one side only was a failure an agent learned
about from a red PR). CI now runs `just preflight`, so there is one list
and nothing to diff. What can still go wrong is the copy growing back --
someone adds a check as a CI step instead of a preflight step, and the
agent's preflight is again testing a different checklist than the one
gating the PR. So this holds four things:

1. check.yml has a `run:` that invokes `just preflight`.
2. Every check a check.yml `run:` names (a .py/.sh script, or `nix flake
   check`) is either run by preflight too or listed in CI_ONLY below with
   its reason -- a new CI-only check has to be a deliberate edit here.
3. preflight names no undefined recipe, and still runs the anchor checks
   (a floor: the same check vanishing from preflight passes (1) and (2)).

4. No preflight command line reaches a shell with `{{...}}` still in it
   through either reader that skips just's substitution (unsubstituted()).

How checks are identified: preflight is expanded (a `just <recipe>` line
pulls in that recipe's command lines, with {{scripts}}/{{flake}}/
{{user}} substituted), then each command line is reduced to the scripts
it runs, normalized to repo-relative paths so `cd flake && python3
scripts/lint.py check` and `flake/scripts/lint.py` land on the same key.
Setup steps (checkout, the nix installer, the sops warmup's `nix eval`)
extract no key. Step `name:` lines and comments are ignored.

Pure stdlib; runs via `just preflight-mirror-test`, part of `just
preflight` (and so of CI).
"""
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "flake" / "scripts"))
from preflight_steps import (  # noqa: E402,F401
    HEADER, SUBS, expand, expand_steps, load, recipe_body)
JUSTFILE = REPO / ".justfile"
WORKFLOW = REPO / ".github" / "workflows" / "check.yml"

PLACEHOLDER = re.compile(r"\{\{.*?\}\}")


def runs_the_engine(justfile):
    """True when the `preflight` recipe runs preflight-brief.py, the script
    that reads flake/scripts/preflight-steps.toml. A recipe that does not
    leaves the steps file unread, and CI would run whatever the recipe
    lists instead."""
    return any("preflight-brief.py" in line
               for line in recipe_body("preflight", justfile))


def unsubstituted(step_runs, justfile):
    """[(who runs it, line)] for every preflight command line that would
    reach a shell with `{{...}}` still in it. `step_runs` is the `run` of
    each step in the steps file; `justfile` is .justfile's lines. Two
    readers of the steps do not substitute:

    - preflight-brief.py runs each step's `run` verbatim: any `{{...}}`
      there fails, as a `{{scripts}}` step did on 2026-09-29.
    - offline_checks.py (the pre-push hook where nix cannot run) runs the
      lines expand_steps() produces, which substitutes only SUBS and empty
      `*args`; any other variable reaches the script as literal text, as
      `{{args}}` did until 2026-12-07.
    """
    problems = []
    for run in step_runs:
        if PLACEHOLDER.search(run):
            problems.append(("preflight-brief.py (verbatim)", run))
    steps = [{"run": run} for run in step_runs]
    for line in expand_steps(steps, justfile):
        if PLACEHOLDER.search(line):
            problems.append(("offline_checks.py (via expand)", line))
    return problems


# Checks check.yml may run that preflight does not, each with its reason.
CI_ONLY = {
    # Needs the PR's commit range, which only the pull_request event has;
    # helen has its tests, and `.helen/helen.py check` compares the copy.
    ".agents/checks/check_trailers.py",
}


def keys_of(line):
    """The check-identity of one command line: every .py/.sh script it
    runs (as a repo-relative path -- `cd flake` makes `scripts/lint.py`
    and `flake/scripts/lint.py` the same file) plus a bare `nix flake
    check`."""
    keys = set()
    for match in re.finditer(r"[A-Za-z0-9_./-]+\.(?:py|sh)\b", line):
        script_path = match.group(0)
        keys.add("flake/" + script_path if script_path.startswith("scripts/") else script_path)
    if re.search(r"\bnix flake check\b", line):
        keys.add("nix flake check")
    return keys


def ci_run_lines(lines):
    """The command text of every `run:` in the workflow -- step `name:`
    lines deliberately cite script and recipe names in prose (e.g. the
    keybinding step is named after the file it runs) and must not count as
    checks, so only run values are returned: inline scalars directly, block
    scalars as their more-indented continuation lines."""
    out, block_indent = [], None
    for line in lines:
        if block_indent is not None:
            if not line.strip():
                continue
            if ((len(line) - len(line.lstrip())) > block_indent
                    and not line.lstrip().startswith("#")):
                out.append(line.strip())
            else:
                block_indent = None  # dedent: the block ended
            continue
        match = re.match(r"^\s*(?:-\s+)?run:\s*(.*)$", line)
        if match:
            rest = match.group(1).strip()
            if rest in ("|", "|-", ">", ">-", "|+", ">+"):
                block_indent = len(line) - len(line.lstrip())
            elif rest:
                out.append(rest)
            else:
                block_indent = len(line) - len(line.lstrip())
    return out


def main():
    justfile = JUSTFILE.read_text().splitlines()
    defined = {match.group(1) for line in justfile
               for match in [HEADER.match(line)] if match}

    if not runs_the_engine(justfile):
        sys.exit("preflight-mirror: the `preflight` recipe no longer runs "
                 "preflight-brief.py, so flake/scripts/preflight-steps.toml "
                 "would go unread and CI would check something else")
    steps = load()
    step_runs = [step["run"] for step in steps]
    referenced = [match.group(1)
                  for run in step_runs
                  for match in [re.match(r"^just\s+([A-Za-z0-9_-]+)\s*$",
                                     run)] if match]
    unknown = sorted(set(referenced) - defined)
    if unknown:
        sys.exit(f"preflight-mirror: preflight calls recipe(s) {unknown} "
                 f"that .justfile does not define")

    problems = unsubstituted(step_runs, justfile)
    if problems:
        print("preflight-mirror: `{{...}}` would reach a shell as literal "
              "text (just preflight substitutes it, so CI passes):",
              file=sys.stderr)
        for reader, line in problems:
            print(f"  {reader}: {line}", file=sys.stderr)
        print("In preflight's own steps, write the literal path "
              "(`@flake/scripts/x.py`). In a recipe preflight calls, add "
              "the variable to SUBS in flake/scripts/preflight_steps.py, "
              "or give it a literal value.",
              file=sys.stderr)
        sys.exit(1)

    preflight_keys = set().union(*(keys_of(command_line)
                                    for command_line in expand_steps(steps, justfile)))
    if not preflight_keys:
        sys.exit("preflight-mirror: preflight expanded to no recognizable "
                 "checks -- the justfile parser in this script has rotted")

    # Full-line comments carry the workflow's long explanation (and name
    # recipes and scripts in prose); only what actually runs counts.
    ci_lines = [command_line for command_line in WORKFLOW.read_text().splitlines()
                if not command_line.lstrip().startswith("#")]
    ci_runs = ci_run_lines(ci_lines)
    if not ci_runs:
        sys.exit("preflight-mirror: check.yml yielded no run: lines -- "
                 "the workflow parser in this script has rotted")
    if not any(re.search(r"\bjust\s+preflight\b", command_line) for command_line in ci_runs):
        sys.exit("preflight-mirror: check.yml no longer runs `just "
                 "preflight` -- CI would stop gating on the checklist "
                 "agents run locally")

    ci_keys = set().union(set(), *(keys_of(command_line) for command_line in ci_runs))
    strays = sorted(ci_keys - preflight_keys - CI_ONLY)
    if strays:
        print("check.yml runs checks that preflight does not:",
              file=sys.stderr)
        for stray in strays:
            print(f"  {stray}", file=sys.stderr)
        print("Add them to flake/scripts/preflight-steps.toml instead (CI runs "
              "it), or, "
              "if one genuinely cannot run locally, to CI_ONLY in "
              "flake/scripts/tests/test_preflight_mirror.py with the reason.",
              file=sys.stderr)
        sys.exit(1)

    # Floor anchors. `just preflight` being called proves nothing if
    # preflight itself quietly lost a check; these must stay in it.
    # Retiring one is a deliberate edit to this set.
    anchors = {
        "flake/scripts/factcheck.sh",                 # just wiki-lint
        "flake/scripts/factcheck-test.sh",            # just factcheck-test
        "flake/scripts/modules.py",                   # just modules
        "flake/scripts/lint.py",                      # just lint
        "flake/scripts/tests/test_guards.py",         # just guards-test
        "flake/scripts/flake-check.sh",               # just check
        ".helen/helen.py",                            # helen's copies are whole
    }
    missing = sorted(anchors - preflight_keys)
    if missing:
        sys.exit(
            "preflight-mirror: anchor check(s) no longer run by preflight "
            f"(and therefore by CI): {missing}. If one was deliberately "
            "retired, update `anchors` here in the same change -- this set "
            "is what keeps the check from passing vacuously.")
    print(f"preflight-mirror ok: CI runs `just preflight` ({len(preflight_keys)} "
          f"checks), plus {len(ci_keys & CI_ONLY)} CI-only")


if __name__ == "__main__":
    main()
