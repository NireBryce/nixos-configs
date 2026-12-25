"""skill-refs: "`skill` step N" references checked against that skill's steps.

A skill cites another skill's step by number ("`ship` step 1", "step 8 of
`new-homelab-service`"). Renumbering the target leaves the citation
pointing at a different step, or at none, and nothing notices. This check
resolves each citation of an existing skill against the numbered steps in
that skill's SKILL.md.

A skill's steps are its numbered headings (`### 5. Title`, `## 0. Title`).
A skill with no numbered headings falls back to its top-level numbered list
items. Citations are read from every SKILL.md and from AGENTS.md; fenced
blocks are skipped.

Hard findings (a run fails):
- STEP REF: the cited skill has no step with that number.
- STEP REF HEADING: the citation names the step in double quotes, for
  example `new-homelab-service` step 5 "prefix question", and the words are
  not all in that step's heading. This catches a renumbering that left a
  valid but different step at the same number. Parentheses are not read:
  existing citations use them for commentary.

Only a citation that names an existing skill in backticks counts, so a
skill's own "step 3" and a command in backticks are never read as one.
"""
import re

from factcheck.findings import Finding
from factcheck.registry import check

SEE = 'skill `new-skill`'
NAME = r'`(?P<skill>[a-z][a-z0-9-]*)`'
STEP = r'steps?\s+(?P<number>\d+)(?:\s*"(?P<words>[^"\n]+)")?'
CITE_AFTER = re.compile(NAME + r',?\s+' + STEP)
CITE_BEFORE = re.compile(STEP + r'\s+of\s+' + NAME)
NUMBERED_HEADING = re.compile(r'^#{2,4}\s+(\d+)[.:)]?\s+(.*)$')
NUMBERED_ITEM = re.compile(r'^(\d+)\.\s+(.*)$')
WORD = re.compile(r'[a-z0-9]+')


def prose_text(text):
    """The text with fenced code blocks blanked, line structure kept."""
    fence = None
    lines = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if fence is None and stripped.startswith(('```', '~~~')):
            fence = stripped[:3]
            lines.append('')
            continue
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            lines.append('')
            continue
        lines.append(line)
    return '\n'.join(lines)


def skill_steps(text):
    """{step number: heading text} for one SKILL.md body."""
    body = text.split('---', 2)[2] if text.startswith('---') else text
    headings = {}
    items = {}
    for line in prose_text(body).splitlines():
        heading = NUMBERED_HEADING.match(line)
        if heading:
            headings.setdefault(int(heading.group(1)), heading.group(2))
            continue
        item = NUMBERED_ITEM.match(line)
        if item:
            items.setdefault(int(item.group(1)), item.group(2))
    return headings or items


def citations(text):
    """(skill, number, words, line number) for each citation in the prose."""
    prose = prose_text(text)
    found = []
    for pattern in (CITE_AFTER, CITE_BEFORE):
        for match in pattern.finditer(prose):
            line = prose.count('\n', 0, match.start()) + 1
            found.append((match.group('skill'), int(match.group('number')),
                          match.group('words'), line))
    return found


@check('skill-refs', order=56)
def check_skill_refs(root, cfg):
    skills_dirs = cfg.section('skills').get('dirs', ['.agents/skills'])
    skills_dir = root / skills_dirs[0]
    if not skills_dir.exists():
        return []
    steps = {path.parent.name: skill_steps(path.read_text())
             for path in sorted(skills_dir.glob('*/SKILL.md'))}
    sources = sorted(skills_dir.glob('*/SKILL.md'))
    agents = root / 'AGENTS.md'
    if agents.exists():
        sources.append(agents)

    findings = []
    for path in sources:
        rel = str(path.relative_to(root))
        for skill, number, words, line in citations(path.read_text()):
            if skill not in steps:
                continue
            if skill == path.parent.name:
                continue
            where = f'{rel}:{line}'
            heading = steps[skill].get(number)
            if heading is None:
                findings.append(Finding(
                    'STEP REF', where,
                    f"`{skill}` has no step {number} (its steps: "
                    f"{sorted(steps[skill]) or 'none numbered'})", see=SEE))
                continue
            if words:
                missing = [word for word in WORD.findall(words.lower())
                           if word not in heading.lower()]
                if missing:
                    findings.append(Finding(
                        'STEP REF HEADING', where,
                        f"`{skill}` step {number} is '{heading}', which "
                        f"lacks {missing} from the citation", see=SEE))
    return findings
