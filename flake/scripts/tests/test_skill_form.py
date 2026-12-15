#!/usr/bin/env python3
"""Fixture tests for the skill-form wiki-lint check (tools/docchecks/skill_form.py).

Each test writes a small skills directory in a temp directory, breaks one
thing on purpose, and asserts the check notices it. The check imports
factcheck, which a bare python3 lacks, so this stubs the two names it uses
(Finding, check) rather than needing the dev shell. Pure stdlib; runs via
`just skill-form-test`, part of `just preflight` and so of CI.
"""
import dataclasses
import importlib.util
import pathlib
import sys
import tempfile
import types
import unittest

REPO = pathlib.Path(__file__).resolve().parents[3]


def load_check():
    """tools/docchecks/skill_form.py with factcheck stubbed out."""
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
        'skill_form_check', REPO / 'tools' / 'docchecks' / 'skill_form.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.check_skill_form


class Config:
    def section(self, name):
        return {}


def skill(body):
    return ('---\nname: demo\ndescription: Does a thing.\n---\n\n'
            '# Demo\n\n' + body)


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.check = load_check()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text, name='demo'):
        path = self.root / '.agents' / 'skills' / name / 'SKILL.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def run_check(self):
        return self.check(self.root, Config())

    def tags(self, findings, review):
        return [finding.tag for finding in findings
                if finding.review is review]


class CheckTests(Fixture):
    def test_procedure_passes(self):
        self.write(skill('**Form:** procedure\n\n## Applies to\n\nx\n'))
        self.assertEqual(self.run_check(), [])

    def test_heuristics_passes(self):
        self.write(skill('**Needs:** bash-guards\n**Form:** heuristics\n\n'
                         '## Applies to\n\nx\n'))
        self.assertEqual(self.run_check(), [])

    def test_reference_passes(self):
        self.write(skill('**Form:** reference\n\n## Applies to\n\nx\n'))
        self.assertEqual(self.run_check(), [])

    def test_missing_is_review_only(self):
        self.write(skill('## Applies to\n\nx\n'))
        findings = self.run_check()
        self.assertEqual(self.tags(findings, review=True), ['FORM MISSING'])
        self.assertEqual(self.tags(findings, review=False), [])

    def test_unknown_value_fails(self):
        self.write(skill('**Form:** runbook\n\n## Applies to\n\nx\n'))
        self.assertEqual(self.tags(self.run_check(), review=False),
                         ['FORM VALUE'])

    def test_empty_value_fails(self):
        self.write(skill('**Form:**\n\n## Applies to\n\nx\n'))
        self.assertEqual(self.tags(self.run_check(), review=False),
                         ['FORM VALUE'])

    def test_after_first_h2_fails(self):
        self.write(skill('## Applies to\n\nx\n\n**Form:** procedure\n'))
        self.assertEqual(self.tags(self.run_check(), review=False),
                         ['FORM PLACEMENT'])

    def test_two_lines_fail(self):
        self.write(skill('**Form:** procedure\n**Form:** heuristics\n\n'
                         '## Applies to\n\nx\n'))
        self.assertEqual(self.tags(self.run_check(), review=False),
                         ['FORM DUPLICATE'])

    def test_example_in_fence_does_not_count(self):
        self.write(skill('## Applies to\n\n```md\n**Form:** procedure\n```\n'))
        findings = self.run_check()
        self.assertEqual(self.tags(findings, review=True), ['FORM MISSING'])
        self.assertEqual(self.tags(findings, review=False), [])

    def test_missing_skills_dir_is_quiet(self):
        self.assertEqual(self.run_check(), [])


class RepoTests(unittest.TestCase):
    def test_repo_skills_have_no_hard_findings(self):
        check = load_check()
        findings = check(REPO, Config())
        hard = [f'{finding.path}: {finding.tag}' for finding in findings
                if not finding.review]
        self.assertEqual(hard, [])


if __name__ == '__main__':
    unittest.main()
