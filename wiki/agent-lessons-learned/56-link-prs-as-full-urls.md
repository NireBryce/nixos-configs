# 56. Link a PR or issue as a markdown link with its full URL

_Last modified: 2026-12-14_

## Contents

- [Index entry](#index-entry)
- [The lesson](#the-lesson)
- [The rule](#the-rule)
- [Related](#related)

## Index entry

§56 in [agent-lessons-learned.md](../agent-lessons-learned.md)

## The lesson

2026-12-14: after opening PR #714, the agent gave its URL as bare text, then a
`vscode://github.vscode-pull-request-github/...` link built from a guess at
the Pull Requests extension's URI scheme. In the user's VS Code chat view the
bare URL opened inside the editor and the `vscode://` link did not. The user
then tried a bare `#714`, `owner/repo#714` and a markdown link with an `https`
URL. Only the markdown link with the `https` URL opened in VS Code, besides
the first bare URL. The two `#714` forms were not clickable.

## The rule

When a PR or issue is created, report it as a markdown link with the full
`https://github.com/<owner>/<repo>/pull/<n>` (or `/issues/<n>`) URL, for
example `[PR 714](https://github.com/NireBryce/nixos-configs/pull/714)`. Do
not offer `#<n>`, `<owner>/<repo>#<n>` or a hand-built `vscode://` URI in its
place. The editor opens an `https` link itself, and a custom URI scheme
guessed from memory has nothing checking it.

## Related

§36 (an unchecked claim reported as done): the `vscode://` form was reported
as working without having been tried. Skills `ship` and `propose-issue` carry
the rule.
