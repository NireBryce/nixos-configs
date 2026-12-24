"""skill-lessons: a skill that is a lesson's Home has to cite the lesson.

An entry in wiki/agent-lessons-learned.md names where its rule lives in a
`Home:` field ("Home: skill `new-homelab-service` §8; AGENTS.md ..."). A
skill named there carries the rule, so a reader of the skill needs to be
able to find the lesson behind it: the skill cites it as `§N`. Without the
citation the rule has no link back to its incident, and a later edit can
drop the rule without anyone noticing that a lesson depended on it.

Hard finding (a run fails):
- LESSON CITE: lesson §N names skill `x` in its Home field, and
  .agents/skills/x/SKILL.md does not cite §N anywhere. A citation is `§N`,
  or a list such as `§§36, 37` or `§36 and §37`.

A skill copied from hellen cannot cite this repo's lessons, so its citations
go in `.hellen/skills/extensions/<name>.md`, and the check reads both files.

Only the Home field counts, and only a backticked name after the word
"skill". Other mentions of a skill in an entry's rule text are not claims
that the skill carries the rule.
"""
import re

from factcheck.findings import Finding
from factcheck.registry import check

PAGE = 'wiki/agent-lessons-learned.md'
SEE = 'skill `new-skill`'
EXTENSIONS = '.hellen/skills/extensions'
ENTRY = re.compile(r'^- \*\*§(\d+)\*\* \[([^\]]+)\]\([^)]+\) — (.+)$')
HOME = re.compile(r'Home:\s*(.*?)\s*Enforced:', re.S)
HOME_SKILL = re.compile(r'skills? `([a-z][a-z0-9-]*)`')
CITATION = re.compile(r'§§?\s*(\d+(?:\s*(?:,|and|&)\s*§?\s*\d+)*)')
NUMBER = re.compile(r'\d+')


def lesson_homes(text):
    """{skill: [(lesson number, title)]} for each skill an entry names as
    its Home."""
    homes = {}
    for line in text.splitlines():
        entry = ENTRY.match(line)
        if not entry:
            continue
        home = HOME.search(entry.group(3))
        if not home:
            continue
        for skill in HOME_SKILL.findall(home.group(1)):
            homes.setdefault(skill, []).append(
                (int(entry.group(1)), entry.group(2)))
    return homes


def cited_lessons(text):
    """The set of lesson numbers a text cites."""
    cited = set()
    for group in CITATION.findall(text):
        cited.update(int(number) for number in NUMBER.findall(group))
    return cited


@check('skill-lessons', order=57)
def check_skill_lessons(root, cfg):
    page = root / PAGE
    if not page.exists():
        return []
    skills_dirs = cfg.section('skills').get('dirs', ['.agents/skills'])
    skills_dir = root / skills_dirs[0]
    findings = []
    for skill, lessons in sorted(lesson_homes(page.read_text()).items()):
        path = skills_dir / skill / 'SKILL.md'
        if not path.exists():
            continue
        cited = cited_lessons(path.read_text())
        extension = root / EXTENSIONS / f'{skill}.md'
        if extension.exists():
            cited |= cited_lessons(extension.read_text())
        for number, title in lessons:
            if number not in cited:
                findings.append(Finding(
                    'LESSON CITE', str(path.relative_to(root)),
                    f"§{number} ({title}) names this skill as its Home, but "
                    f"the skill never cites §{number}", see=SEE))
    return findings
