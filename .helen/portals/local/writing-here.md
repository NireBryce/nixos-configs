- An issue body follows "Issue bodies" in
  `wiki/llm-aided-dev/writing-style-guide.md`: the defect in the first
  sentences, evidence as a command with its output, no section that restates
  another, no narration of the session. A PR body follows "PR bodies" there:
  a "Why" that states the problem, and every count and claim checked against
  the final diff.
- Follow skill `plain-prose` before you commit or send text that you wrote. It
  has the steps for a read-through, which no check does for you.
- Rewrites of agent text that broke these rules, with the fixed version, are
  in `wiki/llm-aided-dev/claude-language-examples.md`.
- Keep chat replies short and put long detail where it isn't re-read: the PR
  body, a wiki page or a scratchpad file. Everything in chat is re-read on
  every later call. After a very large turn (a long audit, a big diff or a
  long command log), have a subagent with `model: "haiku"` read the file or
  output and return the summary, and check any claim you act on against the
  source. Don't delegate the choices list; it needs your own judgment.
- Existing text is fixed when you edit that passage (skill `boyscouting`),
  not in a sweep that buries the real change.
