"""Read the steps of `just preflight` out of .justfile.

Three readers need the same list and must not keep their own parsers:
`flake/scripts/offline_checks.py` (the pre-push hook on a machine with no
`just`), `flake/scripts/tests/test_preflight_mirror.py` (checks CI runs what
preflight runs) and anything else that wants preflight's commands as text.
This module is plain Python on purpose: the offline reader runs where `just`
is not installed, so the list cannot come from `just --dump`.

    steps = preflight_steps.expand("preflight", justfile_lines)

`expand` returns preflight's command lines with every `just <recipe>` line
replaced by that recipe's own command lines, recursively, and the
`{{variable}}` substitutions in SUBS applied. Comment and shebang lines are
dropped.
"""
import re
import sys

# The variables a recipe that preflight calls may use. Anything else reaches
# a script as literal `{{...}}` text, because the readers do not evaluate
# just's variables. Add a variable here only if it has a fixed value.
SUBS = {"{{scripts}}": "flake/scripts", "{{flake}}": "flake",
        "{{user}}": "elly"}
HEADER = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*)(?: [^:].*)?:\s*$")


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


def expand(name, lines, depth=0):
    """preflight's command lines with `just <recipe>` lines replaced by the
    recipe's own command lines, recursively, and the {{...}} substitutions
    applied. Comment and shebang lines are not commands."""
    if depth > 10:
        sys.exit(f"preflight-steps: recipe recursion deeper than 10 at "
                 f"'{name}' -- a cycle in the preflight recipe tree")
    out = []
    for raw in recipe_body(name, lines):
        line = raw.lstrip("@").strip()
        if not line or line.startswith("#") or line.startswith("#!"):
            continue
        for old, new in SUBS.items():
            line = line.replace(old, new)
        for param in empty_variadics(name, lines):
            line = " ".join(line.replace(param, "").split())
        match = re.match(r"^just\s+([A-Za-z0-9_-]+)\s*$", line)
        if match:
            out += expand(match.group(1), lines, depth + 1)
            continue
        out.append(line)
    return out
