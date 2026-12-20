#!/usr/bin/env python3
"""Find backtick-quoted file/path mentions across wiki/ and AGENTS.md that
don't resolve to any file actually tracked in the repo -- a name that was
renamed, moved, or removed out from under a doc that still mentions the old
one, the same failure factcheck exists for (a doc can say something the
repo has stopped agreeing with and nothing catches it). `factcheck links`
already covers the reliable
half of this idea -- a real markdown link target either resolves or it
doesn't, no judgement call needed. This script covers the OTHER half: a
bare filename mentioned in backticks with no link at all (`elly-user.nix`,
`host-config/hosts.nix`), which is common in this wiki's prose but genuinely
ambiguous to check mechanically, for reasons a first pass at this idea ran
into directly:

  - **Historical names are deliberately kept.** CLAUDE.md's own convention
    ("a bug recorded in a comment stays in the file") extends to prose:
    `virtualization-cube.nix`, `virtualization.nix`, `containers.nix`,
    `kde.nix`, `boot.nix` are all real former filenames this wiki
    deliberately still names while explaining a rename or removal. They
    will never resolve, and correctly so.
  - **Shortened paths are a real, intentional convention here.** This wiki
    routinely gives a path relative to `flake/modules/` or shorter still
    (`host-config/hosts.nix`, `restic/restic.nix`) rather than the full
    repo-relative one -- resolved below by matching a tracked path's
    *suffix*, not requiring an exact match, but a path that additionally
    skips a middle directory (`flake/modules/general-config/impermanence/
    WARN-impermanence.nix`, skipping the real `root-rollback/` component)
    defeats even that and still won't match.
  - **Some backtick spans aren't this repo's files at all** --
    `nixos/modules/services/misc/forgejo.nix` (nixpkgs' own tree, cited for
    comparison) and `akinomyoga/ble.sh` (an upstream GitHub repo, matched
    here only because it happens to end in `.sh`).
  - **style-guide-wiki.md names illustrative example filenames** (`golink.md`,
    `deep-dive-1.md`) that were never meant to exist.

None of that is something a script can reliably tell apart from a genuine
stale reference -- exactly the "script can't tell historical prose from a
live claim by itself" limitation of such a checker, just
hitting harder here than anywhere factcheck actually checks. So, same
shape and same reasoning as `wiki_churn.py`: this is NOT a pass/fail gate.
It only lists candidates for a human to skim; nothing here fails a build or
blocks a commit. Expect real noise every run -- that's the trade for
catching the genuine case (a rename that really did leave a stale mention
behind) without missing it by trying to auto-filter the rest and getting
that wrong instead.

    wiki_stale_refs.py [repo-root]

Matches only against files git actually tracks (`git ls-files`) -- an
untracked file is invisible to the flake too (CLAUDE.md, "git add before nix
eval"), so treating it as "doesn't exist" for this purpose is the same
reasoning, not a separate rule.
"""
import pathlib
import re
import subprocess
import sys

EXTS = ('.nix', '.py', '.sh', '.md', '.yaml', '.yml', '.json', '.toml')
BACKTICK_FILE = re.compile(
    r'`([\w./-]+(?:' + '|'.join(re.escape(ext) for ext in EXTS) + r'))`')


def repo_root(argv):
    if len(argv) > 1:
        return pathlib.Path(argv[1]).resolve()
    return pathlib.Path(__file__).resolve().parents[3]


def doc_files(root):
    """Same scope as factcheck's `docs` scope -- all of wiki/
    (recursive) plus AGENTS.md, not re-imported since these two scripts are
    meant to be runnable independently (one Python file each, no shared
    module to keep in sync)."""
    return sorted(root.joinpath('wiki').rglob('*.md')) + [root / 'AGENTS.md']


def tracked_paths(root):
    out = subprocess.run(['git', 'ls-files'], cwd=root, capture_output=True,
                          text=True, check=True).stdout
    return set(out.splitlines())


def normalize(token):
    """Drop leading `.`/`..` segments (`../flake/doc/foo.md` ->
    `flake/doc/foo.md`) so a relative link written from a nested page still
    suffix-matches the repo-relative tracked path."""
    return '/'.join(part for part in token.split('/') if part not in ('.', '..'))


def resolves(token, tracked):
    """True if `token` is exactly a tracked path, or a tracked path ends
    with `/` + `token` -- the shortened-relative-path convention this wiki
    actually uses (see this module's docstring)."""
    name = normalize(token)
    suffix = '/' + name
    return any(tracked_file == name or tracked_file.endswith(suffix) for tracked_file in tracked)


def find_stale(root):
    """path (str) -> sorted list of backtick tokens that don't resolve."""
    tracked = tracked_paths(root)
    out = {}
    for doc_file in doc_files(root):
        misses = sorted({match.group(1) for match in BACKTICK_FILE.finditer(doc_file.read_text())
                          if not resolves(match.group(1), tracked)})
        if misses:
            out[str(doc_file.relative_to(root))] = misses
    return out


def main():
    root = repo_root(sys.argv)
    stale = find_stale(root)

    if not stale:
        print("wiki_stale_refs: no candidates")
        return

    total = sum(len(tokens_list) for tokens_list in stale.values())
    for path, tokens in stale.items():
        print(f"{path}:")
        for token in tokens:
            print(f"    `{token}`")
    print(f"\n{total} candidate mention{'s' if total != 1 else ''} across "
          f"{len(stale)} file{'s' if len(stale) != 1 else ''} -- read this "
          f"module's own docstring before treating any of these as a bug; "
          f"most won't be one.")


if __name__ == '__main__':
    main()
