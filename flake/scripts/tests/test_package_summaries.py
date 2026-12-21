#!/usr/bin/env python3
"""Fixture test for package_summaries.py: the standard's violations it must
catch, the shapes it must accept, and the output format.

Run: python3 flake/scripts/tests/test_package_summaries.py
"""
import contextlib
import io
import pathlib
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))
import package_summaries  # noqa: E402

MODULE = """# header
{
    homeManager = { pkgs, ... }: {
        # package summary: %s
        home.packages = with pkgs; [ thing ];
    };
}
"""


class ProblemsIn(unittest.TestCase):
    def test_accepts_one_sentence(self):
        self.assertEqual(package_summaries.problems_in("fd -- faster `find` alternative"), [])

    def test_accepts_two_sentences(self):
        text = "kitty -- GPU-based terminal emulator. Installation only, config is elsewhere"
        self.assertEqual(package_summaries.problems_in(text), [])

    def test_period_inside_code_span_is_not_a_sentence_break(self):
        text = "node -- runs `index.js` files. Second sentence here"
        self.assertEqual(package_summaries.problems_in(text), [])

    def test_catches_missing_separator(self):
        self.assertTrue(package_summaries.problems_in("mtr - traceroute and ping"))
        self.assertTrue(package_summaries.problems_in("herdr: agent multiplexer"))

    def test_catches_whitespace_in_name(self):
        self.assertTrue(package_summaries.problems_in("my tool -- does things"))

    def test_catches_three_sentences(self):
        text = "x -- One thing. Another thing. A third thing"
        self.assertIn("more than 2 sentences", package_summaries.problems_in(text))

    def test_catches_url(self):
        text = "x -- a tool https://example.org"
        self.assertTrue(package_summaries.problems_in(text))

    def test_catches_final_period(self):
        self.assertTrue(package_summaries.problems_in("x -- a tool."))

    def test_catches_empty_description(self):
        self.assertTrue(package_summaries.problems_in("x -- "))


class Collect(unittest.TestCase):
    def build_tree(self, files):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = pathlib.Path(directory.name)
        for name, content in files.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(content)
        return root

    def test_rows_and_file_problems(self):
        root = self.build_tree({
            "cat/good.nix": MODULE % "good -- a fine tool",
            "cat/bad.nix": MODULE % "bad - no separator",
            "cat/none.nix": "{ homeManager = _: { }; }\n",
            "cat/defaults.nix": "{ folderIsCategory = false; }\n",
        })
        rows, file_problems = package_summaries.collect(root)
        self.assertEqual([row[0] for row in rows], ["?", "good"])
        self.assertEqual([str(path) for path, _ in file_problems], ["cat/none.nix"])

    def test_check_exit_code(self):
        clean = self.build_tree({"a.nix": MODULE % "a -- fine"})
        dirty = self.build_tree({"a.nix": MODULE % "a - fine"})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(package_summaries.main(["--check", "--root", str(clean)]), 0)
            self.assertEqual(package_summaries.main(["--check", "--root", str(dirty)]), 1)


class Render(unittest.TestCase):
    ROWS = [("zz", "last", None, []), ("a", "first one", None, [])]

    def test_padded_sorted_without_header(self):
        self.assertEqual(package_summaries.render(self.ROWS, tsv=False),
                         ["a   first one", "zz  last"])

    def test_tsv(self):
        self.assertEqual(package_summaries.render(self.ROWS, tsv=True),
                         ["a\tfirst one", "zz\tlast"])

    def test_filter_matches_name_or_description_case_insensitively(self):
        self.assertTrue(package_summaries.matches(self.ROWS[1], ["FIRST"]))
        self.assertFalse(package_summaries.matches(self.ROWS[1], ["last"]))


class RealTree(unittest.TestCase):
    def test_every_package_summary_meets_the_standard(self):
        rows, file_problems = package_summaries.collect(package_summaries.PACKAGES_DIR)
        self.assertEqual(file_problems, [])
        for name, _, path, problems in rows:
            self.assertEqual(problems, [], f"{path} ({name})")


if __name__ == "__main__":
    unittest.main()
