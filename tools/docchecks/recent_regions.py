"""The recent-pages tables: the newest-changed and newest-created wiki pages.

The rows, page paths and sources come from wiki/meta/scripts/recent_pages.py,
which wiki_gen.py (the writer, `just wiki-gen`) also uses, so the regions
this plugin lints render byte-identically to what the writer wrote. That
module's docstring says what each table counts and why. This file is not
named recent_pages.py: factcheck puts a plugin's own directory first on
sys.path, so a same-named plugin would shadow the module it imports.

Bumping a wiki page's `_Last modified:` line, or adding a page under
wiki/, makes a table stale; the `generated` check then fails until `just
wiki-gen` runs. The pre-commit hook runs `just wiki-gen --recent` when a
commit touches a wiki page, so with the hook installed the tables move in
the same commit.
"""
import pathlib
import sys

from factcheck import genregions
from factcheck.genregions import GenError, Region

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]
                       / 'wiki' / 'meta' / 'scripts'))
import recent_pages  # noqa: E402


def _rows(rows_fn):
    """`rows_fn` with its HistoryError reported as a GenError, so missing
    git history is a finding, not a traceback."""
    def rows(root):
        try:
            yield from rows_fn(root)
        except recent_pages.HistoryError as error:
            raise GenError(str(error)) from error
    return rows


def register():
    genregions.register(Region(
        'recently-changed', recent_pages.CHANGED_PAGE,
        recent_pages.CHANGED_SOURCE, recent_pages.CHANGED_HEADERS, 'Path', [],
        _rows(recent_pages.changed_rows), tool_name='`just wiki-gen`'))
    genregions.register(Region(
        'recently-created', recent_pages.CREATED_PAGE,
        recent_pages.CREATED_SOURCE, recent_pages.CREATED_HEADERS, 'Path', [],
        _rows(recent_pages.created_rows), tool_name='`just wiki-gen`'))


register()
