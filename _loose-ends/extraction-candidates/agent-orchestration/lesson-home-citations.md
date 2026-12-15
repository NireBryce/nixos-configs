# lesson-home-citations

_Last modified: 2026-12-15_

- **Source:** `tools/docchecks/skill_lessons.py`, `flake/scripts/tests/test_skill_lessons.py`, `wiki/agent-lessons-learned.md` ("Adding one")
- **General kernel:** when a lessons index names an instruction file as the home of a lesson's rule, that file has to cite the lesson's number, so a reader can reach the incident behind the rule and an edit that drops the rule shows that a lesson depended on it; a lint compares the index's Home fields with the files' citations.
- **Strip/replace:** the `@check` plugin interface, the index entry format (`- **§N** [title](...) — rule. Home: ... Enforced: ...`), the wording the Home field uses to name a skill, and the `§` citation form.
- **Evidence:** the first run (2026-12-15) found two gaps among the skills named as a Home; both were fixed in the same change. Written with a case it must catch and one that runs on the real repo.
- **Depends on:** a lessons index with a Home field per entry (`agent-lessons-learned`).
- **Recorded:** 2026-12-15
