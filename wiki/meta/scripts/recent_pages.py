"""Rows for the wiki's two recent-pages tables, shared by the writer and the lint.

- `wiki/meta/recently-changed.md` lists the CHANGED_LIMIT pages with the
  newest `_Last modified:` lines. That line is what a content edit bumps
  (style-guide-wiki.md, "Content shape"), so a mechanical touch, such as a
  generated region being rewritten, doesn't move a page up the list.
- `wiki/meta/recently-created.md` lists the CREATED_LIMIT pages most
  recently added under wiki/, from git history with renames followed. A
  moved page keeps the date it was first added. A page git doesn't know yet
  (new and not yet committed) counts as created today, so the table goes
  stale in the same change that adds the page.

Both leave out `-for-agents` siblings, whose human half is listed and
links to them, and the two pages themselves.

wiki_gen.py registers these as regions (the writer, `just wiki-gen`), and
tools/docchecks/recent_pages.py registers the same regions for factcheck's
`generated` check (the lint). Both call the row functions here, so the
two can't render differently.

Git runs with the repository-locating variables a git hook exports
(GIT_DIR and friends) removed, and `-C root` instead. The pre-commit hook
runs this, and tests run inside the pre-push hook; with those variables
inherited, a temp-dir fixture would read the real repository's history.
"""
import datetime
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import wikicore  # noqa: E402

CHANGED_PAGE = 'wiki/meta/recently-changed.md'
CREATED_PAGE = 'wiki/meta/recently-created.md'
CHANGED_LIMIT = 15
CREATED_LIMIT = 5
CHANGED_SOURCE = ("the `_Last modified:` line of each wiki page, newest "
                  f"{CHANGED_LIMIT}")
CREATED_SOURCE = ("git history of wiki/, renames followed, newest "
                  f"{CREATED_LIMIT}; uncommitted pages count as today")
DATE_LINE = re.compile(r'(?m)^_Last modified: (\d{4}-\d{2}-\d{2})_\s*$')
TITLE = re.compile(r'(?m)^# (.+?)\s*$')


class HistoryError(Exception):
    """Git history can't say when pages were created. Callers turn it into
    their own GenError so it is reported as a finding."""


def today():
    """A function so tests can pin it."""
    return datetime.date.today()


def listed_pages(root):
    """(repo-relative path, Path) for each page the tables may list."""
    skip = {CHANGED_PAGE, CREATED_PAGE}
    for page in wikicore.wiki_md(root):
        rel = page.relative_to(root).as_posix()
        if rel in skip or rel.endswith('-for-agents.md'):
            continue
        yield rel, page


def link_cells(rel, text):
    """The Page and Path cells: the page's H1 as a link relative to
    wiki/meta/, and its repo path."""
    match = TITLE.search(text)
    title = match.group(1) if match else rel.rsplit('/', 1)[-1]
    link = os.path.relpath(rel, 'wiki/meta')
    return {'Page': f"[{title.replace('|', '-')}]({link})",
            'Path': f'`{rel}`'}


def changed_rows(root):
    """The newest CHANGED_LIMIT pages by `_Last modified:`, ties broken by
    path. A page with no date line is left out; the `dates` check reports
    it."""
    dated = []
    for rel, page in listed_pages(root):
        text = page.read_text(errors='replace')
        match = DATE_LINE.search(text)
        if match:
            dated.append((match.group(1), rel, text))
    dated.sort(key=lambda item: item[1])
    dated.sort(key=lambda item: item[0], reverse=True)
    for date, rel, text in dated[:CHANGED_LIMIT]:
        yield f'`{rel}`', {**link_cells(rel, text), 'Last modified': date}


def git_env():
    """os.environ without the variables `git rev-parse --local-env-vars`
    names (see the module docstring)."""
    names = subprocess.run(['git', 'rev-parse', '--local-env-vars'],
                           capture_output=True, text=True,
                           check=False).stdout.split()
    return {name: value for name, value in os.environ.items()
            if name not in names}


def git(root, *args):
    result = subprocess.run(['git', '-C', str(root), *args],
                            capture_output=True, text=True, env=git_env(),
                            check=False)
    if result.returncode != 0:
        raise HistoryError(f"git {' '.join(args)}: "
                           f"{result.stderr.strip() or result.returncode}")
    return result.stdout


def creation_dates(root):
    """{path: (author date, sequence)} for every page git history shows
    under wiki/ now. A rename carries the old path's entry to the new one;
    sequence orders pages added on the same day."""
    if git(root, 'rev-parse', '--is-shallow-repository').strip() == 'true':
        raise HistoryError('shallow clone: creation dates need full history')
    has_commits = subprocess.run(
        ['git', '-C', str(root), 'rev-parse', '--verify', '-q', 'HEAD'],
        capture_output=True, env=git_env(), check=False).returncode == 0
    if not has_commits:
        return {}
    # During a merge, the other side's pages are staged but already
    # committed there: walking MERGE_HEAD too dates them as the merge
    # commit's own history will, not as today's.
    revisions = ['HEAD']
    if subprocess.run(
            ['git', '-C', str(root), 'rev-parse', '--verify', '-q',
             'MERGE_HEAD'],
            capture_output=True, env=git_env(), check=False).returncode == 0:
        revisions.append('MERGE_HEAD')
    log = git(root, 'log', '-M', '--reverse', '--name-status',
              '--format=@%as', *revisions, '--', 'wiki')
    created, date, sequence = {}, None, 0
    for line in log.splitlines():
        if line.startswith('@'):
            date = line[1:]
            continue
        fields = line.split('\t')
        status = fields[0][:1]
        if status == 'A':
            sequence += 1
            created[fields[1]] = (date, sequence)
        elif status == 'R':
            sequence += 1
            created[fields[2]] = created.pop(fields[1], (date, sequence))
        elif status == 'D':
            created.pop(fields[1], None)
    return created


def created_rows(root):
    """The newest CREATED_LIMIT pages by creation date, later additions
    first on a shared day, then by path."""
    history = creation_dates(root)
    pending = (today().isoformat(), float('inf'))
    dated = []
    for rel, page in listed_pages(root):
        date, sequence = history.get(rel, pending)
        dated.append((date, sequence, rel, page))
    dated.sort(key=lambda item: item[2])
    dated.sort(key=lambda item: (item[0], item[1]), reverse=True)
    for date, _, rel, page in dated[:CREATED_LIMIT]:
        text = page.read_text(errors='replace')
        yield f'`{rel}`', {**link_cells(rel, text), 'Created': date}


CHANGED_HEADERS = ['Page', 'Path', 'Last modified']
CREATED_HEADERS = ['Page', 'Path', 'Created']
