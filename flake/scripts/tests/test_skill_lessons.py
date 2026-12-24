#!/usr/bin/env python3
"""Fixture tests for the skill-lessons wiki-lint check (tools/docchecks/skill_lessons.py).

Each test writes a small lessons index and skills directory in a temp
directory, breaks one thing on purpose, and asserts the check notices it.
The check imports factcheck, which a bare python3 lacks, so this stubs the
two names it uses (Finding, check) rather than needing the dev shell. Pure
stdlib; runs via `just skill-lessons-test`, part of `just preflight` and so
of CI.
"""
import dataclasses
import importlib.util
import pathlib
import sys
import tempfile
import types
import unittest

REPO = pathlib.Path(__file__).resolve().parents[3]


def load_module():
    """tools/docchecks/skill_lessons.py with factcheck stubbed out."""
    @dataclasses.dataclass(frozen=True)
    class Finding:
        tag: str
        path: str
        message: str
        review: bool = False
        see: str = None

    findings_mod = types.ModuleType('factcheck.findings')
    findings_mod.Finding = Finding
    registry_mod = types.ModuleType('factcheck.registry')
    registry_mod.check = lambda *args, **kwargs: (lambda func: func)
    sys.modules.setdefault('factcheck', types.ModuleType('factcheck'))
    sys.modules['factcheck.findings'] = findings_mod
    sys.modules['factcheck.registry'] = registry_mod
    spec = importlib.util.spec_from_file_location(
        'skill_lessons_check',
        REPO / 'tools' / 'docchecks' / 'skill_lessons.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODULE = load_module()


class Config:
    def section(self, name):
        return {}


def entry(number, home, title='A lesson'):
    return (f'- **§{number}** [{title}](agent-lessons-learned/{number}-x.md)'
            f' — the rule. Home: {home}. Enforced: none.\n')


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write_index(self, *entries):
        page = self.root / 'wiki' / 'agent-lessons-learned.md'
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text('# Lessons\n\n' + ''.join(entries))

    def write_skill(self, name, body):
        path = self.root / '.agents' / 'skills' / name / 'SKILL.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'---\nname: {name}\ndescription: A.\n---\n\n'
                        f'# {name}\n\n{body}')

    def run_check(self):
        return MODULE.check_skill_lessons(self.root, Config())

    def tags(self):
        return [finding.tag for finding in self.run_check()]


class CheckTests(Fixture):
    def test_cited_lesson_passes(self):
        self.write_index(entry(7, 'skill `demo`'))
        self.write_skill('demo', 'The rule (§7).\n')
        self.assertEqual(self.tags(), [])

    def test_uncited_lesson_fails(self):
        self.write_index(entry(7, 'skill `demo`'))
        self.write_skill('demo', 'The rule, uncited.\n')
        findings = self.run_check()
        self.assertEqual([finding.tag for finding in findings],
                         ['LESSON CITE'])
        self.assertIn('§7', findings[0].message)

    def test_a_citation_in_the_hellen_extension_counts(self):
        self.write_index(entry(7, 'skill `demo`'), entry(9, 'skill `demo`'))
        self.write_skill('demo', 'Shared text.\n')
        path = self.root / '.hellen/skills/extensions/demo.md'
        path.parent.mkdir(parents=True)
        path.write_text('The rule (§7).\n')
        findings = self.run_check()
        self.assertEqual(len(findings), 1)
        self.assertIn('§9', findings[0].message)

    def test_list_citation_counts_each_number(self):
        self.write_index(entry(7, 'skill `demo`'), entry(9, 'skill `demo`'))
        self.write_skill('demo', 'See §§7, 9.\n')
        self.assertEqual(self.tags(), [])

    def test_and_citation_counts_each_number(self):
        self.write_index(entry(7, 'skill `demo`'), entry(9, 'skill `demo`'))
        self.write_skill('demo', 'See §7 and §9.\n')
        self.assertEqual(self.tags(), [])

    def test_one_of_two_lessons_uncited_fails_for_that_one(self):
        self.write_index(entry(7, 'skill `demo`'), entry(9, 'skill `demo`'))
        self.write_skill('demo', 'See §7.\n')
        findings = self.run_check()
        self.assertEqual(len(findings), 1)
        self.assertIn('§9', findings[0].message)

    def test_home_with_a_section_reference_still_names_the_skill(self):
        self.write_index(entry(7, 'skill `demo` §8; AGENTS.md "Traps"'))
        self.write_skill('demo', 'No citation.\n')
        self.assertEqual(self.tags(), ['LESSON CITE'])

    def test_skill_named_outside_the_home_field_is_not_a_claim(self):
        index = ('- **§7** [A lesson](agent-lessons-learned/7-x.md) — use skill'
                 ' `demo` for this. Home: AGENTS.md "Traps". Enforced: none.\n')
        self.write_index(index)
        self.write_skill('demo', 'No citation.\n')
        self.assertEqual(self.tags(), [])

    def test_home_naming_only_a_page_is_not_a_claim(self):
        self.write_index(entry(7, 'AGENTS.md "Traps"'))
        self.write_skill('demo', 'No citation.\n')
        self.assertEqual(self.tags(), [])

    def test_missing_skill_is_left_to_other_checks(self):
        self.write_index(entry(7, 'skill `gone`'))
        self.assertEqual(self.tags(), [])

    def test_missing_index_is_quiet(self):
        self.write_skill('demo', 'Text.\n')
        self.assertEqual(self.tags(), [])


class RepoTests(unittest.TestCase):
    def test_repo_skills_cite_their_lessons(self):
        findings = MODULE.check_skill_lessons(REPO, Config())
        self.assertEqual(
            [f'{finding.path}: {finding.message}' for finding in findings],
            [])


if __name__ == '__main__':
    unittest.main()
