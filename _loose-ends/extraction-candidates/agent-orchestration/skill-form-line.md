# skill-form-line

_Last modified: 2026-12-15_

- **Source:** `.agents/skills/new-skill/SKILL.md` ("The `**Form:**` line"), `tools/docchecks/skill_form.py`, `flake/scripts/tests/test_skill_form.py`
- **General kernel:** each instruction file states in one line whether it is a procedure (steps in a fixed order, so a person can follow it top to bottom when the agent fails), heuristics (the next step depends on what the last one found) or reference (independent sections looked up by trigger); a lint rejects any other value, a misplaced line and a duplicate, and lists the files with no line as a conversion backlog without failing the run.
- **Strip/replace:** the `@check` plugin interface of the lint host, the skill directory layout, the neighbouring `**Needs:**` tag, and the dated decision (the agent writing the skill chooses, per skill, not per step).
- **Evidence:** a dated user decision (2026-12-14); a check with fixture tests that includes one run on the real files; three skills converted and a blind comparison of original and converted text found no regression (see `blind-ab-test-for-instructions`).
- **Depends on:** a lint host that can load a repo-local check, and a description rule for instruction files (`new-skill`).
- **Recorded:** 2026-12-15
