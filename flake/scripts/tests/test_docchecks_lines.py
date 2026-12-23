#!/usr/bin/env python3
"""Fixture tests for the line numbers that the doc checks in
tools/docchecks/ put in their findings.

Each test writes a page with one mistake on a known line and asserts that
the finding names that line. The checks run against the real factcheck,
which the dev shell provides at $FACTCHECK_SRC. Without it these tests skip
and say so. Runs via `just docchecks-lines-test`, part of `just preflight`
and so of CI.
"""
import importlib.util
import os
import pathlib
import sys
import unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[3]
SOURCE = os.environ.get('FACTCHECK_SRC')
if SOURCE:
    # The plugins' directory goes last: its secrets.py has the name of a
    # standard library module.
    sys.path.insert(0, SOURCE)
    sys.path += [str(REPO / '.agents' / 'hooks'),
                 str(REPO / 'tools' / 'docchecks')]
    from factcheck.testing import Tree


def load(name):
    """The plugin tools/docchecks/<name>.py, loaded by path as factcheck
    loads it."""
    module_name = f'factcheck_plugin_{name}'
    if module_name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            module_name, REPO / 'tools' / 'docchecks' / f'{name}.py')
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
    return sys.modules[module_name]


def line_of(text, words):
    """The number of the first line of `text` that contains `words`."""
    return next(number for number, line in enumerate(text.split('\n'), 1)
                if words in line)


@unittest.skipUnless(SOURCE, 'no $FACTCHECK_SRC: run inside `nix develop`')
class Lines(Tree if SOURCE else unittest.TestCase):
    def places(self, findings):
        """{(tag, line suffix)} with each finding's file checked to exist."""
        found = set()
        for finding in findings:
            path, _, line = str(finding.path).rpartition(':')
            self.assertTrue((self.root / path).is_file(), finding.path)
            found.add((finding.tag, int(line)))
        return found

    def test_routes(self):
        self.write('caddy.nix', 'path /kept /kept/*\n')
        text = '# Page\n\ntext\n\nOpen `.../kept/` and\nthen `.../gone/`.\n'
        self.write('wiki/page.md', text)
        found = load('routes').check_routes(self.root, self.cfg(
            {'routes': {'sources': ['caddy.nix']}}))
        self.assertEqual(self.places(found),
                         {('UNKNOWN ROUTE', line_of(text, 'gone'))})

    def test_secrets(self):
        self.write('sops.yaml', 'keys:\n  - &nire-one age1\n')
        text = ('# Page\n\ntext\n\n`.sops.yaml` enrolls `nire-two`\n'
                'and no other host — so far.\n')
        self.write('wiki/page.md', text)
        found = load('secrets').check_secrets(self.root, self.cfg(
            {'secrets': {'file': 'sops.yaml'}}))
        line = line_of(text, 'enrolls')
        self.assertEqual(self.places(found),
                         {('MISSING', line), ('EXTRA', line)})

    def fleet(self):
        """Two hosts, of which only `one` imports the category `cat`."""
        table = load('imports_table')
        for patch in (
                mock.patch.object(table.tree, 'roster',
                                  lambda root: (['one', 'two'], {'one'})),
                mock.patch.object(table.tree, 'find_categories',
                                  lambda root: {'cat': root}),
                mock.patch.object(table.tree, 'host_imports',
                                  lambda root, categories: {'one': {'cat'}})):
            patch.start()
            self.addCleanup(patch.stop)
        return table

    def test_imports(self):
        table = self.fleet()
        text = ('# cat\n\ntext\n\n## Imported by\n\n'
                'Not two, which has its own.\n\nThe host two. Others.\n')
        self.write(f'{table.CAT_PAGES}/cat.md', text)
        found = table.check_imports(self.root, self.cfg())
        self.assertEqual(self.places(found),
                         {('MISSING', line_of(text, '## Imported by')),
                          ('REVIEW', line_of(text, 'The host two'))})

    def test_table(self):
        table = self.fleet()
        text = ('# Index\n\n## Index\n\n| Category | Dir | Class | By |\n'
                '|---|---|---|---|\n| [other](o.md) | d | c | one |\n'
                '| [cat](cat.md) | d | c | two |\n')
        self.write(table.INDEX_PAGE, text)
        found = table.check_table(self.root, self.cfg())
        line = line_of(text, '[cat]')
        self.assertEqual(self.places(found),
                         {('MISSING', line), ('REVIEW', line)})

    def test_lessons_index(self):
        lessons = load('lessons')
        text = ('# Lessons\n\ntext\n\n'
                '- **§1** [A](agent-lessons-learned/1-a.md) — rule. '
                'Home: x. Enforced: y.\n'
                '- **§1** [A](agent-lessons-learned/2-a.md) — rule. '
                'Home: x.\n- **§3** bad\n')
        self.write(lessons.PAGE, text)
        self.write(f'{lessons.ART_DIR}/1-a.md', '# 1. A\n')
        with mock.patch.object(lessons, 'tracked_files', lambda root: []), \
                mock.patch('lessons_map.validate', lambda *_args: []):
            found = lessons.check_lessons(self.root, self.cfg())
        numbered = [finding for finding in found
                    if finding.tag not in ('MISSING LESSON',
                                           'MISSING ARTICLE')]
        second = line_of(text, '2-a.md')
        self.assertEqual(self.places(numbered),
                         {('DUPLICATE LESSON', second),
                          ('LESSON LINK', second), ('LESSON FIELD', second),
                          ('MALFORMED LESSON', line_of(text, 'bad'))})

    def test_skill_form(self):
        text = ('---\nname: a\ndescription: A.\n---\n# A\n\n'
                '**Form:** odd\n\n```\n## not a heading\n```\n\n## Steps\n\n'
                '**Form:** procedure\n')
        self.write('.agents/skills/a/SKILL.md', text)
        found = load('skill_form').check_skill_form(self.root, self.cfg())
        first, second = (line_of(text, 'odd'), line_of(text, 'procedure'))
        self.assertEqual(self.places(found),
                         {('FORM VALUE', first), ('FORM DUPLICATE', second),
                          ('FORM PLACEMENT', second)})

    def test_concepts(self):
        page = ('# C\n\n_Last swept for new concepts: 2999-01-01_\n\n'
                '## Entries\n\n### One\n_Introduced: 2026-01-01 · '
                'Checked: 2999-01-01_\n\nText.\n\nWhere: `gone.py`\n'
                'Anchor: `x`\n\n### Two\n\nNo date line, nor a last newline.')
        script = REPO / 'wiki' / 'meta' / 'scripts' / 'concepts.py'
        self.write('wiki/meta/scripts/concepts.py', script.read_text())
        plugin = load('concepts')
        shared = plugin._load(REPO)
        self.write(shared.RECENT, page)
        self.write(shared.GLOSSARY, '# G\n\n## Entries\n')
        found = plugin.check_concepts(self.root, self.cfg())
        lines = {line for _, line in self.places(
            [finding for finding in found if ':' in finding.path])}
        self.assertEqual(lines, {line_of(page, 'swept'),
                                 line_of(page, '### One'),
                                 line_of(page, '### Two')})


if __name__ == '__main__':
    unittest.main()
