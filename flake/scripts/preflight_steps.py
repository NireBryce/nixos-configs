"""Read the steps of `just preflight` out of .justfile.

Three readers need the same list and must not keep their own parsers:
`.agents/scripts/preflight-brief.py` (runs the steps; this is what `just
preflight` executes), `flake/scripts/offline_checks.py` (the pre-push hook
on a machine with no `just`) and `flake/scripts/tests/test_preflight_mirror.py`
(checks CI runs what preflight runs). This module is plain Python on purpose:
the offline reader runs where `just` is not installed, so the list cannot
come from `just --dump`.

    steps = preflight_steps.load()                  # preflight-steps.toml
    commands = preflight_steps.expand_steps(steps, justfile_lines)

`load` returns the steps of `just preflight` from flake/scripts/
preflight-steps.toml, in order, each a dict with `run`, `serial_last` and
`group`, and exits with a message naming the file when it is malformed.

`expand_steps` returns the command lines those steps run: every `just
<recipe>` line is replaced by that recipe's own command lines, recursively,
and the `{{variable}}` substitutions in SUBS are applied. Comment and
shebang lines are dropped. `expand` does the same for one recipe by name.
"""
import pathlib
import re
import sys
import tomllib

# The variables a recipe that preflight calls may use. Anything else reaches
# a script as literal `{{...}}` text, because the readers do not evaluate
# just's variables. Add a variable here only if it has a fixed value.
SUBS = {"{{scripts}}": "flake/scripts", "{{flake}}": "flake",
        "{{user}}": "elly"}
HEADER = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*)(?: [^:].*)?:\s*$")
STEPS_FILE = pathlib.Path(__file__).with_name("preflight-steps.toml")
STEP_KEYS = {"run", "serial_last", "group"}


def recipe_body(name, lines):
    """The indented body lines of a justfile recipe, as strings stripped of
    their indentation. Comments and blanks included; the caller filters."""
    body, in_recipe = [], False
    header = re.compile(rf"^{re.escape(name)}(?: [^:].*)?:\s*$")
    for line in lines:
        if in_recipe:
            if line.startswith((" ", "\t")):
                body.append(line.strip())
            elif line.strip() and not line.lstrip().startswith("#"):
                break  # the next unindented construct ends the recipe
        elif header.match(line):
            in_recipe = True
    return body


def empty_variadics(name, lines):
    """`{{param}}` for each `*param`/`+param` of recipe `name` that has no
    default. A `just <recipe>` line in preflight passes no arguments, so
    these expand to nothing; left in, `{{args}}` reached a script as a
    literal argument and failed its usage check."""
    header = re.compile(rf"^{re.escape(name)}((?: [^:]*)?):\s*$")
    for line in lines:
        match = header.match(line)
        if match:
            return [f"{{{{{param}}}}}" for param in
                    re.findall(r"[*+]([A-Za-z_][A-Za-z0-9_-]*)(?=\s|$)",
                               match.group(1))]
    return []


def expand_command(raw, lines, owner, depth=0):
    """One command line of recipe `owner` (or of the step list, owner
    "preflight") as the list of command lines it runs: a `just <recipe>`
    line becomes that recipe's own lines, recursively; any other line is
    itself, with the {{...}} substitutions applied. A comment or blank line
    is no command and yields nothing."""
    if depth > 10:
        sys.exit(f"preflight-steps: recipe recursion deeper than 10 at "
                 f"'{owner}' -- a cycle in the preflight recipe tree")
    line = raw.lstrip("@").strip()
    if not line or line.startswith("#") or line.startswith("#!"):
        return []
    for old, new in SUBS.items():
        line = line.replace(old, new)
    for param in empty_variadics(owner, lines):
        line = " ".join(line.replace(param, "").split())
    match = re.match(r"^just\s+([A-Za-z0-9_-]+)\s*$", line)
    if match:
        return expand(match.group(1), lines, depth + 1)
    return [line]


def expand(name, lines, depth=0):
    """Recipe `name`'s command lines, with `just <recipe>` lines replaced by
    the recipe's own command lines, recursively, and the {{...}}
    substitutions applied. Comment and shebang lines are not commands."""
    out = []
    for raw in recipe_body(name, lines):
        out += expand_command(raw, lines, name, depth)
    return out


def expand_steps(steps, lines):
    """The command lines every step runs, in step order: each step's `run`
    expanded through the justfile `lines`."""
    out = []
    for step in steps:
        out += expand_command(step["run"], lines, "preflight")
    return out


def load(path=STEPS_FILE):
    """The steps in `path` (default: preflight-steps.toml beside this file),
    in order, each a dict with `run` (str), `serial_last` (bool, default
    False) and `group` (str or None, default None). Exits with a message
    naming the file when it is malformed, since a typo here would silently
    drop or reshape a CI check."""
    try:
        data = tomllib.loads(pathlib.Path(path).read_text())
    except (OSError, tomllib.TOMLDecodeError) as error:
        sys.exit(f"preflight-steps: cannot read {path}: {error}")
    raw_steps = data.get("steps")
    if not isinstance(raw_steps, list) or not raw_steps:
        sys.exit(f"preflight-steps: {path} has no `steps` list")
    steps = []
    for index, raw in enumerate(raw_steps, start=1):
        where = f"{path}: step {index}"
        if not isinstance(raw, dict) or not isinstance(raw.get("run"), str) \
                or not raw["run"].strip():
            sys.exit(f"preflight-steps: {where} needs a non-empty `run` string")
        unknown = sorted(set(raw) - STEP_KEYS)
        if unknown:
            sys.exit(f"preflight-steps: {where} has unknown key(s) {unknown}; "
                     f"allowed: {sorted(STEP_KEYS)}")
        serial_last = raw.get("serial_last", False)
        group = raw.get("group")
        if not isinstance(serial_last, bool):
            sys.exit(f"preflight-steps: {where}: `serial_last` must be true or false")
        if group is not None and not (isinstance(group, str) and re.fullmatch(r"[a-z][a-z0-9]*", group)):
            sys.exit(f"preflight-steps: {where}: `group` must be a lowercase "
                     f"word (letters and digits), as it names an environment variable")
        steps.append({"run": raw["run"].strip(), "serial_last": serial_last,
                      "group": group})
    runs = [step["run"] for step in steps]
    repeated = sorted({run for run in runs if runs.count(run) > 1})
    if repeated:
        sys.exit(f"preflight-steps: {path} lists {repeated} more than once; "
                 f"the report and the check cache are keyed by the command line")
    return steps
