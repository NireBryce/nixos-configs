#!/usr/bin/env python3
"""Fail when a tracked test file runs `git commit` without isolating the
user's git config.

A fixture that commits in a temp repo reads the developer's global git
config unless it says otherwise. That config turns on commit signing here
(`commit.gpgsign`, through the Bitwarden SSH agent), so each such commit
asks the agent for approval during a test run, and fails on a machine
with no agent running. On 2026-12-05 a new wiki test did this and waited
on an approval prompt mid-run. Every committing test file in the repo
already isolates its git calls; this keeps a new one from skipping it.

The rule, per tracked Python test file (`test_*.py`): if the file passes
"commit" to git as an argument of its own (`'commit'` or `"commit"`, the
argv form every fixture here uses), it must also name `GIT_CONFIG_GLOBAL`
(pointed at os.devnull with GIT_CONFIG_NOSYSTEM) or `commit.gpgsign`
(turned off with `-c`). A keystroke string such as `'git commit --am'`
and a mention in a comment don't count as a commit. The check reads text,
so it can't confirm the marker applies to the call that commits; it
catches a file that never thought about it, which is the case that
happened.

Pure stdlib; runs as a preflight step, so in CI.
"""
import pathlib
import re
import subprocess
import sys
import unittest

REPO = pathlib.Path(__file__).resolve().parents[3]
COMMIT_ARG = re.compile(r'''(?<![\w-])(['"])commit\1''')
ISOLATION = re.compile(r'GIT_CONFIG_GLOBAL|commit\.gpgsign')
COMMENT = re.compile(r'(?m)^\s*#.*$')


def unisolated(text):
    """True when `text` passes "commit" to git and never isolates the
    user's git config."""
    code = COMMENT.sub('', text)
    return bool(COMMIT_ARG.search(code)) and not ISOLATION.search(code)


def test_files(repo):
    listed = subprocess.run(
        ['git', '-C', str(repo), 'ls-files', '-z', '--', '*test_*.py'],
        capture_output=True, text=True, check=True).stdout
    return [repo / name for name in listed.split('\0') if name]


class Rule(unittest.TestCase):
    def test_bare_commit_argument_is_caught(self):
        self.assertTrue(unisolated('git(repo, "commit", "-qm", "x")\n'))
        self.assertTrue(unisolated("run(['git', 'commit', '-m', 'x'])\n"))

    def test_isolation_markers_pass(self):
        self.assertFalse(unisolated(
            "env['GIT_CONFIG_GLOBAL'] = os.devnull\n"
            "git(repo, 'commit', '-m', 'x')\n"))
        self.assertFalse(unisolated(
            "git('-c', 'commit.gpgsign=false', 'commit', '-m', 'x')\n"))

    def test_keystrokes_comments_and_other_words_are_not_commits(self):
        self.assertFalse(unisolated("keys = ['git commit --am', 'TAB']\n"))
        self.assertFalse(unisolated("# a step that ran 'commit' here\n"))
        self.assertFalse(unisolated("ship('pre-commit')\nx = 'commits'\n"))

    def test_a_marker_only_in_a_comment_does_not_count(self):
        self.assertTrue(unisolated("# GIT_CONFIG_GLOBAL later\n"
                                   "git(repo, 'commit', '-m', 'x')\n"))


class Repo(unittest.TestCase):
    def test_every_committing_test_file_isolates_git_config(self):
        files = test_files(REPO)
        self.assertGreater(len(files), 0, 'git ls-files found no test files')
        offenders = [str(path.relative_to(REPO)) for path in files
                     if unisolated(path.read_text(errors='replace'))]
        self.assertEqual(offenders, [], (
            'these test files run `git commit` but never point '
            'GIT_CONFIG_GLOBAL at os.devnull (with GIT_CONFIG_NOSYSTEM=1) '
            "or pass -c commit.gpgsign=false, so the user's signing "
            'config applies to their fixture commits'))


if __name__ == '__main__':
    sys.exit(unittest.main())
