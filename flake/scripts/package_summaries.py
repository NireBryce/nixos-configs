#!/usr/bin/env python3
"""List every package in packages-config/ with its one-line description.

    package_summaries.py                 # name, then description, one per line
    package_summaries.py net dns         # only rows containing any of these words
    package_summaries.py --tsv           # tab-separated, for cut/awk -F'\\t'
    package_summaries.py --check         # report summaries that break the standard

The description is the `# package summary:` comment each module carries as the
first line of its class body. The standard it is written to, which `--check`
enforces:

    # package summary: <name> -- <what it is>[. <why it is here, or what is notable>]

  - One physical line, at most two sentences; the last sentence has no final
    period. Anything longer goes in the comment lines below it, which this
    script never reads.
  - <name> is one token with no whitespace: the package or program as
    nixpkgs and the user call it.
  - ` -- ` (space, two hyphens, space) separates name from description.
  - The description says what the thing is, not how this repo configures it,
    and holds no URL (a URL goes on the next comment line).

Output is not a table: no header, no rules, no borders, one package per line,
sorted by name. Names hold no whitespace, so `read name description` and
`awk '{print $1}'` split a line correctly in the default padded form; `--tsv`
is for tools that want an exact delimiter. Padding is spaces only.

Modules in packages-config/ with no summary and no package, such as the
`{ folderIsCategory = false; }` marker files, are skipped silently.
"""
import argparse
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent.parent
PACKAGES_DIR = REPO / "flake" / "modules" / "packages-config"

SUMMARY_RE = re.compile(r"^\s*#\s*package summary:\s*(?P<text>.*?)\s*$")
SEPARATOR = " -- "
# Marker files such as defaults.nix hold only this; they are not modules.
CATEGORY_MARKER_RE = re.compile(r"^\s*\{\s*folderIsCategory\s*=\s*false;\s*\}\s*$")
# A sentence break: a period, whitespace, then something that starts a sentence.
# Periods inside `code` spans (`node.js`, `.nix`) are blanked out first.
CODE_SPAN_RE = re.compile(r"`[^`]*`")
SENTENCE_BREAK_RE = re.compile(r"\.\s+(?=[A-Z`\"'(])")
URL_RE = re.compile(r"https?://")
MAX_SENTENCES = 2


def split_summary(text):
    """Return (name, description) from the text after the prefix, or (None, text)
    when there is no ` -- ` separator."""
    name, found, description = text.partition(SEPARATOR)
    if not found:
        return None, text
    return name, description


def sentence_count(description):
    blanked = CODE_SPAN_RE.sub("", description)
    return len(SENTENCE_BREAK_RE.findall(blanked)) + 1


def problems_in(text):
    """What is wrong with a summary's text under the standard; empty if nothing."""
    name, description = split_summary(text)
    problems = []
    if name is None:
        problems.append(f"no `{SEPARATOR.strip()}` between name and description")
        return problems
    if not name or re.search(r"\s", name):
        problems.append("name must be one token with no whitespace")
    if not description:
        problems.append("empty description")
        return problems
    if URL_RE.search(description):
        problems.append("URL in the summary; move it to the next comment line")
    if sentence_count(description) > MAX_SENTENCES:
        problems.append(f"more than {MAX_SENTENCES} sentences")
    if description.endswith("."):
        problems.append("final sentence ends in a period")
    return problems


def summaries_in(path):
    """Every summary comment in a file as (line number, text)."""
    found = []
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        match = SUMMARY_RE.match(line)
        if match:
            found.append((number, match.group("text")))
    return found


def module_files(root):
    return sorted(root.rglob("*.nix"))


def is_category_marker(path):
    return CATEGORY_MARKER_RE.match(path.read_text()) is not None


def collect(root):
    """Rows (name, description, path, problems) and file-level problems."""
    rows = []
    file_problems = []
    for path in module_files(root):
        relative = path.relative_to(root)
        found = summaries_in(path)
        if not found:
            if not is_category_marker(path):
                file_problems.append((relative, "no `# package summary:` comment"))
            continue
        if len(found) > 1:
            file_problems.append((relative, "more than one `# package summary:` comment"))
        _, text = found[0]
        name, description = split_summary(text)
        rows.append((name or "?", description, relative, problems_in(text)))
    return rows, file_problems


def render(rows, tsv):
    ordered = sorted(rows, key=lambda row: (row[0].lower(), row[1]))
    if tsv:
        return [f"{name}\t{description}" for name, description, *_ in ordered]
    width = max((len(name) for name, *_ in ordered), default=0)
    return [f"{name:<{width}}  {description}" for name, description, *_ in ordered]


def matches(row, words):
    haystack = f"{row[0]} {row[1]}".lower()
    return any(word.lower() in haystack for word in words)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("words", nargs="*", help="keep rows containing any word")
    parser.add_argument("--tsv", action="store_true", help="tab-separated output")
    parser.add_argument("--check", action="store_true",
                        help="report summaries that break the standard; exit 1 if any")
    parser.add_argument("--root", type=pathlib.Path, default=PACKAGES_DIR,
                        help="directory to scan (default: packages-config/)")
    args = parser.parse_args(argv)

    rows, file_problems = collect(args.root)

    if args.check:
        reports = [f"{path}: {problem}" for path, problem in file_problems]
        for name, description, path, problems in rows:
            reports += [f"{path}: {problem}" for problem in problems]
        for report in reports:
            print(report)
        return 1 if reports else 0

    if args.words:
        rows = [row for row in rows if matches(row, args.words)]
    for line in render(rows, args.tsv):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
