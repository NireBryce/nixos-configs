#!/usr/bin/env python3
"""Fixture tests for the wiki-lint check of the concept pages
(tools/docchecks/concepts.py). It imports helen's concepts.py, whose own tests
are in helen.

Each test builds a small repo in a temp directory with the two concept
pages and the files their entries point at, breaks one thing on purpose,
and asserts the check notices. The lint check imports
factcheck, which a bare python3 lacks, so this stubs the three names it uses
(Finding, at_line, check) rather than needing the dev shell. Pure stdlib; runs via
`just wiki-concepts-test`, part of `just preflight` and so of CI.
"""
import dataclasses
import datetime
import importlib.util
import pathlib
import sys
import tempfile
import types
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
SCRIPTS = REPO / '.helen/skills/remote/wiki-concepts/scripts'
sys.path.insert(0, str(SCRIPTS))
sys.dont_write_bytecode = True
import concepts

TODAY = datetime.date.today()
OLD = (TODAY - datetime.timedelta(days=concepts.REVIEW_DAYS + 5)).isoformat()
# Dates inside the review window, newest first, so only the broken thing
# in each test produces a finding.
NEWER = (TODAY - datetime.timedelta(days=1)).isoformat()
NEWISH = (TODAY - datetime.timedelta(days=2)).isoformat()


def entry(term, introduced, checked=None, where='`src.txt`',
          anchor='alpha', definition='A thing the repo does.'):
    return (f'### {term}\n'
            f'_Introduced: {introduced} · Checked: {checked or introduced}_\n'
            f'\n{definition}\n\nWhere: {where}\nAnchor: `{anchor}`\n')


def page(title, entries, swept=None):
    sweep = f'_Last swept for new concepts: {swept}_\n\n' if swept else ''
    return (f'# {title}\n\n_Last modified: 2026-01-01_\n\nIntro.\n\n'
            f'{sweep}## Entries\n\n' + '\n'.join(entries))


def load_check():
    """tools/docchecks/concepts.py with factcheck stubbed out."""
    @dataclasses.dataclass(frozen=True)
    class Finding:
        tag: str
        path: str
        message: str
        review: bool = False
        see: str = None

    findings_mod = types.ModuleType('factcheck.findings')
    findings_mod.Finding = Finding
    findings_mod.at_line = lambda path, text, offset: \
        f"{path}:{text.count(chr(10), 0, offset) + 1}"
    registry_mod = types.ModuleType('factcheck.registry')
    registry_mod.check = lambda *args, **kwargs: (lambda func: func)
    sys.modules.setdefault('factcheck', types.ModuleType('factcheck'))
    sys.modules['factcheck.findings'] = findings_mod
    sys.modules['factcheck.registry'] = registry_mod
    spec = importlib.util.spec_from_file_location(
        'concepts_check', REPO / 'tools' / 'docchecks' / 'concepts.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.check_concepts


class Config:
    def __init__(self, words=1000):
        self.words = words

    def section(self, name):
        return {'required-words': self.words} if name == 'siblings' else {}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        (self.root / 'wiki' / 'concepts').mkdir(parents=True)
        # The check imports concepts.py from the repo it is pointed at.
        scripts = self.root / SCRIPTS.relative_to(REPO)
        scripts.mkdir(parents=True)
        (scripts / 'concepts.py').write_text((SCRIPTS / 'concepts.py').read_text())
        (self.root / 'src.txt').write_text('one\ntwo alpha three\nfour\n')
        self.check = load_check()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, recent, glossary, swept=NEWER):
        (self.root / concepts.RECENT).write_text(
            page('Recent', recent, swept))
        (self.root / concepts.GLOSSARY).write_text(page('Glossary', glossary))

    def run_check(self, words=1000):
        return self.check(self.root, Config(words))

    def hard(self, findings):
        return [finding.message for finding in findings if not finding.review]


class CheckTests(Fixture):
    def test_clean_pages_pass(self):
        self.write([entry('Beta', NEWER), entry('Alpha', NEWISH)],
                   [entry('Gamma', NEWISH)])
        self.assertEqual(self.run_check(), [])

    def test_missing_anchor_fails(self):
        self.write([entry('Beta', '2026-02-01', anchor='gone')], [])
        self.assertTrue(any('anchor `gone`' in message
                            for message in self.hard(self.run_check())))

    def test_missing_where_path_fails(self):
        self.write([entry('Beta', '2026-02-01', where='`src.txt`, `nope.md`')],
                   [])
        self.assertTrue(any('`nope.md` does not exist' in message
                            for message in self.hard(self.run_check())))

    def test_over_cap_fails(self):
        self.write([entry('Beta', '2026-02-01'), entry('Alpha', '2026-01-01')],
                   [])
        # The two-entry page is 36 words.
        self.assertTrue(any('over the 20-word cap' in message
                            for message in self.hard(self.run_check(20))))

    def test_two_different_caps_fail(self):
        self.write([entry('Beta', NEWER)], [])
        self.assertEqual(self.run_check(1000), [])
        self.assertTrue(any('the cap is 900' in message
                            for message in self.hard(self.run_check(900))))

    def test_order_and_duplicates_fail(self):
        self.write([entry('Alpha', '2026-01-01'), entry('Beta', '2026-02-01')],
                   [entry('Zeta', '2025-01-01'), entry('alpha', '2025-01-01')])
        messages = self.hard(self.run_check())
        self.assertTrue(any('newest first' in message for message in messages))
        self.assertTrue(any('alphabetical' in message for message in messages))
        self.assertTrue(any('also an entry' in message for message in messages))

    def test_malformed_entry_fails(self):
        self.write(['### Bare\n\nNo dates or pointers.\n'], [])
        messages = self.hard(self.run_check())
        self.assertTrue(any('_Introduced' in message for message in messages))
        self.assertTrue(any('Where:' in message for message in messages))

    def test_future_date_fails(self):
        future = (TODAY + datetime.timedelta(days=3)).isoformat()
        self.write([entry('Beta', '2026-01-01', checked=future)], [])
        self.assertTrue(any('in the future' in message
                            for message in self.hard(self.run_check())))

    def test_stale_check_is_review_only(self):
        self.write([entry('Beta', '2025-01-01', checked=OLD)], [])
        findings = self.run_check()
        self.assertEqual(self.hard(findings), [])
        self.assertTrue(any(finding.review and 'Beta' in finding.message
                            for finding in findings))

    def test_old_sweep_is_review_only(self):
        self.write([entry('Beta', NEWER)], [], swept=OLD)
        findings = self.run_check()
        self.assertEqual(self.hard(findings), [])
        self.assertTrue(any(finding.review and 'swept' in finding.message
                            for finding in findings))

    def test_missing_or_future_sweep_fails(self):
        self.write([entry('Beta', NEWER)], [], swept=None)
        self.assertTrue(any('_Last swept' in message
                            for message in self.hard(self.run_check())))
        future = (TODAY + datetime.timedelta(days=3)).isoformat()
        self.write([entry('Beta', NEWER)], [], swept=future)
        self.assertTrue(any('in the future' in message
                            for message in self.hard(self.run_check())))


if __name__ == '__main__':
    unittest.main(verbosity=1)
