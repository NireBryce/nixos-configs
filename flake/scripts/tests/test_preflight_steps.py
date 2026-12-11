#!/usr/bin/env python3
"""preflight_steps: expand on a synthetic justfile (nested recipes, the
substitutions, variadic parameters, comments, a recipe cycle) and load on
synthetic steps files (defaults, and each way a typo must be refused).

The real .justfile and steps file are covered by test_preflight_mirror.py;
these cases pin the reader's own rules, so a change to it fails here and not
only as a puzzling mirror-test message.
"""
import pathlib
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "flake" / "scripts"))
import preflight_steps  # noqa: E402

JUSTFILE = """\
# a comment before the recipe
preflight:
    # a comment inside it
    @python3 flake/scripts/a.py
    @just child
    @just takes-args
    @flake/scripts/{{user}}-note.sh

child:
    #!/usr/bin/env bash
    python3 {{scripts}}/b.py
    cd {{flake}} && python3 scripts/c.py

takes-args *args:
    python3 flake/scripts/d.py {{args}}

unrelated:
    echo not in preflight
""".splitlines()


class Expand(unittest.TestCase):
    def test_expands_nested_recipes_in_order_and_skips_comments(self):
        steps = preflight_steps.expand("preflight", JUSTFILE)
        self.assertEqual(steps, [
            "python3 flake/scripts/a.py",
            "python3 flake/scripts/b.py",
            "cd flake && python3 scripts/c.py",
            "python3 flake/scripts/d.py",
            "flake/scripts/elly-note.sh",
        ])

    def test_a_recipe_not_called_is_not_included(self):
        steps = preflight_steps.expand("preflight", JUSTFILE)
        self.assertNotIn("echo not in preflight", steps)

    def test_variadic_parameter_expands_to_nothing(self):
        self.assertEqual(preflight_steps.expand("takes-args", JUSTFILE),
                         ["python3 flake/scripts/d.py"])

    def test_a_cycle_stops_with_a_message(self):
        cycle = ["preflight:", "    @just preflight"]
        with self.assertRaises(SystemExit) as caught:
            preflight_steps.expand("preflight", cycle)
        self.assertIn("deeper than 10", str(caught.exception))

    def test_an_unknown_variable_is_left_for_the_caller_to_find(self):
        steps = preflight_steps.expand(
            "preflight", ["preflight:", "    @python3 x.py {{mystery}}"])
        self.assertEqual(steps, ["python3 x.py {{mystery}}"])


class Load(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "steps.toml"
            path.write_text(text)
            return preflight_steps.load(path)

    def failure(self, text):
        with self.assertRaises(SystemExit) as caught:
            self.load(text)
        return str(caught.exception)

    def test_defaults_and_order(self):
        steps = self.load('steps = [ { run = "b" }, { run = "a", group = "nix",'
                          ' serial_last = true } ]\n')
        self.assertEqual(steps, [
            {"run": "b", "serial_last": False, "group": None},
            {"run": "a", "serial_last": True, "group": "nix"}])

    def test_an_unknown_key_is_named(self):
        message = self.failure('steps = [ { run = "a", gruop = "nix" } ]\n')
        self.assertIn("gruop", message)
        self.assertIn("step 1", message)

    def test_a_step_without_run_is_refused(self):
        self.assertIn("run", self.failure('steps = [ { group = "nix" } ]\n'))
        self.assertIn("run", self.failure('steps = [ { run = "  " } ]\n'))

    def test_the_same_command_twice_is_refused(self):
        message = self.failure('steps = [ { run = "a" }, { run = "a " } ]\n')
        self.assertIn("more than once", message)

    def test_a_bad_group_name_is_refused(self):
        self.assertIn("group", self.failure('steps = [ { run = "a", group = "Nix-1" } ]\n'))

    def test_serial_last_must_be_a_boolean(self):
        self.assertIn("serial_last",
                      self.failure('steps = [ { run = "a", serial_last = "yes" } ]\n'))

    def test_no_steps_and_bad_toml_are_refused(self):
        self.assertIn("no `steps`", self.failure("other = 1\n"))
        self.assertIn("no `steps`", self.failure("steps = []\n"))
        self.assertIn("cannot read", self.failure("steps = [ { run = \n"))

    def test_a_missing_file_is_refused(self):
        with self.assertRaises(SystemExit) as caught:
            preflight_steps.load("/nonexistent/steps.toml")
        self.assertIn("cannot read", str(caught.exception))

    def test_the_real_steps_file_loads_and_lists_the_anchor_steps(self):
        runs = [step["run"] for step in preflight_steps.load()]
        for anchor in ("just wiki-lint", "just check", "just guards-test"):
            self.assertIn(anchor, runs)


if __name__ == "__main__":
    unittest.main()
