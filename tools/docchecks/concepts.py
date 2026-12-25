"""concepts: the recent-concepts page and the glossary, checked cheaply.

wiki/concepts/recent.md lists newly introduced concepts, newest first,
and is capped at the wiki's long-page word count ([siblings]
required-words). glossary.md takes what overflows, alphabetically. The
format and the rotation live in helen's concepts.py (skill `wiki-concepts`),
imported here rather than copied, so the check and `just wiki-concepts`
can't disagree about what an entry is.

Hard findings (a run fails):
- recent.md over the cap: run `just wiki-concepts rotate`.
- `words` in `[wiki-concepts]` of .helen/config.toml, which `rotate` uses, is
  not the cap.
- an entry missing its date line, definition, `Where:` or `Anchor:`.
- a `Where:` path that doesn't exist, or an anchor found in none of the
  `Where` files: the zero-token relevance check. The concept was renamed,
  moved or removed; fix or delete the entry.
- recent.md out of newest-first order, the glossary out of alphabetical
  order, or one term on both pages.

REVIEW (never fails): entries whose Checked date is REVIEW_DAYS old or
more, and a `_Last swept for new concepts:_` date as old. They say that one of
the two Haiku passes in skill `wiki-concepts` is due, which an agent reports and
runs only when the user's task includes it. No model runs inside the lint, so
CI stays deterministic and free. A missing or future
sweep date is a hard finding.
"""
import datetime
import sys

from factcheck.findings import Finding, at_line
from factcheck.registry import check

SEE = 'skill `wiki-concepts`'
SCRIPTS = '.helen/skills/remote/wiki-concepts/scripts'


def _load(root):
    # The shared parser; see the docstring. It has this file's name, and
    # factcheck puts this directory before `[plugins] paths`, so without this
    # line the import would find this file.
    sys.path.insert(0, str(root / SCRIPTS))
    import concepts
    return concepts


@check('concepts', order=160)
def check_concepts(root, cfg):
    concepts = _load(root)
    today = datetime.date.today()
    findings = []

    def hard(page, message):
        findings.append(Finding('CONCEPTS', page, message, see=SEE))

    pages = {}
    for page in (concepts.RECENT, concepts.GLOSSARY):
        path = root / page
        if not path.exists():
            hard(page, 'missing')
            continue
        text = path.read_text()
        if f'\n{concepts.ENTRIES_HEADING}\n' not in text:
            hard(page, f'no `{concepts.ENTRIES_HEADING}` heading')
        pages[page] = (text, concepts.split_page(text)[1])

    def place(page, words):
        """`page:line` of the first line of the page that starts with
        `words`."""
        text = '\n' + pages[page][0]
        return at_line(page, text[1:], text.index(f'\n{words}'))

    if concepts.RECENT in pages:
        text, entries = pages[concepts.RECENT]
        limit = int(cfg.section('siblings').get('required-words',
                                                concepts.DEFAULT_WORD_LIMIT))
        try:
            used = concepts.read_settings(root)['words']
        except concepts.Refusal as error:
            hard('.helen/config.toml', str(error))
        else:
            if used != limit:
                hard('.helen/config.toml',
                     f'[wiki-concepts] words is {used}, and the cap is {limit} '
                     '([siblings] required-words in factcheck.toml)')
        count = concepts.words(text)
        if count > limit:
            hard(concepts.RECENT,
                 f'{count} words, over the {limit}-word cap: run `just '
                 'wiki-concepts rotate` to move the oldest entries to the '
                 'glossary')
        dates = [entry.introduced or '' for entry in entries]
        if dates != sorted(dates, reverse=True):
            hard(concepts.RECENT,
                 'entries are not newest first by Introduced date')
        swept = concepts.swept_date(text)
        if swept is None:
            hard(concepts.RECENT,
                 'no `_Last swept for new concepts: YYYY-MM-DD_` line')
        else:
            swept_at = place(concepts.RECENT, '_Last swept')
            try:
                swept_on = datetime.date.fromisoformat(swept)
            except ValueError:
                swept_on = None
                hard(swept_at, f'sweep date {swept} is not a real date')
            if swept_on and swept_on > today:
                hard(swept_at, f'sweep date {swept} is in the future')
            elif swept_on and (today - swept_on).days >= concepts.REVIEW_DAYS:
                findings.append(Finding(
                    'CONCEPTS', swept_at,
                    f'last swept for new concepts on {swept}, '
                    f'{concepts.REVIEW_DAYS}+ days ago: the sweep in skill '
                    '`wiki-concepts` is due. Tell the user; run it only when '
                    'the task includes it',
                    review=True))

    if concepts.GLOSSARY in pages:
        terms = [entry.term.casefold()
                 for entry in pages[concepts.GLOSSARY][1]]
        if terms != sorted(terms):
            hard(concepts.GLOSSARY, 'entries are not alphabetical by term')

    seen = {}
    due = []
    for page, (_, entries) in pages.items():
        for entry in entries:
            label = f'`{entry.term}`'
            key = entry.term.casefold()
            where = place(page, entry.raw.rstrip('\n'))
            if key in seen:
                hard(where, f'{label} is also an entry on {seen[key]}')
            seen[key] = page
            problems = entry.problems(today)
            for problem in problems:
                hard(where, f'{label}: {problem}')
            if problems:
                continue
            for missing in concepts.missing_paths(root, entry):
                hard(where, f'{label}: Where path `{missing}` does not exist')
            if not concepts.anchor_found(root, entry):
                hard(where, f'{label}: anchor `{entry.anchor}` is in none of '
                     'its Where files; the concept moved, was renamed or '
                     'is gone')
            if concepts.due(entry, today, concepts.REVIEW_DAYS):
                due.append(entry.term)

    if due:
        findings.append(Finding(
            'CONCEPTS', concepts.RECENT,
            f'{len(due)} concept entries last checked '
            f'{concepts.REVIEW_DAYS}+ days ago ({", ".join(due)}): the '
            'relevance pass in skill `wiki-concepts` is due. Tell the user; run '
            'it only when the task includes it',
            review=True))
    return findings
