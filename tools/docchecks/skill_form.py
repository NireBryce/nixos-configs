"""skill-form: the `**Form:**` line each SKILL.md carries under its H1.

The line says how the skill is meant to be read: `procedure` (follow it
top to bottom; any branching happens once, in a router at the start, and
each branch is its own numbered runbook), `heuristics` (the next step
depends on what the previous one found, so the reader decides) or
`reference` (independent sections looked up by trigger, with no order and
no chain of decisions). A person doing a skill by hand, because the agent
broke, needs this before they start. Rules and the choice test: skill
`new-skill`.

Hard findings (a run fails):
- FORM VALUE: the value is not `procedure`, `heuristics` or `reference`.
- FORM PLACEMENT: the line sits after the first `## ` heading. It belongs
  between the H1 and that heading, next to `**Needs:**`.
- FORM DUPLICATE: more than one `**Form:**` line.

REVIEW (never fails):
- FORM MISSING: a skill with no `**Form:**` line. Most skills predate the
  line, so this lists the conversion targets without breaking the run;
  skill `boyscouting-skills` works through them.

Only prose lines count: an example inside a fenced block is documentation,
not the skill's own line.
"""
import re

from factcheck.findings import Finding
from factcheck.registry import check

FORM_LINE = re.compile(r'^\*\*Form:\*\*[ \t]*(.*)$')
FORMS = ('procedure', 'heuristics', 'reference')
SEE = 'skill `new-skill`'


def prose_lines(text):
    """(line number, line) for each line outside a fenced code block."""
    fence = None
    for number, line in enumerate(text.split('\n'), 1):
        stripped = line.lstrip()
        if fence is None and stripped.startswith(('```', '~~~')):
            fence = stripped[:3]
            continue
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue
        yield number, line


@check('skill-form', order=55)
def check_skill_form(root, cfg):
    skills_dirs = cfg.section('skills').get('dirs', ['.agents/skills'])
    skills_dir = root / skills_dirs[0]
    if not skills_dir.exists():
        return []
    findings = []
    for path in sorted(skills_dir.glob('*/SKILL.md')):
        rel = str(path.relative_to(root))
        text = path.read_text()
        body = text.split('---', 2)[2] if text.startswith('---') else text
        lines_before = text[:len(text) - len(body)].count('\n')
        seen_h2 = False
        forms = []
        for number, line in prose_lines(body):
            if line.startswith('## '):
                seen_h2 = True
            match = FORM_LINE.match(line)
            if match:
                forms.append((match.group(1).strip(), seen_h2,
                              f'{rel}:{lines_before + number}'))
        if not forms:
            findings.append(Finding(
                'FORM MISSING', rel,
                "no **Form:** line -- add `**Form:** procedure`, "
                "`**Form:** heuristics` or `**Form:** reference` under the H1",
                review=True, see=SEE))
            continue
        if len(forms) > 1:
            findings.append(Finding(
                'FORM DUPLICATE', forms[1][2],
                f"{len(forms)} **Form:** lines; a skill has one", see=SEE))
        for value, after_h2, where in forms:
            if after_h2:
                findings.append(Finding(
                    'FORM PLACEMENT', where,
                    "the **Form:** line belongs between the H1 and the "
                    "first '## ' heading", see=SEE))
            if value not in FORMS:
                findings.append(Finding(
                    'FORM VALUE', where,
                    f"**Form:** '{value}' -- not one of {list(FORMS)}",
                    see=SEE))
    return findings
