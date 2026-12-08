#!/usr/bin/env python3
"""Tests for offline_checks.py and the exit-75 contract of with-nix-tools.sh.

The failure these guard against is a hook that quietly checks nothing: the
staged-file checks must fire on a broken file, with-nix-tools.sh must say
"cannot run" (75) rather than "failed" when nix is absent, and the offline
preflight must stay in step with the real one -- a nix-dependent step that
is not named in NEEDS_NIX would fail on every nix-less push, and a name that
no longer exists in preflight is a stale exemption.

Pure stdlib + git; runs in preflight and CI.
"""
import importlib.util
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location(
    "offline_checks", REPO / "flake/scripts/offline_checks.py")
oc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oc)


class StagedChecks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self._repo = oc.REPO
        oc.REPO = self.root
        self.addCleanup(setattr, oc, "REPO", self._repo)

    def problems(self, path, text):
        nix_file = self.root / path
        nix_file.parent.mkdir(parents=True, exist_ok=True)
        nix_file.write_text(text)
        subprocess.run(["git", "-C", str(self.root), "add", path], check=True)
        return oc.check_staged_file(path)

    def test_broken_python_is_caught_and_good_python_passes(self):
        self.assertTrue(self.problems("a.py", "def f(:\n"))
        self.assertEqual(self.problems("b.py", "x = 1\n"), [])

    def test_broken_bash_is_caught(self):
        self.assertTrue(self.problems("a.sh", "if then fi (\n"))
        self.assertTrue(self.problems(".githooks/pre-x", "if [\n"))
        self.assertEqual(self.problems("b.sh", "echo ok\n"), [])

    def test_json_and_toml(self):
        self.assertTrue(self.problems("a.json", "{nope"))
        self.assertEqual(self.problems("b.json", "{}"), [])
        self.assertTrue(self.problems("a.toml", "x = = 1\n"))
        self.assertEqual(self.problems("b.toml", "x = 1\n"), [])

    @unittest.skipUnless(shutil.which("nix-instantiate"), "no nix-instantiate")
    def test_broken_nix_is_caught(self):
        self.assertTrue(self.problems("a.nix", "{ a = ; }"))
        self.assertEqual(self.problems("b.nix", "{ a = 1; }"), [])

    def test_the_index_version_is_checked_not_the_worktree(self):
        self.assertTrue(self.problems("a.py", "def f(:\n"))
        (self.root / "a.py").write_text("x = 1\n")   # fixed, but not re-staged
        self.assertTrue(oc.check_staged_file("a.py"))


class PreflightClassification(unittest.TestCase):
    def setUp(self):
        self.steps = oc.classify(oc.preflight_lines())

    def test_every_needs_nix_entry_is_still_a_preflight_step(self):
        labels = {label for _, label, _ in self.steps}
        stale = sorted(set(oc.NEEDS_NIX) - labels)
        self.assertEqual(stale, [], "NEEDS_NIX names a step preflight no longer runs")

    def test_python_steps_run_and_the_rest_are_skipped_with_a_reason(self):
        for argv, label, reason in self.steps:
            if argv is None:
                self.assertTrue(reason, label)
            else:
                self.assertIsNone(reason)
                self.assertTrue((REPO / label).is_file(), label)

    def test_wiki_lint_step_is_the_factcheck_wrapper_skipped_offline(self):
        # factcheck comes from the flake input, so the offline preflight
        # cannot run the wiki lint: the wrapper is a known non-python step
        # with its own stated reason, never a silent drop.
        lint = [(argv, label, reason) for argv, label, reason in self.steps
                if label.startswith("flake/scripts/factcheck.sh")]
        self.assertEqual(len(lint), 1)
        self.assertIsNone(lint[0][0])
        self.assertIn("flake input", lint[0][2])

    def test_wiki_lint_skips_without_the_tool_and_runs_with_it(self):
        which = shutil.which
        try:
            shutil.which = lambda name: None if name == "factcheck" \
                else which(name)
            self.assertIsNone(oc.run_wiki_lint())
        finally:
            shutil.which = which
        if not shutil.which("factcheck"):
            self.skipTest("factcheck not on PATH -- dev-shell runs cover it")
        self.assertEqual(oc.run_wiki_lint(), [])

    def test_no_unsubstituted_recipe_parameter_reaches_a_step(self):
        # `just short-names` (a `*args` recipe) once ran as
        # `short_names.py {{args}}` and failed on its usage check.
        for argv, label, _ in self.steps:
            for arg in argv or []:
                self.assertNotIn("{{", arg, label)

    def test_orphan_gate_is_skipped_offline_with_its_reason(self):
        # nix is present in a cloud container but cannot fetch the inputs,
        # so the test's own `which nix` guard lets it run and fail (#617).
        gate = [(argv, reason) for argv, label, reason in self.steps
                if label == "flake/scripts/tests/test_orphan_gate.py"]
        self.assertEqual(len(gate), 1)
        self.assertIsNone(gate[0][0])
        self.assertIn("fetch the flake inputs", gate[0][1])

    def test_something_actually_runs(self):
        self.assertGreater(sum(1 for argv, _, _ in self.steps if argv), 5)


def load_mirror():
    spec = importlib.util.spec_from_file_location(
        "preflight_mirror", REPO / "flake/scripts/tests/test_preflight_mirror.py")
    mirror = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mirror)
    return mirror


class Unsubstituted(unittest.TestCase):
    """test_preflight_mirror.unsubstituted(): `{{...}}` that just would
    substitute but preflight-brief.py or offline_checks.py would not."""

    def problems(self, step_runs, justfile=""):
        return load_mirror().unsubstituted(step_runs, justfile.splitlines())

    def test_placeholder_in_preflights_own_step(self):
        problems = self.problems(["python3 {{scripts}}/tests/test_x.py"])
        self.assertEqual([reader for reader, _ in problems],
                         ["preflight-brief.py (verbatim)"])

    def test_unknown_variable_in_a_called_recipe(self):
        problems = self.problems(
            ["just build-x"],
            "build-x:\n"
            "    python3 flake/scripts/x.py {{host}}\n")
        self.assertEqual(problems, [("offline_checks.py (via expand)",
                                     "python3 flake/scripts/x.py {{host}}")])

    def test_known_subs_and_empty_variadics_pass(self):
        self.assertEqual(self.problems(
            ["just names", "just more"],
            "names *args:\n"
            "    python3 {{scripts}}/names.py {{args}}\n"
            "\n"
            "more +paths:\n"
            "    python3 {{flake}}/more.py {{paths}}\n"), [])

    def test_the_real_steps_and_justfile_are_clean(self):
        sys.path.insert(0, str(REPO / "flake" / "scripts"))
        import preflight_steps
        step_runs = [step["run"] for step in preflight_steps.load()]
        self.assertEqual(
            load_mirror().unsubstituted(
                step_runs, (REPO / ".justfile").read_text().splitlines()), [])


class RunsTheEngine(unittest.TestCase):
    """The `preflight` recipe must run preflight-brief.py, or the steps file
    is never read."""

    def test_the_real_recipe_does(self):
        self.assertTrue(load_mirror().runs_the_engine(
            (REPO / ".justfile").read_text().splitlines()))

    def test_a_recipe_that_lists_steps_itself_does_not(self):
        self.assertFalse(load_mirror().runs_the_engine(
            ["preflight:", "    @just wiki-lint", "    @just check"]))

    def test_a_mention_outside_the_recipe_does_not_count(self):
        self.assertFalse(load_mirror().runs_the_engine(
            ["# preflight-brief.py runs this", "preflight:", "    @just lint"]))


class StepEnvironment(unittest.TestCase):
    def test_steps_do_not_inherit_the_hooks_repository_variables(self):
        # Hooks export these; a step that ran `git init` or `git commit`
        # with them set would act on the real repository.
        probe = "import os; print(os.environ.get('GIT_DIR'), os.environ.get('GIT_INDEX_FILE'))"
        old = {name: os.environ.get(name) for name in ("GIT_DIR", "GIT_INDEX_FILE")}
        os.environ["GIT_DIR"] = "/nonexistent/.git"
        os.environ["GIT_INDEX_FILE"] = "/nonexistent/index"
        try:
            rc, out = oc.run_one([sys.executable, "-c", probe])
        finally:
            for name, value in old.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        self.assertEqual((rc, out.strip()), (0, "None None"))


class WithNixToolsContract(unittest.TestCase):
    def test_exits_75_when_there_is_neither_the_tools_nor_nix(self):
        script = REPO / "flake/scripts/with-nix-tools.sh"
        bash = shutil.which("bash")
        with tempfile.TemporaryDirectory() as directory:
            env = {"PATH": directory}      # an empty directory: no statix, no nix
            result = subprocess.run([bash, str(script), ".", "true"], env=env,
                               capture_output=True, text=True)
        self.assertEqual(result.returncode, 75, result.stderr)

    def test_passes_the_commands_own_status_through_when_tools_exist(self):
        script = REPO / "flake/scripts/with-nix-tools.sh"
        bash = shutil.which("bash")
        with tempfile.TemporaryDirectory() as directory:
            for tool in ("statix", "deadnix"):
                tool_path = pathlib.Path(directory, tool)
                tool_path.write_text("#!/bin/sh\n")
                tool_path.chmod(0o755)
            env = {"PATH": f"{directory}:{os.path.dirname(bash)}:/usr/bin:/bin"}
            result = subprocess.run([bash, str(script), ".", "sh", "-c", "exit 3"],
                               env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 3, result.stderr)


if __name__ == "__main__":
    unittest.main()
