# skill-form-line

_Last modified: 2026-12-27_

helen has the main part since 2026-12-24: its `AGENTS.md` ("Writing a skill") defines
the line, and `tests/test_skills.py` there fails for a shared skill without one. What is
left is the lint for the rest.

- **Source:** `tools/docchecks/skill_form.py`, `flake/scripts/tests/test_skill_form.py`
- **General kernel:** a lint rejects a `**Form:**` line with a value other than procedure, heuristics or reference, a line below the first section, and a second line, and it lists the files with no line as a conversion backlog without failing the run.
- **Strip/replace:** the `@check` plugin interface of the lint host (a check in helen's `checks/` uses only the standard library), and the skill directory layout.
- **Evidence:** a check with fixture tests that includes one run on the real files; three skills converted by 2026-12-15, and a blind comparison of original and converted text found no regression (see `blind-ab-test-for-instructions`).
- **Depends on:** a description rule for instruction files (`new-skill`).
- **Recorded:** 2026-12-15
