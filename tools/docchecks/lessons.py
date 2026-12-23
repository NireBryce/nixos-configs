"""lessons: .agents/lessons-map.toml agrees with the repo.

The map says which lessons, skills and rules files apply to which paths and
commands. This validates it through .agents/hooks/lessons_map.validate,
imported from the hooks directory, NOT copied here. The map's `paths:` glob
semantics is deliberately single-sourced: the lesson-reminder hook, `just
agent lessons` and this check are its three readers, and three copies of the
semantics could disagree about what a rule or a topic selects.

factcheck's bundled `lessons-index` check reads the index page that the
map's numbers come from, and its articles (factcheck.toml `[lessons]`).
"""
import re

from factcheck.findings import Finding
from factcheck.gitfiles import tracked_files
from factcheck.registry import check
from factcheck.checks.rules import RULE_FRONTMATTER, RULE_PATH_ITEM, \
    rule_files

import lessons_map  # from .agents/hooks, by factcheck.toml `[plugins] paths`

ENTRY_NUMBER = re.compile(r'^- \*\*§(\d+)\*\* ', re.M)


def rule_globs(root):
    """{rules filename: [globs]} from each rule file's frontmatter,
    leniently -- check_rules reports a malformed one."""
    out = {}
    base = root / '.agents' / 'rules'
    for path in rule_files(root, '.agents/rules'):
        match = RULE_FRONTMATTER.match(path.read_text())
        lines = match.group(1).splitlines() if match else []
        out[path.relative_to(base).as_posix()] = [
            item.group(1) for item in map(RULE_PATH_ITEM.match, lines) if item]
    return out


@check('lessons', order=150)
def check_lessons(root, cfg):
    page = root / cfg.section('lessons')['page']
    numbers = {int(number) for number
               in ENTRY_NUMBER.findall(page.read_text())}
    # validate() returns plain strings (its module cannot import factcheck);
    # the runner needs Finding objects, so convert here.
    return [Finding(*lessons_map.split_finding(line))
            for line in lessons_map.validate(
                root, tracked_files(root), numbers, rule_globs(root))]
