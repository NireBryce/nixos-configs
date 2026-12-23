#!/usr/bin/env python3
"""Which pages cite files that changed after the page was last checked?

A skill or wiki page ends with `_Last modified: YYYY-MM-DD_` (skills at the
bottom, wiki pages after the title; the same line the wiki's `dates` check
reads, template from factcheck.toml `[dates] line`). `just wiki-lint` checks
where the line is and that its date is real and not in the future; this
script finds it anywhere in the file. The date says when a person last
checked the text against the repo. This lists the pages that cite a repo file
changed in a later commit, ranked, so the next re-check starts where the text
most likely moved. It does not say a page is wrong.

  stale_cites.py [--root DIR] [--top N] [--scope skills|wiki|all]

Ranking. A page's score is the sum, over its cited files that changed after
its date, of 1 / (number of pages citing that file). A file almost every page
cites (AGENTS.md, flake.nix) therefore counts for little, and a file only one
page cites counts in full. Without that weighting, 170 of the repo's pages
were flagged on 2026-12-15 and the list said nothing.

What counts as a citation: a backticked token naming an existing repo file
that is code or configuration (`flake/scripts/x.py`, `caddy.nix`,
`factcheck.toml`) and the target of a relative markdown link to one.
Directories and markdown files are not citations: an index page points at
dozens of pages by design, and drift between documents is the job of the
siblings and links checks, not of a date comparison. A change counts only when
its commit did not also change the page (the page was updated with it) and its
commit date is after the page's date.

Read-only. Without git, or with no dated pages, it says so and exits 0.
"""
import argparse
import datetime
import re
import subprocess
import sys
import tomllib
from pathlib import Path

DEFAULT_LINE = '_Last modified: {date}_'
DATE = r'(\d{4}-\d{2}-\d{2})'
BACKTICKED = re.compile(r'`([^`\n]+)`')
LINK_TARGET = re.compile(r'\]\(([^)\s#]+)(?:#[^)]*)?\)')
FILE_SUFFIXES = ('.nix', '.py', '.sh', '.toml', '.json', '.just', '.yml',
                 '.yaml', '.hujson', '.lock', '.txt')
SCOPES = {
    'skills': ['.agents/skills/*/SKILL.md'],
    'wiki': ['wiki/**/*.md'],
}
SCOPES['all'] = SCOPES['skills'] + SCOPES['wiki']
LISTED_FILES = 3


def line_regex(root):
    """The `_Last modified:` line as a whole-line regex, from the `[dates]
    line` template in factcheck.toml (the default when there is none)."""
    template = DEFAULT_LINE
    config = root / 'factcheck.toml'
    if config.exists():
        data = tomllib.loads(config.read_text())
        template = data.get('dates', {}).get('line', DEFAULT_LINE)
    pattern = re.escape(template).replace(re.escape('{date}'), DATE)
    return re.compile('^' + pattern + r'\s*$')


def page_date(text, line_rx):
    """The date on the page's `_Last modified:` line, wherever it sits, or
    None when there is no such line."""
    for line in text.splitlines():
        match = line_rx.match(line)
        if match:
            return datetime.date.fromisoformat(match.group(1))
    return None


def candidate_paths(text):
    """(kind, token) path candidates from backticks and markdown links."""
    found = []
    for token in BACKTICKED.findall(text):
        token = token.strip().rstrip('.,;:)')
        token = re.sub(r':\d+(-\d+)?$', '', token)
        token = token.split('#', 1)[0]
        if not token or any(char in token for char in ' <>*${}|()[]"\'~'):
            continue
        if '/' in token or token.endswith(FILE_SUFFIXES):
            found.append(('root', token))
    for target in LINK_TARGET.findall(text):
        if '://' in target or target.startswith('mailto:'):
            continue
        found.append(('relative', target))
    return found


def resolve(root, page, kind, token):
    """The repo-relative path of the existing file a candidate names, or
    None."""
    if kind == 'relative':
        path = (page.parent / token).resolve()
    else:
        path = (root / token.lstrip('/')).resolve()
    try:
        relative = path.relative_to(root.resolve())
    except ValueError:
        return None
    if not path.is_file() or path.suffix == '.md':
        return None
    return relative.as_posix()


def git_changes(root, since):
    """[(date, set of files)] for the commits after `since`, or None when git
    cannot answer."""
    command = ['git', '-C', str(root), 'log', f'--since={since.isoformat()}',
               '--name-only', '--no-renames', '--format=%x00%cs']
    try:
        result = subprocess.run(command, capture_output=True, text=True,
                                check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    commits = []
    for block in result.stdout.split('\x00')[1:]:
        day, _, names = block.partition('\n')
        files = {name for name in names.splitlines() if name}
        commits.append((datetime.date.fromisoformat(day.strip()), files))
    return commits


def changed_after(cited, date, page_rel, commits):
    """The date of the latest change to `cited` after `date` that did not
    also change the page, or None."""
    latest = None
    for day, files in commits:
        if day <= date or page_rel in files or cited not in files:
            continue
        if latest is None or day > latest:
            latest = day
    return latest


def load_pages(root, scope, line_rx):
    """{repo-relative page: (date, set of cited files)} for dated pages."""
    pages = {}
    for pattern in SCOPES[scope]:
        for path in sorted(root.glob(pattern)):
            if path.is_symlink() or not path.is_file():
                continue
            text = path.read_text()
            date = page_date(text, line_rx)
            if date is None:
                continue
            page_rel = path.relative_to(root).as_posix()
            cited = set()
            for kind, token in candidate_paths(text):
                resolved = resolve(root, path, kind, token)
                if resolved and resolved != page_rel:
                    cited.add(resolved)
            pages[page_rel] = (date, cited)
    return pages


def rank(pages, commits):
    """[(score, page, date, [(cited file, change date)])], best first."""
    citers = {}
    for _, cited in pages.values():
        for name in cited:
            citers[name] = citers.get(name, 0) + 1
    ranked = []
    for page_rel, (date, cited) in pages.items():
        changed = []
        for name in sorted(cited):
            latest = changed_after(name, date, page_rel, commits)
            if latest is not None:
                changed.append((name, latest))
        if not changed:
            continue
        score = sum(1 / citers[name] for name, _ in changed)
        changed.sort(key=lambda entry: (1 / citers[entry[0]], entry[1]),
                     reverse=True)
        ranked.append((score, page_rel, date, changed))
    ranked.sort(key=lambda entry: (-entry[0], entry[1]))
    return ranked


def report(ranked, scanned, top):
    print(f'{len(ranked)} of {scanned} dated pages cite a file that changed '
          f'after their date; showing {min(top, len(ranked))}')
    for score, page_rel, date, changed in ranked[:top]:
        listed = ', '.join(f'{name} ({day})'
                           for name, day in changed[:LISTED_FILES])
        more = len(changed) - LISTED_FILES
        suffix = f' and {more} more' if more > 0 else ''
        print(f'{score:5.2f}  {page_rel}  [{date}]  {listed}{suffix}')


def repo_root():
    """The git toplevel of the current directory, else the directory."""
    try:
        result = subprocess.run(['git', 'rev-parse', '--show-toplevel'],
                                capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return Path.cwd()
    return Path(result.stdout.strip())


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--root', type=Path, default=None,
                        help='repository root (default: the git toplevel)')
    parser.add_argument('--top', type=int, default=15)
    parser.add_argument('--scope', choices=sorted(SCOPES), default='all')
    args = parser.parse_args(argv)
    root = (args.root or repo_root()).resolve()
    pages = load_pages(root, args.scope, line_regex(root))
    if not pages:
        print('no dated pages in scope')
        return 0
    commits = git_changes(root, min(date for date, _ in pages.values()))
    if commits is None:
        print('git cannot answer here; nothing to report')
        return 0
    report(rank(pages, commits), len(pages), args.top)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
