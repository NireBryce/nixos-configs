#!/usr/bin/env python3
"""Fixtures for stale_cites.py: a temp git repo with dated commits, pages
that cite files, and the ranking the report prints. Each test breaks one
thing on purpose and checks the report names (or leaves out) the page.
Git runs without the user's config (no signing prompt). Stdlib only.
"""
import datetime
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stale_cites

GIT_ENV = {
    **os.environ,
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_AUTHOR_NAME': 'Test',
    'GIT_AUTHOR_EMAIL': 'test@example.invalid',
    'GIT_COMMITTER_NAME': 'Test',
    'GIT_COMMITTER_EMAIL': 'test@example.invalid',
}


def skill_text(body, date):
    return f'# Skill\n\n{body}\n\n_Last modified: {date}_\n'


def wiki_text(body, date):
    return f'# Page\n\n_Last modified: {date}_\n\n{body}\n'


class Repo:
    def __init__(self, root):
        self.root = Path(root)
        self.run('init', '-q')

    def run(self, *args, date=None):
        env = dict(GIT_ENV)
        if date:
            env['GIT_AUTHOR_DATE'] = f'{date}T12:00:00'
            env['GIT_COMMITTER_DATE'] = f'{date}T12:00:00'
        return subprocess.run(
            ['git', '-C', str(self.root), '-c', 'commit.gpgsign=false', *args],
            check=True, capture_output=True, text=True, env=env).stdout

    def commit(self, files, date):
        for name, text in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        self.run('add', '-A')
        self.run('commit', '-qm', 'change', date=date)


def ranked_pages(repo, scope='all'):
    line_rx = stale_cites.line_regex(repo.root)
    pages = stale_cites.load_pages(repo.root, scope, line_rx)
    if not pages:
        return []
    since = min(date for date, _ in pages.values())
    commits = stale_cites.git_changes(repo.root, since)
    return [(page, changed) for _, page, _, changed
            in stale_cites.rank(pages, commits)]


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repo(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def names(self):
        return [page for page, _ in ranked_pages(self.repo)]


class ReportTests(Fixture):
    def test_cited_file_changed_after_the_date_is_reported(self):
        self.repo.commit({'src/a.nix': 'one\n',
                          '.agents/skills/demo/SKILL.md':
                          skill_text('Edit `src/a.nix`.', '2026-11-01')},
                         '2026-11-01')
        self.repo.commit({'src/a.nix': 'two\n'}, '2026-12-01')
        self.assertEqual(self.names(), ['.agents/skills/demo/SKILL.md'])

    def test_change_before_the_date_is_not_reported(self):
        self.repo.commit({'src/a.nix': 'one\n'}, '2026-10-01')
        self.repo.commit({'.agents/skills/demo/SKILL.md':
                          skill_text('Edit `src/a.nix`.', '2026-11-01')},
                         '2026-11-01')
        self.assertEqual(self.names(), [])

    def test_change_in_the_same_commit_as_the_page_is_not_reported(self):
        self.repo.commit({'src/a.nix': 'one\n',
                          '.agents/skills/demo/SKILL.md':
                          skill_text('Edit `src/a.nix`.', '2026-11-01')},
                         '2026-11-01')
        self.repo.commit({'src/a.nix': 'two\n',
                          '.agents/skills/demo/SKILL.md':
                          skill_text('Edit `src/a.nix`, reread.', '2026-11-01')},
                         '2026-12-01')
        self.assertEqual(self.names(), [])

    def test_wiki_date_after_the_title_is_read(self):
        self.repo.commit({'src/a.nix': 'one\n',
                          'wiki/page.md': wiki_text('See `src/a.nix`.',
                                                    '2026-11-01')},
                         '2026-11-01')
        self.repo.commit({'src/a.nix': 'two\n'}, '2026-12-01')
        self.assertEqual(self.names(), ['wiki/page.md'])

    def test_directory_citation_is_not_a_citation(self):
        self.repo.commit({'src/a.nix': 'one\n',
                          'wiki/page.md': wiki_text('See `src/`.',
                                                    '2026-11-01')},
                         '2026-11-01')
        self.repo.commit({'src/a.nix': 'two\n'}, '2026-12-01')
        self.assertEqual(self.names(), [])

    def test_markdown_file_citation_is_not_a_citation(self):
        self.repo.commit({'other.md': 'one\n',
                          'wiki/page.md': wiki_text('See `other.md`.',
                                                    '2026-11-01')},
                         '2026-11-01')
        self.repo.commit({'other.md': 'two\n'}, '2026-12-01')
        self.assertEqual(self.names(), [])

    def test_missing_file_is_not_a_citation(self):
        self.repo.commit({'wiki/page.md': wiki_text('See `src/gone.nix`.',
                                                    '2026-11-01')},
                         '2026-11-01')
        self.repo.commit({'unrelated.txt': 'x\n'}, '2026-12-01')
        self.assertEqual(self.names(), [])

    def test_page_without_a_date_is_skipped(self):
        self.repo.commit({'src/a.nix': 'one\n',
                          'wiki/page.md': '# Page\n\nSee `src/a.nix`.\n'},
                         '2026-11-01')
        self.repo.commit({'src/a.nix': 'two\n'}, '2026-12-01')
        self.assertEqual(self.names(), [])

    def test_link_target_is_a_citation(self):
        self.repo.commit({'wiki/script.py': 'one\n',
                          'wiki/page.md': wiki_text('See [it](script.py).',
                                                    '2026-11-01')},
                         '2026-11-01')
        self.repo.commit({'wiki/script.py': 'two\n'}, '2026-12-01')
        self.assertEqual(self.names(), ['wiki/page.md'])


class RankingTests(Fixture):
    def test_file_cited_by_many_pages_counts_for_less(self):
        files = {'src/hub.nix': 'one\n', 'src/rare.nix': 'one\n'}
        for number in range(4):
            files[f'wiki/hub{number}.md'] = wiki_text('See `src/hub.nix`.',
                                                      '2026-11-01')
        files['wiki/rare.md'] = wiki_text('See `src/rare.nix`.', '2026-11-01')
        self.repo.commit(files, '2026-11-01')
        self.repo.commit({'src/hub.nix': 'two\n', 'src/rare.nix': 'two\n'},
                         '2026-12-01')
        self.assertEqual(self.names()[0], 'wiki/rare.md')

    def test_more_changed_citations_rank_higher(self):
        self.repo.commit({
            'src/a.nix': 'one\n', 'src/b.nix': 'one\n',
            'wiki/two.md': wiki_text('See `src/a.nix` and `src/b.nix`.',
                                     '2026-11-01'),
            'wiki/one.md': wiki_text('See `src/a.nix`.', '2026-11-01')},
            '2026-11-01')
        self.repo.commit({'src/a.nix': 'two\n', 'src/b.nix': 'two\n'},
                         '2026-12-01')
        self.assertEqual(self.names()[0], 'wiki/two.md')

    def test_scope_limits_the_pages(self):
        self.repo.commit({'src/a.nix': 'one\n',
                          'wiki/page.md': wiki_text('See `src/a.nix`.',
                                                    '2026-11-01'),
                          '.agents/skills/demo/SKILL.md':
                          skill_text('Edit `src/a.nix`.', '2026-11-01')},
                         '2026-11-01')
        self.repo.commit({'src/a.nix': 'two\n'}, '2026-12-01')
        self.assertEqual(
            [page for page, _ in ranked_pages(self.repo, 'skills')],
            ['.agents/skills/demo/SKILL.md'])


class CommandTests(Fixture):
    def run_main(self, *args):
        return subprocess.run(
            [sys.executable, str(HERE / 'stale_cites.py'), '--root',
             str(self.repo.root), *args],
            capture_output=True, text=True)

    def test_report_prints_a_ranked_line(self):
        self.repo.commit({'src/a.nix': 'one\n',
                          'wiki/page.md': wiki_text('See `src/a.nix`.',
                                                    '2026-11-01')},
                         '2026-11-01')
        self.repo.commit({'src/a.nix': 'two\n'}, '2026-12-01')
        result = self.run_main()
        self.assertEqual(result.returncode, 0)
        self.assertIn('wiki/page.md  [2026-11-01]  src/a.nix (2026-12-01)',
                      result.stdout)

    def test_no_dated_pages_says_so(self):
        self.repo.commit({'wiki/page.md': '# Page\n'}, '2026-11-01')
        result = self.run_main()
        self.assertEqual(result.returncode, 0)
        self.assertIn('no dated pages', result.stdout)

    def test_not_a_git_repo_says_so_and_exits_zero(self):
        with tempfile.TemporaryDirectory() as bare:
            (Path(bare) / 'wiki').mkdir()
            (Path(bare) / 'wiki' / 'page.md').write_text(
                wiki_text('See `src/a.nix`.', '2026-11-01'))
            result = subprocess.run(
                [sys.executable, str(HERE / 'stale_cites.py'), '--root', bare],
                capture_output=True, text=True, env=GIT_ENV)
        self.assertEqual(result.returncode, 0)
        self.assertIn('git cannot answer', result.stdout)


if __name__ == '__main__':
    unittest.main()
