#!/usr/bin/env python3
"""Tests for the module-diagram step in rebuild.sh.

Every `build`, `boot` and `switch` redraws the committed module-layout
diagram by running `wiki/meta/scripts/wiki_gen.py --diagram <repo-root>`,
where the repo root is the parent of the flake directory. The step is
best-effort: a failing generator prints one line and the rebuild still runs
and keeps nh's exit status. A checkout without the generator skips the step.

`nix` and `nh` are stubs on PATH (nix answers the darwin check "no" and fails
any other eval; nh exits with STUB_NH_STATUS), and the generator is a stub
that records its arguments, so nothing real is drawn.

Skips off Linux, where rebuild.sh refuses a NixOS host. Pure stdlib.
"""
import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "rebuild.sh"
FAILURE_LINE = "module diagram not redrawn"


@unittest.skipUnless(platform.system() == "Linux", "rebuild.sh needs Linux")
class RebuildDiagram(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "repo"
        self.flake = self.repo / "flake"
        self.flake.mkdir(parents=True)
        self.calls = Path(self.tmp.name) / "generator-calls"
        bindir = Path(self.tmp.name) / "bin"
        bindir.mkdir()
        (bindir / "nix").write_text(
            "#!/usr/bin/env bash\n"
            'case "$*" in\n'
            "    *darwinConfigurations*) echo no ;;\n"
            "    *) exit 1 ;;\n"
            "esac\n")
        (bindir / "nh").write_text(
            '#!/usr/bin/env bash\nexit "${STUB_NH_STATUS:-0}"\n')
        for stub in ("nix", "nh"):
            (bindir / stub).chmod(0o755)
        self.home = Path(self.tmp.name) / "home"
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home),
                        PATH=f"{bindir}:{os.environ['PATH']}",
                        GENERATOR_CALLS=str(self.calls))

    def add_generator(self, exit_status):
        generator = self.repo / "wiki" / "meta" / "scripts" / "wiki_gen.py"
        generator.parent.mkdir(parents=True)
        generator.write_text(
            "import os, sys\n"
            "with open(os.environ['GENERATOR_CALLS'], 'a') as log:\n"
            "    log.write(' '.join(sys.argv[1:]) + '\\n')\n"
            f"sys.exit({exit_status})\n")

    def rebuild(self, action, **extra_env):
        return subprocess.run(
            [str(SCRIPT), action, str(self.flake), "nire-test"],
            capture_output=True, text=True,
            env=dict(self.env, **extra_env))

    def test_every_action_redraws_from_the_repo_root(self):
        self.add_generator(0)
        for action in ("build", "boot", "switch"):
            with self.subTest(action=action):
                result = self.rebuild(action)
                self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls.read_text().splitlines(),
                         [f"--diagram {self.repo}"] * 3)

    def test_a_failing_generator_does_not_stop_the_rebuild(self):
        self.add_generator(1)
        result = self.rebuild("build")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(FAILURE_LINE, result.stderr)

    def test_a_failing_generator_keeps_nh_exit_status(self):
        self.add_generator(1)
        result = self.rebuild("switch", STUB_NH_STATUS="3")
        self.assertEqual(result.returncode, 3)

    def test_without_the_generator_the_step_is_skipped_silently(self):
        result = self.rebuild("build")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(FAILURE_LINE, result.stderr)
        self.assertFalse(self.calls.exists())


if __name__ == "__main__":
    unittest.main()
