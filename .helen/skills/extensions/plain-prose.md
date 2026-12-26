# plain-prose in nixos-configs

The step numbers here are the skill's.

- **The rules for writing** are in `wiki/llm-aided-dev/writing-style-guide.md`: "Plain
  writing" for all text, "Read-through" for step 3, and one section each for issues, pull
  requests and commit messages. Where the skill has a shorter version of a rule, follow the
  style guide.
- **More examples** are in `wiki/llm-aided-dev/claude-language-examples.md`. When the user or a
  reviewer rewrites an agent's text, add a pair there.
- **The book** (`book/src/`) has rules of its own, in skill `book-fact-check` under "Book prose
  conventions". For example, the book calls the person "nire", and all other text says "the
  user". Follow them for a chapter.
- **A page `<page>-for-agents.md`** is condensed on purpose, and can use fragments. Read it for
  terms without an explanation and for unclear references, but do not turn its lines into full
  sentences. When you change what a page says, change its other half too (skill `docs-sync`).
- **Steps 2 and 7:** run `just wiki-lint`. Without nix, run `python3
  flake/scripts/offline_checks.py preflight`, and say that CI runs the rest.
- **Step 6:** wrap a comment in a module by skill `comment-wrap`.
- **Do not reword** the parts that skill `trim-docs` lists under "What lint pins in place" in its
  extension.
- A change to a comment in a `.nix` file needs the full preflight, because `${...}` in a comment
  inside a `''` string interpolates.
