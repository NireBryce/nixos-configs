# explain-tricky-code in nixos-configs

- **Use it for** a `.nix` module or a `_lib/` function whose mechanism is the hard part.
  This is the opposite trade from the house style, which is maximum density.
- **Use something else for these:**

  | Ask | What to do |
  |---|---|
  | ordinary module (package, service toggle) | `wiki/config-structure/module-style-guide.md`: dense one-line comments |
  | bottom-of-file history block | skill `trim-history`; it stays compressed, never talk-style |
  | a wiki page | `wiki/meta/style-guide-wiki.md` (human half and agent half) |

- **Sections:** each part is a ruled section, made with `just ruled-heading "<title>"`, 78
  wide. Write diagrams as inline `#` comments, 78 columns, with the box drawing that `tree`
  prints (`├──`, `│`, `└──`).
- **Dead code:** delete it and put a line in `history`, where the skill says to propose the
  deletion. "We used to..." goes in the bottom `history` block too.
- **Real examples:** use `fzf.nix` in `find/`, not `foo.nix` in `bar/`. Keep the greppable
  term beside the plain word (`importsFor`, `imports`).
- **Changing it safely:** name the fingerprint diff or the attribute-set diff that checks a
  change.
- **Security code:** what got past an earlier version of a guard, and what it reached, goes
  in `elly/infra-notes` (`AGENTS.md`).
- **Checks:** run `just agent preflight-brief`. A comment-only `.nix` edit needs the full
  run, because a `${...}` in a comment inside a `''` string interpolates.

## Worked example

The category collector was rewritten on 2026-09-28, after three denser rounds that read as
clear only to someone who already knew the answer. The file was retired on 2026-10-16
(`wiki/config-structure/module-files.md`). Read it with `git show
5808bfe2:flake/modules/_lib/category-collector.nix`.

Three drafts of it made false claims:

- "Hosts never import individual modules": `kde-desktop` and `jovian` are imported by name.
- "Each category comes out as *up to* three modules": the code always defines all three.
- "`just modules` catches a file named differently from its module": it keys by filename and
  checks no such thing.

To run that code against its diagram, stub `config` so that every name maps to itself, and
compare the lists with the notes in the tree.
