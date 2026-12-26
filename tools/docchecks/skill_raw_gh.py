"""skill-raw-gh: no skill tells an agent to print other accounts' text raw.

The repo is public, so anyone can comment on a PR or issue, and a CI log
carries text from every tool in the build. Such text is data, read through a
fence (wiki/llm-aided-dev/untrusted-text.md). A skill that says to run
`gh pr view <n> --comments`, `gh issue view <n>`, `gh api .../comments`,
`.../reviews` or `.../issues`, or `gh run view <run> --log-failed` hands that
text to the agent unfenced, and the post-tool hook only warns after the
output has been read.

Hard finding (a run fails):
- RAW GH: a line in a SKILL.md that runs one of those commands without going
  through a reader that fences it. A line is cleared by naming
  `just agent gh-text` (a PR's or issue's text), `just agent untrusted`
  (pipe any output through it) or `just threads`.

Structured reads that print no free text (`gh pr view <n> --json state`) are
not flagged. Neither is a name in the output of `--jq`, as in
`{issues: .has_issues}`.
"""
import re

from factcheck.findings import Finding
from factcheck.registry import check

SEE = 'skill `new-skill`'
RAW = re.compile(
    r'gh (?:pr view[^\n`]*--comments'
    r'|issue view'
    r'|api [^\n`]*(?<!\w)(?:comments|reviews|issues)(?!\w|:)'
    r'|run view[^\n`]*--log)')
FENCED = re.compile(r'gh-text|untrusted|just threads')


@check('skill-raw-gh', order=58)
def check_skill_raw_gh(root, cfg):
    skills_dirs = cfg.section('skills').get('dirs', ['.agents/skills'])
    skills_dir = root / skills_dirs[0]
    if not skills_dir.exists():
        return []
    findings = []
    for path in sorted(skills_dir.glob('*/SKILL.md')):
        for number, line in enumerate(path.read_text().splitlines(), 1):
            match = RAW.search(line)
            if match and not FENCED.search(line):
                findings.append(Finding(
                    'RAW GH', f'{path.relative_to(root)}:{number}',
                    f"`{match.group(0)}` prints other accounts' text raw -- "
                    "read it with `just agent gh-text pr|issue <n>` or pipe "
                    "it through `just agent untrusted --source NAME`",
                    see=SEE))
    return findings
