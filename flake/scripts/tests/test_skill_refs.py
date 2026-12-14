#!/usr/bin/env python3
"""Fixture tests for the skill-refs wiki-lint check (tools/docchecks/skill_refs.py).

Each test writes a small skills directory in a temp directory, breaks one
thing on purpose, and asserts the check notices it. The check imports
factcheck, which a bare python3 lacks, so this stubs the two names it uses
(Finding, check) rather than needing the dev shell. Pure stdlib; runs via
`just skill-refs-test`, part of `just preflight` and so of CI.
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
    """tools/docchecks/skill_refs.py with factcheck stubbed out."""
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
        'skill_refs_check', REPO / 'tools' / 'docchecks' / 'skill_refs.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.check_skill_refs


class Config:
    def section(self, name):
        return {}


TARGET = '''---
name: target
description: Does a thing.
---

# Target

## Applies to

x

## 0. Fetch first

zero

### 5. The prefix question

five
'''


def citing(body):
    return ('---\nname: citer\ndescription: Does a thing.\n---\n\n'
            '# Citer\n\n## Steps\n\n' + body)


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.check = load_check()
        self.write('target', TARGET)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.root / '.agents' / 'skills' / name / 'SKILL.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def run_check(self):
        return self.check(self.root, Config())

    def tags(self):
        return [finding.tag for finding in self.run_check()]


class CheckTests(Fixture):
    def test_existing_step_passes(self):
        self.write('citer', citing('See `target` step 5.\n'))
        self.assertEqual(self.tags(), [])

    def test_step_zero_passes(self):
        self.write('citer', citing('Run skill `target`, step 0 first.\n'))
        self.assertEqual(self.tags(), [])

    def test_step_of_form_passes(self):
        self.write('citer', citing('As step 5 of `target` does.\n'))
        self.assertEqual(self.tags(), [])

    def test_missing_step_fails(self):
        self.write('citer', citing('See `target` step 7.\n'))
        self.assertEqual(self.tags(), ['STEP REF'])

    def test_missing_step_of_form_fails(self):
        self.write('citer', citing('As step 7 of `target` does.\n'))
        self.assertEqual(self.tags(), ['STEP REF'])

    def test_quoted_heading_words_match(self):
        self.write('citer', citing('See `target` step 5 "prefix question".\n'))
        self.assertEqual(self.tags(), [])

    def test_quoted_heading_words_that_drifted_fail(self):
        self.write('citer', citing('See `target` step 5 "port registry".\n'))
        self.assertEqual(self.tags(), ['STEP REF HEADING'])

    def test_parenthetical_commentary_is_not_read(self):
        self.write('citer', citing(
            'See `target` step 5 (throwaway worktree, narrower use).\n'))
        self.assertEqual(self.tags(), [])

    def test_citation_wrapped_across_lines_is_found(self):
        self.write('citer', citing('See `target`\nstep 7.\n'))
        self.assertEqual(self.tags(), ['STEP REF'])

    def test_citation_in_fence_is_ignored(self):
        self.write('citer', citing('```md\nSee `target` step 7.\n```\n'))
        self.assertEqual(self.tags(), [])

    def test_name_that_is_not_a_skill_is_ignored(self):
        self.write('citer', citing('Run `just` step 7 of the recipe.\n'))
        self.assertEqual(self.tags(), [])

    def test_own_step_is_not_a_citation(self):
        self.write('citer', citing('As `citer` step 9 says.\n'))
        self.assertEqual(self.tags(), [])

    def test_numbered_list_is_used_without_headings(self):
        self.write('listed', '---\nname: listed\ndescription: A.\n---\n\n'
                   '# Listed\n\n## Steps\n\n1. First.\n2. Second.\n')
        self.write('citer', citing('See `listed` step 2 and `listed` step 3.\n'))
        findings = self.run_check()
        self.assertEqual([finding.tag for finding in findings], ['STEP REF'])
        self.assertIn('step 3', findings[0].message)

    def test_agents_md_is_checked(self):
        (self.root / 'AGENTS.md').write_text('Run `target` step 7 first.\n')
        self.assertEqual(self.tags(), ['STEP REF'])

    def test_missing_skills_dir_is_quiet(self):
        empty = pathlib.Path(tempfile.mkdtemp())
        self.assertEqual(self.check(empty, Config()), [])


class RepoTests(unittest.TestCase):
    def test_repo_citations_resolve(self):
        findings = load_check()(REPO, Config())
        self.assertEqual(
            [f'{finding.path}: {finding.tag}' for finding in findings], [])


if __name__ == '__main__':
    unittest.main()
