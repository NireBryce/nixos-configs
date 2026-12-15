# skill-step-citations

_Last modified: 2026-12-15_

- **Source:** `tools/docchecks/skill_refs.py`, `flake/scripts/tests/test_skill_refs.py`, `.agents/skills/new-skill/SKILL.md` ("Citing another skill's step")
- **General kernel:** a citation of another instruction file's step by number ("`x` step N") is resolved by a lint against that file's numbered steps, and may carry the step's name in quotes, whose words must appear in the heading, which catches a renumbering that left a different step at the same number.
- **Strip/replace:** the `@check` plugin interface, the skill directory layout, the extra source (`AGENTS.md`), the three citation shapes, and the choice to read parentheses as commentary and quotes as the assertion.
- **Evidence:** a stale citation (a skill pointing at a step that had moved) found by hand on 2026-12-15, and the lint failing on its own documentation example the moment a step was renamed.
- **Depends on:** `skill-form-line` is independent; needs numbered steps in the cited files.
- **Recorded:** 2026-12-15
