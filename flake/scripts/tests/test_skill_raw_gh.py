#!/usr/bin/env python3
"""Fixture tests for the skill-raw-gh wiki-lint check (tools/docchecks/skill_raw_gh.py).

Each test writes a small skills directory in a temp directory and asserts the
check notices a raw read of other accounts' text, or lets a fenced or
structured read through. The check imports factcheck, which a bare python3
lacks, so this stubs the two names it uses (Finding, check). Pure stdlib;
runs via `just skill-raw-gh-test`, part of `just preflight` and so of CI.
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
    """tools/docchecks/skill_raw_gh.py with factcheck stubbed out."""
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
        'skill_raw_gh_check', REPO / 'tools' / 'docchecks' / 'skill_raw_gh.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODULE = load_module()


class Config:
    def section(self, name):
        return {}


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def skill(self, body):
        path = self.root / '.agents' / 'skills' / 'demo' / 'SKILL.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'---\nname: demo\ndescription: A.\n---\n\n# Demo\n\n{body}\n')

    def findings(self):
        return MODULE.check_skill_raw_gh(self.root, Config())

    def test_pr_comments_read_raw_fails(self):
        self.skill('Read it with `gh pr view 7 --comments`.')
        self.assertEqual([finding.tag for finding in self.findings()], ['RAW GH'])

    def test_a_name_in_the_output_of_jq_passes(self):
        self.skill("gh api repos/a/b --jq '{fork: .fork, issues: .has_issues}'")
        self.assertEqual(self.findings(), [])

    def test_each_way_to_ask_for_the_text_fails(self):
        for path in ('repos/a/b/issues/7/comments', 'repos/a/b/pulls/7/reviews',
                     'repos/a/b/issues', "search/issues -f q='x'",
                     "graphql -f query='{ comments(first: 9) }'",
                     "repos/a/b --jq '{issues: .has_issues, x: .comments}'"):
            self.skill(f'gh api {path}')
            self.assertEqual(len(self.findings()), 1, path)

    def test_issue_view_fails(self):
        self.skill('Check with `gh issue view 12`.')
        self.assertEqual(len(self.findings()), 1)

    def test_api_comments_fails(self):
        self.skill('```sh\ngh api repos/o/r/issues/7/comments\n```')
        self.assertEqual(len(self.findings()), 1)

    def test_api_reviews_fails(self):
        self.skill('Run `gh api repos/o/r/pulls/7/reviews`.')
        self.assertEqual(len(self.findings()), 1)

    def test_ci_log_read_raw_fails(self):
        self.skill('Run `gh run view 99 --log-failed`.')
        self.assertEqual(len(self.findings()), 1)

    def test_finding_names_the_line(self):
        self.skill('one\n\nRun `gh issue view 3`.')
        self.assertTrue(self.findings()[0].path.endswith('SKILL.md:10'))

    def test_a_line_through_the_fence_passes(self):
        self.skill('Run `gh run view 99 --log-failed | just agent untrusted --source ci`.')
        self.assertEqual(self.findings(), [])

    def test_the_gh_text_reader_passes(self):
        self.skill('Read it with `just agent gh-text issue 12`.')
        self.assertEqual(self.findings(), [])

    def test_a_structured_read_passes(self):
        self.skill('Check `gh pr view 7 --json state` and `gh api repos/o/r/git/ref/tags/x`.')
        self.assertEqual(self.findings(), [])

    def test_missing_skills_dir_is_quiet(self):
        self.assertEqual(self.findings(), [])


class RepoTests(unittest.TestCase):
    def test_repo_skills_read_remote_text_through_a_fence(self):
        findings = MODULE.check_skill_raw_gh(REPO, Config())
        self.assertEqual([f'{finding.path}' for finding in findings], [])


if __name__ == '__main__':
    unittest.main()
