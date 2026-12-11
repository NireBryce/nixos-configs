#!/usr/bin/env python3
"""preflight_steps.expand on a synthetic justfile: nested recipes, the
substitutions, variadic parameters, comments, and a recipe cycle.

The real .justfile is covered by test_preflight_mirror.py; these cases pin
the reader's own rules, so a change to it fails here and not only as a
puzzling mirror-test message.
"""
import pathlib
import sys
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


if __name__ == "__main__":
    unittest.main()
