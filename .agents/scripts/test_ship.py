#!/usr/bin/env python3
"""Offline fixtures for ship.py: the checks before a PR is opened, and opening it
through helen's script (tested in helen) against a fake `gh` on PATH, in
throwaway git repos with a bare `origin`, and commit's pathspec, branch
refusal and trailer handling in a temp repo. Nothing here talks to GitHub.
Landing is tested in helen. Stdlib only.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHIP = HERE / "ship.py"
sys.path.insert(0, str(HERE))
import ship  # noqa: E402

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
st = json.load(open(os.environ["FAKE_STATE"]))
with open(os.environ["FAKE_LOG"], "a") as f:
    f.write("gh " + " ".join(sys.argv[1:]) + "\n")
a = sys.argv[1:]
if a[0] == "api" and "PATCH" in a:
    print("https://example/pull/12"); sys.exit(0)
if a[0] == "api" and a[-2:] == ["--jq", ".head.ref"]:
    print(st["pr"].get("headRefName", "")); sys.exit(0)
if a[:4] == ["api", "-X", "GET", "repos/me/mine"]:
    print('{"default_branch": "experimental"}'); sys.exit(0)
if a[:4] == ["api", "-X", "GET", "repos/me/mine/pulls"]:
    print("[]"); sys.exit(0)
if a[:4] == ["api", "-X", "POST", "repos/me/mine/pulls"]:
    print('{"number": 8, "html_url": "https://example/pull/8"}'); sys.exit(0)
sys.exit("fake gh: unhandled " + " ".join(a))
'''


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def commit(cwd, name, text="x\n"):
    (Path(cwd) / name).write_text(text)
    git(cwd, "add", name)
    git(cwd, "commit", "-qm", f"add {name}")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)
        bin_ = self.t / "bin"
        bin_.mkdir()
        (bin_ / "gh").write_text(FAKE_GH)
        for file_handle in bin_.iterdir():
            file_handle.chmod(0o755)
        self.log = self.t / "log"
        self.log.write_text("")
        self.state = self.t / "state.json"
        self.env = dict(os.environ, PATH=f"{bin_}:{os.environ['PATH']}",
                        FAKE_LOG=str(self.log), FAKE_STATE=str(self.state),
                        SHIP_RETRY_SECONDS="0", GIT_CONFIG_GLOBAL="/dev/null",
                        GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t",
                        GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                        GIT_COMMITTER_EMAIL="t@t")
        os.environ.update({name: self.env[name] for name in
                           ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM",
                            "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL",
                            "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")})
        # origin (bare) with experimental; a clone with a pushed feature branch
        self.origin = self.t / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "experimental",
                        str(self.origin)], check=True)
        self.repo = self.t / "repo"
        subprocess.run(["git", "init", "-q", "-b", "experimental",
                        str(self.repo)], check=True)
        (self.repo / ".helen").mkdir()
        commit(self.repo, ".helen/config.toml", '[ship]\nrepo = "me/mine"\n')
        git(self.repo, "remote", "add", "origin", str(self.origin))
        git(self.repo, "push", "-qu", "origin", "experimental")

    def tearDown(self):
        self.tmp.cleanup()

    def feature(self, cwd, commit_count=1, name="feat/x"):
        git(cwd, "switch", "-qc", name, "origin/experimental")
        for index in range(commit_count):
            commit(cwd, f"f{index}")
        git(cwd, "push", "-qu", "origin", name)
        return git(cwd, "rev-parse", "HEAD")

    def pr(self, head, oid, commit_count=1, **over):
        pr_data = dict(url="https://example/pull/7", title="feat: x", state="OPEN",
                 isDraft=False, additions=3, deletions=1, changedFiles=1,
                 mergeable="MERGEABLE", mergeStateStatus="CLEAN",
                 baseRefName="experimental", headRefName=head, headRefOid=oid,
                 isCrossRepository=False, author=dict(login="owner"),
                 commits=[dict(oid=f"{index:040d}", messageHeadline=f"c{index}")
                          for index in range(commit_count)])
        pr_data.update(over)
        return pr_data

    def set_state(self, pr, **extra):
        self.state.write_text(json.dumps(dict(pr=pr, origin=str(self.origin),
                                              **extra)))

    def ship(self, *args, cwd=None, stdin=None):
        """Runs ship.py; `land` gets `--head` set to the PR head in the
        state file (what `ready` would have shown) unless one is given."""
        if args[:1] == ("land",) and "--head" not in args:
            oid = json.loads(self.state.read_text())["pr"].get("headRefOid")
            args = (*args, "--head", oid or "")
        return self.raw(*args, cwd=cwd, stdin=stdin)

    def raw(self, *args, cwd=None, stdin=None):
        return subprocess.run([sys.executable, str(SHIP), *args],
                              cwd=cwd or self.repo, env=self.env, text=True,
                              input=stdin, capture_output=True)

    def calls(self):
        return self.log.read_text().splitlines()

    def branches(self, cwd=None):
        return git(cwd or self.repo, "branch", "--format=%(refname:short)").split()

    def remote_has(self, name):
        return subprocess.run(["git", "-C", str(self.origin), "rev-parse", "-q",
                               "--verify", f"refs/heads/{name}"],
                              capture_output=True).returncode == 0


def person(login="reviewer", kind="User"):
    return {"login": login, "type": kind}


def review(entry_id=11, state="COMMENTED", body="the text is yucky", **over):
    entry = {"id": entry_id, "state": state, "body": body, "user": person(),
             "submitted_at": "2026-12-14T22:20:21Z"}
    entry.update(over)
    return entry


def comment(entry_id=21, body="please rename it", **over):
    entry = {"id": entry_id, "body": body, "user": person(),
             "created_at": "2026-12-15T01:00:00Z"}
    entry.update(over)
    return entry


class Pr(Base):
    GOOD = ("🤖 Co-written by an LLM agent\n\n## What changed\n\nx\n\n"
            "## Why\n\ny\n")

    def body(self, text=None):
        file_handle = self.t / "body.md"
        file_handle.write_text(self.GOOD if text is None else text)
        return str(file_handle)

    def local_feature(self, commit_count=1):
        git(self.repo, "switch", "-qc", "feat/p", "origin/experimental")
        for index in range(commit_count):
            commit(self.repo, f"p{index}")

    def creates(self):
        return [call for call in self.log.read_text().split("gh api ")
                if call.startswith("-X POST")]

    def test_pushes_and_opens(self):
        self.set_state({})
        self.local_feature()
        result = self.ship("pr", self.body())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(self.remote_has("feat/p"))
        self.assertEqual(git(self.repo, "rev-parse", "--abbrev-ref", "@{u}"),
                         "origin/feat/p")
        self.assertEqual(self.creates(), [
            "-X POST repos/me/mine/pulls -f title=add p0 -f base=experimental"
            f" -f head=feat/p -F body=@{(self.t / 'body.md').resolve()}\n"])

    def test_several_commits_need_title(self):
        self.set_state({})
        self.local_feature(commit_count=2)
        result = self.ship("pr", self.body())
        self.assertEqual(result.returncode, 1)
        self.assertIn("pass --title", result.stdout)
        self.assertFalse(self.remote_has("feat/p"))
        self.assertEqual(self.creates(), [])
        result = self.ship("pr", self.body(), "--title", "feat: two")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("title=feat: two", self.creates()[0])

    def test_protected_branch_refused(self):
        self.set_state({})
        result = self.ship("pr", self.body())  # on experimental
        self.assertEqual(result.returncode, 1)
        self.assertIn("refusing: experimental is a branch", result.stdout)
        self.assertEqual(self.creates(), [])

    def test_disclosure_required_at_top(self):
        self.set_state({})
        self.local_feature()
        no_top = self.GOOD.split("\n", 2)[2]
        # the template's own comment mentions the line; it doesn't count
        in_comment = "<!-- 🤖 Co-written by an LLM agent -->\n" + no_top
        for text in (no_top, in_comment):
            result = self.ship("pr", self.body(text))
            self.assertEqual(result.returncode, 1, text)
            self.assertIn("lacks the LLM disclosure", result.stdout)
        self.assertEqual(self.creates(), [])
        self.assertFalse(self.remote_has("feat/p"))  # nothing pushed either

    def feature_adding(self, *names):
        git(self.repo, "switch", "-qc", "feat/p", "origin/experimental")
        for name in names:
            (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
            commit(self.repo, name)

    def test_adding_a_skill_needs_an_extraction_line(self):
        self.set_state({})
        self.feature_adding(".agents/skills/demo/SKILL.md")
        result = self.ship("pr", self.body())
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("`Extraction:` line", result.stdout)
        self.assertIn(".agents/skills/demo/SKILL.md", result.stdout)
        self.assertEqual(self.creates(), [])
        self.assertFalse(self.remote_has("feat/p"))

    def test_each_watched_path_counts(self):
        self.set_state({})
        for name in (".agents/hooks/new.sh", ".githooks/new", ".agents/scripts/new.py",
                     "tools/docchecks/new.py", "flake/scripts/new.py"):
            git(self.repo, "switch", "-q", "experimental")
            git(self.repo, "branch", "-qD", "feat/p") if "feat/p" in self.branches() else None
            self.feature_adding(name)
            result = self.ship("pr", self.body())
            self.assertEqual(result.returncode, 1, name + result.stdout)
            self.assertIn("`Extraction:` line", result.stdout, name)

    def test_a_recorded_candidate_that_exists_passes(self):
        self.set_state({})
        self.feature_adding(".agents/skills/demo/SKILL.md",
                            "_loose-ends/extraction-candidates/agent-orchestration/demo.md")
        body = self.GOOD + ("\nExtraction: recorded in "
                           "_loose-ends/extraction-candidates/agent-orchestration/demo.md\n")
        result = self.ship("pr", self.body(body), "--title", "feat: x")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(self.creates()), 1)

    def test_a_recorded_candidate_that_does_not_exist_is_refused(self):
        self.set_state({})
        self.feature_adding(".agents/skills/demo/SKILL.md")
        body = self.GOOD + ("\nExtraction: recorded in "
                           "_loose-ends/extraction-candidates/agent-orchestration/gone.md\n")
        result = self.ship("pr", self.body(body))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("does not name an existing file", result.stdout)

    def test_a_recorded_path_outside_the_candidates_folder_is_refused(self):
        self.set_state({})
        self.feature_adding(".agents/skills/demo/SKILL.md")
        body = self.GOOD + "\nExtraction: recorded in .agents/skills/demo/SKILL.md\n"
        result = self.ship("pr", self.body(body))
        self.assertEqual(result.returncode, 1, result.stdout)

    def test_none_with_a_reason_passes(self):
        self.set_state({})
        self.feature_adding(".agents/scripts/demo.py")
        body = self.GOOD + "\nExtraction: none: it only reads this repo's host list\n"
        result = self.ship("pr", self.body(body))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_none_with_a_one_word_reason_is_refused(self):
        self.set_state({})
        self.feature_adding(".agents/scripts/demo.py")
        body = self.GOOD + "\nExtraction: none: n/a\n"
        result = self.ship("pr", self.body(body))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("does not name an existing file", result.stdout)

    def test_an_extraction_line_inside_a_comment_does_not_count(self):
        self.set_state({})
        self.feature_adding(".agents/scripts/demo.py")
        body = self.GOOD + "\n<!-- Extraction: none: only in a comment here -->\n"
        result = self.ship("pr", self.body(body))
        self.assertEqual(result.returncode, 1, result.stdout)

    def test_a_test_file_or_an_unwatched_path_needs_no_line(self):
        self.set_state({})
        self.feature_adding(".agents/scripts/test_demo.py", "flake/scripts/tests/test_x.py",
                            "wiki/page.md", "flake/modules/x.nix")
        result = self.ship("pr", self.body(), "--title", "feat: x")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_changing_an_existing_script_needs_no_line(self):
        self.set_state({})
        git(self.repo, "switch", "-q", "experimental")
        (self.repo / ".agents/scripts").mkdir(parents=True)
        commit(self.repo, ".agents/scripts/old.py")
        git(self.repo, "push", "-q", "origin", "experimental")
        git(self.repo, "switch", "-qc", "feat/p", "origin/experimental")
        commit(self.repo, ".agents/scripts/old.py", "changed\n")
        result = self.ship("pr", self.body())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_face_in_body_refused(self):
        self.set_state({})
        self.local_feature()
        result = self.ship("pr", self.body(self.GOOD + "\nall done ^_^\n"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("kaomoji or text faces", result.stdout)
        self.assertIn("^_^", result.stdout)
        self.assertEqual(self.creates(), [])
        self.assertFalse(self.remote_has("feat/p"))  # nothing pushed either

    def test_edit(self):
        self.set_state({})
        result = self.ship("pr", self.body(), "--edit", "12")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.calls(), [
            "gh api repos/{owner}/{repo}/pulls/12 --jq .head.ref",
            "gh api -X PATCH repos/{owner}/{repo}/pulls/12"
            f" -F body=@{self.t / 'body.md'} --jq .html_url"])

    def test_edit_on_the_head_branch_checks_the_extraction_line(self):
        self.feature_adding(".agents/skills/demo/SKILL.md")
        self.set_state(self.pr("feat/p", git(self.repo, "rev-parse", "HEAD")))
        result = self.ship("pr", self.body(), "--edit", "12")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("`Extraction:` line", result.stdout)
        self.assertEqual([call for call in self.calls() if "PATCH" in call], [])

    def test_edit_from_another_branch_does_not_check_it(self):
        self.feature_adding(".agents/skills/demo/SKILL.md")
        self.set_state(self.pr("feat/other", git(self.repo, "rev-parse", "HEAD")))
        result = self.ship("pr", self.body(), "--edit", "12")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class Commit(Base):
    MSG = "feat: a thing\n\nBody with `backticks` and $(not run).\n"

    def setUp(self):
        super().setUp()
        git(self.repo, "switch", "-qc", "feat/c")
        (self.repo / "a").write_text("a\n")
        (self.repo / "b").write_text("b\n")
        git(self.repo, "add", "a", "b")

    def last(self):
        return git(self.repo, "log", "-1", "--format=%B")

    def committed(self):
        return git(self.repo, "show", "--name-only", "--format=", "HEAD").split()

    def test_trailer_appended_and_pathspec_honoured(self):
        result = self.ship("commit", "--", "a", stdin=self.MSG)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.committed(), ["a"])  # b stays staged, uncommitted
        self.assertIn("b", git(self.repo, "diff", "--cached", "--name-only"))
        body = self.last()
        self.assertIn("`backticks` and $(not run)", body)
        self.assertTrue(body.endswith("\n\nCo-Authored-By: Claude"), body)

    def test_body_line_starting_with_trailer_key_still_gets_trailer(self):
        msg = ("docs: trailers\n\nCo-authored-by: lines are checked in CI"
               " over a PR's own commits.\nThe rest of the body.\n")
        result = self.ship("commit", "a", stdin=msg)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.last().endswith("\n\nCo-Authored-By: Claude"),
                        self.last())

    def test_agent_flag(self):
        result = self.ship("commit", "--agent", "ZCode", "a", stdin=self.MSG)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.last().endswith("Co-Authored-By: ZCode"))

    def test_existing_trailer_kept(self):
        msg = self.MSG + "\nCo-authored-by: opencode\n"
        result = self.ship("commit", "a", stdin=msg)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.last().lower().count("co-authored-by"), 1)
        self.assertNotIn("warning", result.stderr)

    def test_model_email_trailer_warns(self):
        msg = self.MSG + "\nCo-Authored-By: Claude Opus 5 <noreply@anthropic.com>\n"
        result = self.ship("commit", "a", stdin=msg)
        self.assertEqual(result.returncode, 0)
        self.assertIn("warning", result.stderr)

    def test_joins_existing_trailer_block(self):
        msg = "fix: y\n\nwhy.\n\nFixes: #12\n"
        self.assertEqual(ship.with_trailer(msg, "Claude"),
                         "fix: y\n\nwhy.\n\nFixes: #12\nCo-Authored-By: Claude\n")
        self.assertEqual(ship.with_trailer("docs: z\n", "Claude"),
                         "docs: z\n\nCo-Authored-By: Claude\n")

    def test_no_paths_refused(self):
        result = self.ship("commit", stdin=self.MSG)
        self.assertEqual(result.returncode, 1)
        self.assertIn("at least one path", result.stderr)
        result = self.ship("commit", "--", stdin=self.MSG)
        self.assertEqual(result.returncode, 1)

    def test_empty_message_refused(self):
        result = self.ship("commit", "a", stdin="  \n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("empty", result.stderr)

    def test_protected_branches_refused(self):
        for branch_name in ("experimental", "main"):
            git(self.repo, "switch", "-qC", branch_name)
            result = self.ship("commit", "a", stdin=self.MSG)
            self.assertEqual(result.returncode, 1, branch_name)
            self.assertIn(f"refusing to commit on {branch_name}", result.stderr)

    def _commit_only(self, *paths):
        git(self.repo, "-c", "user.email=t@t", "-c", "user.name=t",
            "commit", "-qm", "setup", "--", *paths)

    def test_symlink_replaced_by_directory_refused(self):
        os.symlink("a", self.repo / "l")
        git(self.repo, "add", "l")
        self._commit_only("l")
        head = git(self.repo, "rev-parse", "HEAD")
        (self.repo / "l").unlink()
        (self.repo / "l").mkdir()
        (self.repo / "l" / "f").write_text("x\n")
        result = self.ship("commit", "--", "l", stdin=self.MSG)
        self.assertEqual(result.returncode, 1)
        self.assertIn("changed type", result.stderr)
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), head)
        self.assertIn("b", git(self.repo, "diff", "--cached", "--name-only"))

    def test_trailing_slash_on_ordinary_directory_commits(self):
        (self.repo / "d").mkdir()
        (self.repo / "d" / "f").write_text("x\n")
        git(self.repo, "add", "d")
        self._commit_only("d")
        (self.repo / "d" / "f").write_text("y\n")
        result = self.ship("commit", "--", "d/", stdin=self.MSG)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.committed(), ["d/f"])

    def test_directory_replaced_by_symlink_refused(self):
        (self.repo / "d").mkdir()
        (self.repo / "d" / "f").write_text("x\n")
        git(self.repo, "add", "d")
        self._commit_only("d")
        (self.repo / "d" / "f").unlink()
        (self.repo / "d").rmdir()
        os.symlink("a", self.repo / "d")
        result = self.ship("commit", "--", "d", stdin=self.MSG)
        self.assertEqual(result.returncode, 1)
        self.assertIn("changed type", result.stderr)

    def test_an_untrack_that_the_commit_would_undo_is_refused(self):
        # `git rm --cached` keeps the files, and `git commit -- <path>` takes
        # them from the work tree again (#616).
        (self.repo / "build").mkdir()
        for name in ("caf\u00e9.txt", "out.txt"):
            (self.repo / "build" / name).write_text("x\n")
        git(self.repo, "add", "build")
        self._commit_only("build")
        git(self.repo, "rm", "-rq", "--cached", "build")
        (self.repo / "note").write_text("x\n")
        git(self.repo, "add", "note")
        head = git(self.repo, "rev-parse", "HEAD")
        for cwd, paths in ((self.repo, ("build", "note")),
                           (self.repo / "build", ("out.txt",))):
            with self.subTest(paths=paths):
                result = self.ship("commit", "--", *paths, stdin=self.MSG, cwd=cwd)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("build/out.txt", result.stderr)
                self.assertIn("still on disk", result.stderr)
                self.assertEqual(git(self.repo, "rev-parse", "HEAD"), head)
                self.assertEqual(git(self.repo, "ls-files", "build"), "")
        # A path that is not part of the untrack can still be committed.
        result = self.ship("commit", "--", "note", stdin=self.MSG)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.committed(), ["note"])

    def test_an_untracked_file_that_another_one_resembles_is_refused(self):
        # git shows the pair as a rename, which hides the deletion.
        text = "".join(f"line {number}\n" for number in range(20))
        (self.repo / "old").write_text(text)
        git(self.repo, "add", "old")
        self._commit_only("old")
        git(self.repo, "rm", "-q", "--cached", "old")
        (self.repo / "new").write_text(text)
        git(self.repo, "add", "new")
        result = self.ship("commit", "--", "old", "new", stdin=self.MSG)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("still on disk", result.stderr)

    def test_an_untracked_file_under_a_named_directory_is_refused(self):
        # `git commit -- <directory>` skips the file and exits 0.
        (self.repo / "d").mkdir()
        (self.repo / "d" / "f").write_text("x\n")
        git(self.repo, "add", "d")
        self._commit_only("d")
        (self.repo / "d" / "f").write_text("y\n")
        (self.repo / "d" / "caf\u00e9.md").write_text("x\n")
        head = git(self.repo, "rev-parse", "HEAD")
        for cwd, paths in ((self.repo, ("d",)), (self.repo / "d", ("../d",))):
            with self.subTest(paths=paths):
                result = self.ship("commit", "--", *paths, stdin=self.MSG, cwd=cwd)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("caf\u00e9.md", result.stderr)
                self.assertIn("not tracked", result.stderr)
                self.assertEqual(git(self.repo, "rev-parse", "HEAD"), head)
        # Naming the tracked file says that the other one stays out.
        result = self.ship("commit", "--", "d/f", stdin=self.MSG)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.committed(), ["d/f"])

    def test_an_ignored_file_under_a_named_directory_is_left_out(self):
        (self.repo / "d").mkdir()
        (self.repo / "d" / "f").write_text("x\n")
        (self.repo / "d" / "f.log").write_text("x\n")
        (self.repo / ".git" / "info").mkdir(exist_ok=True)
        (self.repo / ".git" / "info" / "exclude").write_text("*.log\n")
        git(self.repo, "add", "d")
        result = self.ship("commit", "--", "d", stdin=self.MSG)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.committed(), ["d/f"])

    def test_the_current_directory_and_its_parent_commit(self):
        # "z" sorts after "f", so a listing of d starts with a file.
        (self.repo / "d" / "z").mkdir(parents=True)
        (self.repo / "d" / "f").write_text("x\n")
        (self.repo / "d" / "z" / "g").write_text("x\n")
        git(self.repo, "add", "d")
        self._commit_only("d")
        for number, (cwd, path) in enumerate((
                (self.repo / "d", "."), (self.repo / "d" / "z", ".."),
                (self.repo, "."), (self.repo, str(self.repo / "d")))):
            with self.subTest(cwd=cwd, path=path):
                (self.repo / "d" / "f").write_text(f"{number}\n")
                result = self.ship("commit", "--", path, stdin=self.MSG, cwd=cwd)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("d/f", self.committed())

    def test_a_file_replaced_by_the_current_directory_is_refused(self):
        (self.repo / "d").write_text("x\n")
        git(self.repo, "add", "d")
        self._commit_only("d")
        (self.repo / "d").unlink()
        (self.repo / "d").mkdir()
        (self.repo / "d" / "f").write_text("x\n")
        result = self.ship("commit", "--", ".", stdin=self.MSG, cwd=self.repo / "d")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("changed type", result.stderr)

    def test_deletions_and_renames_commit(self):
        for name in ("gone", "before"):
            (self.repo / name).write_text(f"{name}\n")
        git(self.repo, "add", "gone", "before")
        self._commit_only("gone", "before")
        git(self.repo, "rm", "-q", "gone")
        git(self.repo, "mv", "before", "after")
        result = self.ship("commit", "--", "gone", "before", "after",
                           stdin=self.MSG)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.repo, "ls-files", "gone", "before", "after"),
                         "after")

    def test_detached_head_refused(self):
        # ship-land leaves a linked worktree detached; a commit there would
        # belong to no branch.
        git(self.repo, "switch", "-q", "--detach")
        result = self.ship("commit", "a", stdin=self.MSG)
        self.assertEqual(result.returncode, 1)
        self.assertIn("detached HEAD", result.stderr)


if __name__ == "__main__":
    # flake/scripts/parallel_unittest.py: same tests, across processes
    sys.path.insert(0, str(HERE.parents[1] / "flake" / "scripts"))
    import parallel_unittest
    parallel_unittest.main()
