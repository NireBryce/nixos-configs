"""The membership checks: a category's "Imported by" prose and its Index-
table cell must name every host that actually imports the category, and a
host named there must actually import it (or be phrased as an exclusion).

The exclusion-cue heuristic is deliberately narrow, and the narrowness is
the point: prose legitimately names a host to say it does NOT import the
category, and this wiki does that constantly and on purpose ("cube only
(not durandal)", "Confirmed not to move durandal, tenacity or
lysithea"). Flagging every such mention produced 25 findings that were
every one of them correct prose -- exactly the volume that trains a
reader to skim past the one real stale inclusion. Only a mention with no
exclusion or indirect-path cue in its own clause is flagged; a clause is
bounded by punctuation, blank line, or table pipe -- a bare newline is
NOT a boundary, because this wiki hard-wraps prose, and treating the wrap
as a break once left `tenacity or lysithea` looking unexcused (12 of
those 25 findings).
"""
import re

from factcheck.checks.counts import NUMWORD
from factcheck.findings import Finding, at_line
from factcheck.registry import check

import tree

SEE = ("an import list the tree stopped agreeing with: re-read the page "
       "against the host's actual includes")

EXCLUSION_CUE = re.compile(
    r"\b(?:not|never|neither|nor|without|exclude[sd]?|excluded|absent|"
    r"absence)\b", re.I)
# "reaches lysithea via `ellyHomeManager`" -- a true statement about a
# different mechanism, not a claim of direct import.
INDIRECT_CUE = re.compile(r"\bvia\b", re.I)
_CLAUSE_SPLIT = re.compile(r'(?:[.;]\s+|\n\s*\n|\|)')
IMPORTED_BY_HEADING = re.compile(r'^##\s+Imported by\s*$', re.M)
NEXT_HEADING = re.compile(r'^##\s+', re.M)
INDEX_HEADING = re.compile(r'^##\s+Index\s*$', re.M)
# One Index table row: `| [name](link) | dir | class | imported-by |`. The
# name comes from the link TEXT, not its target -- shell-config's row links
# to `shell-config/00-INDEX.md`, not `shell-config.md`.
INDEX_ROW = re.compile(
    r'^\|\s*\[(?P<name>[\w-]+)\]\([^)]*\)\s*\|(?P<dir>[^|]*)\|'
    r'(?P<cls>[^|]*)\|(?P<imp>[^|]*)\|\s*$', re.M)

CAT_PAGES = 'wiki/config-structure/categories'
CLASS_LABEL = 'NixOS'
INDEX_PAGE = CAT_PAGES + '/00-INDEX.md'


def _blanket_phrase(count, tail):
    """'all four hosts' / 'All three NixOS hosts' -- a page may claim
    blanket coverage instead of naming every host. Two phrases because
    they cover different sets: the class phrase covers NixOS-class hosts
    only. N is the roster's own count, so a phrase that went stale when a
    host was added covers nothing and the unnamed hosts are reported --
    the finding that sends the page to be renumbered."""
    spelled = [word for word, number in NUMWORD.items() if number == count] + [str(count)]
    return re.compile(rf'\ball\s+(?:{"|".join(spelled)})\s+{tail}\b', re.I)


def _clauses_mentioning(section, host):
    """(offset of the host's name in `section`, clause) for each clause
    that names `host`."""
    start = 0
    for end, next_start in [*(match.span() for match
                              in _CLAUSE_SPLIT.finditer(section)),
                            (len(section), len(section))]:
        clause = section[start:end]
        if host in clause:
            yield start + clause.index(host), clause
        start = next_start


def imported_by_findings(path, text, span, named_at, category, hosts,
                         shorts, nixos):
    """Shared by check_imports (a page's own section) and check_table (one
    cell) -- same heuristic, same two shapes. `span` is where the hosts are
    named in `text`, the page at `path`. A host that is missing there is
    reported at offset `named_at`, the section's heading or the row."""
    section = text[slice(*span)]
    findings = []
    covered = set()
    if _blanket_phrase(len(nixos), CLASS_LABEL + r'\s+hosts').search(section):
        covered |= nixos
    if _blanket_phrase(len(shorts), r'hosts').search(section):
        covered |= set(shorts)
    for host in hosts - covered:
        if host not in section:
            findings.append(Finding(
                'MISSING', at_line(path, text, named_at),
                f"'{category}' is imported by '{host}' but the host isn't "
                f"named in Imported by", see=SEE))
    for host in shorts:
        if host not in hosts:
            for offset, clause in _clauses_mentioning(section, host):
                if EXCLUSION_CUE.search(clause) or INDIRECT_CUE.search(clause):
                    continue
                findings.append(Finding(
                    'REVIEW', at_line(path, text, span[0] + offset),
                    f"'{host}' is named in Imported by but does not actually "
                    f"import '{category}' -- confirm this is phrased as an "
                    f"exclusion, not a stale inclusion", review=True))
                break
    return findings


def _by_category(root):
    imports = tree.host_imports(root, tree.find_categories(root))
    by_category = {}
    for host, names in imports.items():
        for category_name in names:
            by_category.setdefault(category_name, set()).add(host)
    return by_category


@check('imports', order=10)
def check_imports(root, cfg):
    by_category = _by_category(root)
    shorts, nixos = tree.roster(root)
    pages = root / CAT_PAGES
    suffix = cfg.section('siblings').get('suffix', '-for-agents')
    findings = []
    for category, hosts in sorted(by_category.items()):
        page = pages / f'{category}.md'
        if not page.exists():
            continue  # no page to check this category against
        # The `-for-agents` sibling may carry its own "Imported by" -- both
        # copies are checked; only absence from both is a finding.
        sib = pages / f'{category}{suffix}.md'
        checked = False
        for candidate in (page, sib):
            if not candidate.exists():
                continue
            text = candidate.read_text()
            match = IMPORTED_BY_HEADING.search(text)
            if not match:
                continue
            checked = True
            end = NEXT_HEADING.search(text, match.end())
            findings += imported_by_findings(
                candidate, text,
                (match.end(), end.start() if end else len(text)),
                match.start(), category, hosts, shorts, nixos)
        if not checked:
            findings.append(Finding(
                "NO 'Imported by' SECTION", str(page),
                f"(nor {sib.name})" if sib.exists() else "", see=SEE))
    return findings


@check('table', order=20)
def check_table(root, cfg):
    """The Imported by cells of categories/00-INDEX.md's "## Index" tables
    -- the one hand-written column there; the rest is the generated
    regions'."""
    by_category = _by_category(root)
    shorts, nixos = tree.roster(root)

    index_page = root / INDEX_PAGE
    text = index_page.read_text()
    match = INDEX_HEADING.search(text)
    if not match:
        return [Finding("NO 'Index' SECTION", str(index_page), "")]
    end = NEXT_HEADING.search(text, match.end())
    findings = []
    for row in INDEX_ROW.finditer(text, match.end(),
                                  end.start() if end else len(text)):
        name = row.group('name')
        if name not in tree.find_categories(root):
            continue  # the header or separator row
        findings += imported_by_findings(
            index_page, text, row.span('imp'), row.start(), name,
            by_category.get(name, set()), shorts, nixos)
    return findings
