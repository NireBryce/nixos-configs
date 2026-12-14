# blesh (bash line editor)

_Last modified: 2026-12-14_

`ble.sh` is wired up by hand for bash — there's no Home Manager option for
it (`programs.bash.blesh.enable` doesn't exist; see
[shell-config](00-INDEX.md)). The package, `source ble.sh
--attach=none` early in `programs.bash.initExtra` (`mkBefore`), and `ble-attach`
at the end (`mkOrder 2500`) all live
in `bash.nix`; the `.blerc` config itself is owned by
[`bash/blesh.nix`](../../../../flake/modules/general-config/shell-config/bash/blesh.nix).

> **Condensed version:**
> [blesh-for-agents.md](blesh-for-agents.md) — the same
> ground with the narrative stripped out, for an agent (or a human in
> a hurry) loading it mid-task. Both siblings get edited in the same
> change.

## Contents

- [Plugins](#plugins)
- [What the `.blerc` actually wires together](#what-the-blerc-actually-wires-together)
- [Bug: spurious `read: `': not a valid identifier` on Tab / auto-complete](#bug-spurious-read--not-a-valid-identifier-on-tab--auto-complete)
- [Open: intermittent input lag in konsole](#open-intermittent-input-lag-in-konsole)
- [See also](#see-also)

## Plugins

The `.blerc` doesn't add editing behavior of its own so much as it wires
together external completion/history tools underneath ble.sh's UI:

- **carapace** — the actual source of most completion candidates. Enough
  was learned about how it's installed, how its generated bash completer
  works internally, and how it avoids clobbering (and being clobbered by)
  `cod`'s daemon-based completions, that it has its own page:
  [carapace](carapace.md).
- **fzf** — renders the completion menu (`fzf-menu.bash`) and keeps its own
  Ctrl-T/Alt-C bindings, but not Ctrl-R (see atuin below). Package and
  config: [`fzf.nix`](../../../../flake/modules/packages-config/shell-apps/find/fzf.nix).
- **atuin** — owns Ctrl-R for history search; see the `-C` callback
  ordering note below for how it wins that key back from fzf. Package and
  config: [`atuin.nix`](../../../../flake/modules/packages-config/shell-apps/history/atuin.nix).
- **bash-completion** / **nix-completion** — ble.sh's own contrib
  integrations, loaded first.

## What the `.blerc` actually wires together

- **`bash-completion.bash`** and **`nix-completion.bash`** — loaded first,
  per ble.sh's own note that bash-completion must come before the fzf
  integrations.
- **[`carapace-desc.bash`](../../../../flake/modules/general-config/shell-config/bash/carapace-desc.bash)**
  (this repo, 2026-08-22) — advises carapace's `_carapace_completer` with
  ble.sh's `after`-type function advice, so that after carapace's plain
  `COMPREPLY` word list comes back, it re-derives per-candidate descriptions
  from `carapace <cmd> export -- <words...>` (JSON) and re-yields them
  through `ble/complete/cand/yield`, which is what `bleopt
  complete_menu_style=desc` reads. If the `export` call or the JSON parse
  ever fails, `COMPREPLY` is left untouched and candidates silently fall
  back to carapace's plain word list — same as before this file existed.
  Full detail on what it's advising and why: [carapace](carapace.md). Until
  2026-10-26 it began with `((ADVICE_EXIT==0)) || return 0`, but
  `_carapace_completer` returns 1 whenever it has candidates, so the advice
  never reached the menu in a live shell; found by a live Tab test, not by
  the stubbed check that had passed.
- **[`cod-desc.bash`](../../../../flake/modules/general-config/shell-config/bash/cod-desc.bash)**
  (this repo, 2026-09-25) — the same advice pattern for cod's
  `__cod_complete_bash`, with one difference that changes where the
  descriptions come from: carapace keeps real descriptions internally and
  `export` re-derives them, while cod stores none anywhere, so the data is
  a curated table in this repo (`cod-desc.tsv`) pointed at through
  `NIRE_COD_DESC_TSV`. Candidates outside the table leave `COMPREPLY`
  untouched, so mandb enrichment still applies there. Full detail:
  [cod completion descriptions](cod-desc.md).
- **`fzf-menu.bash`** / **`fzf-completion.bash`** — render the completion
  menu through fzf (the zsh-fzf-tab equivalent). `complete_auto_menu` must
  stay unset here — it's an idle-delay knob, not a boolean, and setting it
  to `1` means "open the fzf menu one tick after every keystroke," which on
  real hardware looked exactly like Tab being held down. Full mechanism in
  the file's own comment.
- **`fzf-key-bindings.bash`**, imported with `ble-import -d` plus two `-C`
  callbacks. `-d` defers the load to idle time, which lands after everything
  in `.bashrc` and after `ble-attach` has imported atuin's Ctrl-R binding, so
  fzf wins Ctrl-R by arriving last. fzf's Ctrl-T/Alt-C
  survive; fzf's Ctrl-R is deliberately rebound back to atuin via the `-C`
  callbacks (one `ble-bind -x` each for `emacs` and `vi_imap`), the only hook
  that runs after that deferred load (rebinding rather than
  unbinding, because a ble.sh keymap with no entry for a key does nothing,
  not "fall through to atuin").
- **C-v (quoted-insert) is unbound**, in both the `emacs` and `vi_imap`
  keymaps (2026-09-05) — ble.sh binds it by default in both
  (`keymap/emacs.sh`, `keymap/vi.sh`) to "insert the next raw keystroke",
  which muscle-memory paste reflexes hit constantly. Unrelated to actual
  clipboard paste, which goes through the separate `paste_begin` →
  `bracketed-paste` binding and is untouched. Done via `blehook
  ATTACH+='ble-bind -m emacs -f C-v -; ble-bind -m vi_imap -f C-v -'`
  rather than a plain top-level `ble-bind` call, because `.blerc` is
  sourced *before* `ble-attach` installs the keymaps' own default
  bindings — a plain call here would run first and be overwritten;
  `blehook ATTACH` runs at the end of `ble-attach`, after the keymaps are
  in their final state. (Works for C-v because C-v's keycode is fixed;
  see the focus/blur entry below for why that distinction matters.)
- **focus/blur are bound to a no-op in readline, before `ble-attach`** —
  in [`bash.nix`](../../../../flake/modules/general-config/shell-config/bash/bash.nix)'s
  last initExtra block, not in this `.blerc` (2026-09-07). When anything
  in a session enables mode 1004 focus reporting, konsole sends
  `CSI I`/`CSI O` on every tab switch; ble.sh decodes them into the
  synthetic keys `focus`/`blur`, binds them in no keymap of any version
  (upstream master included), and every event lands in the decode-error
  path — konsole audibly ringing plus a "unbound keyseq: focus" visible
  bell on each switch. `ble-bind` cannot deliver these: synthetic-key
  names get *dynamically assigned* keycodes in first-registration order,
  so any `ble-bind` made before `ble-attach`'s final key-table build
  (top-level in `.blerc`, `blehook ATTACH`, a `-C` deferred-import
  callback — all three tested in a query-answering pty, the responder
  itself now proposed as
  [terminal-puppeteer#43](https://github.com/NireBryce/terminal-puppeteer/issues/43))
  lands under a keycode that later gets reassigned and silently stops
  matching the arriving key — which is why the C-v unbind above works
  (fixed keycode) while these don't. Plain readline binds made
  pre-attach are imported by `ble-attach` after the tables are final,
  the same channel atuin's C-r rides; and it has to be a *real*
  readline bind, so it can't live in `.blerc` either — ble.sh has
  already wrapped the `bind` builtin by the time it sources that file
  (tested; that route fails too). Verified in the pty repro: silent
  from ~2s after attach, one residual bell in the first ~1s of
  ble.sh's own startup settling. **Confirmed on hardware the same day
  on nire-cube** — switched, then live konsole tab switches, no bell.

## Bug: spurious `read: `': not a valid identifier` on Tab / auto-complete

Seen on `nire-cube`'s real terminal as a stray `bash: read: `': not a valid
identifier` line alongside an otherwise-correct completion menu, on both
explicit Tab and auto-complete-as-you-type. First diagnosed 2026-08-22 by
reproducing it with a scripted pty (Python's `pty` module driving a real
`bash -i`) — per this repo's "evaluating proves nothing, force a real run"
convention ([history.md](../../../meta/history.md) §25); that session pinned it to
"somewhere inside ble.sh's global `read` override" and no further.
Reopened 2026-08-24 when reported over SSH, reproduced the same way, and
pinned the rest of the way to a specific line and a working fix (the pty
tool has since left this repo as
[`terminal-puppeteer`](https://github.com/NireBryce/terminal-puppeteer)).
Full session account: [agent-lessons-learned.md](../../../agent-lessons-learned.md) §39.

**Root cause**: ble.sh's own auto-complete/progcomp machinery installs a
cancellation safety net, `_ble_builtin_read_hook`, while any registered
completer is running — checked every `bleopt_complete_polling_cycle` reads
(50 by default) against whether the user is still typing
(`ble/complete/progcomp/.check-limits`, `lib/core-complete.sh`). That check
succeeding during ordinary fast typing is the *common* case, not an edge
case. When it succeeds mid-completer, the hook redirects whatever `read`
call was in flight through a fallback path
(`ble/bash/read "$@" < /dev/null; return 148`) — and when the read call
caught by that fallback is carapace's own read line (see
[carapace.md](carapace.md) for what it is — its visible `IFS=''`
is an invisible SOH byte, not a literally empty string, confirmed with
`od -c` after that misreading briefly derailed this diagnosis too), the
forwarded `"$@"` comes back split character-by-character instead of into
the two variable names, which is exactly what produces the
empty-identifier error.

**Not caused by this repo's own `carapace-desc.bash`** — confirmed twice,
independently, two days apart: stripping the whole `.blerc` out of a
minimal test config didn't stop it (2026-08-22), and neither did removing
just the advice from a live shell and re-sourcing carapace's stock
completer plain (2026-08-24). It's a genuine carapace↔ble.sh interaction,
exposed by this repo routing carapace through bash's native `complete -F`
protocol for the first time, not introduced by anything layered on top of
it.

**Fix, in the tree as of 2026-08-24, confirmed via a real `just switch`**: don't call `read`
for that line at all, so there's nothing for ble.sh's global override to
catch —
[`carapace-completer-read-fix.bash`](../../../../flake/modules/general-config/shell-config/bash/carapace-completer-read-fix.bash)
(see
[`carapace-read-fix.md`](../../../../flake/modules/general-config/shell-config/bash/carapace-read-fix.md)
next to it for the operator-facing summary and how to undo it)
patches `_carapace_completer`'s body via `declare -f` plus a textual
substitution, replacing the `read` with parameter expansion split on the
same real SOH byte (`nospace=${data%%$sep*}; data=${data#*$sep}$'\n'`; the
first form of this fix, 2026-08-24, had the two halves swapped and emptied
`COMPREPLY`, corrected 2026-10-26), sourced
from `bash.nix` right after `source <(carapace _carapace bash)` and before
`carapace-desc.bash`'s advice wraps the same function. Validated three
ways: the substitution reproduces the exact byte checked with `od -c`
against carapace's real output; applied by hand to the real
`_carapace_completer` on `nire-cube` via the pty-driving tool mentioned
above and driven through four different Tab-completions with zero errors,
where each
reliably errored before; and `just modules` clean with the change
evaluating correctly into `programs.bash.initExtra`. **Since confirmed
through a real `just switch`** on `nire-cube` (the running
toplevel matched evaluating `nire-cube` fresh off `main`) — re-run against
the switched host: several passes of the same repro, zero errors, plus a
check that the fix's own tripwire warning doesn't fire, confirming the
patch is actually applying rather than silently skipping while the bug
happens not to trigger. Tracked as, and closed on,
[issue #72](https://github.com/NireBryce/nixos-configs/issues/72).

Still worth filing upstream — this repo's fix is a local workaround, not a
change to carapace or ble.sh — but low priority now that it no longer
produces wrong output, only (until switched) the cosmetic stray line. Not
filed, and not something to file on the strength of this page alone: per
`CLAUDE.md`, filing against either project needs the user to say so explicitly
first. Removing the workaround once it's no longer needed — upstream fix
or otherwise — is tracked separately as
[issue #75](https://github.com/NireBryce/nixos-configs/issues/75).

## Open: intermittent input lag in konsole

Tracked in [issue #718](https://github.com/NireBryce/nixos-configs/issues/718).
Reported 2026-12-14 on nire-durandal: typing lagged in konsole, then stopped.
Not reproduced, so the cause is unknown. It may be limited to the first shell
after a boot or after a ble.sh version change; that is a guess.

Measured 2026-12-14 in a scripted pty (real `bash -i`, this repo's
`~/.bashrc`, warm caches, not konsole): per-key echo took about 32 ms at the
median. `complete_auto_complete` and `highlight_syntax` each add roughly
15-20 ms per key; with auto-complete, auto-history and syntax highlighting all
off the median was about 8 ms. That is too small to feel, so it does not
explain the report.

Ruled out: impermanence deleting ble.sh's cache. `/home` is its own btrfs
subvolume, and `~/.cache/blesh/0.4` still holds files from 2024.

Hypotheses, none confirmed: a cold disk cache on the first shell after a boot;
ble.sh building a fresh cache directory after a version bump (the directory
is named after `_ble_init_version` in the installed `ble.sh`, which includes
the commit, so each bump gets its own); the deferred `ble-import -d` loads landing while typing; konsole
answering ble.sh's startup width probes slowly. What to capture next time it
happens is in the issue. The pty timing needed a throwaway script because
[terminal-puppeteer](https://github.com/NireBryce/terminal-puppeteer) reports
no timing; requested in
[terminal-puppeteer#85](https://github.com/NireBryce/terminal-puppeteer/issues/85).

## See also

- [carapace](carapace.md) — the completion engine underneath most of this,
  its generated bash completer's internals, and its `cod`-clobbering
  registration race.
- [cod completion descriptions](cod-desc.md) — the table + advice bridge
  that gives cod's completions menu descriptions carapace gets for free.
- [shell-config](00-INDEX.md) — the category this all lives
  in, and the `home.file`/`home.sessionPath` concatenation trap that
  `blesh.nix`'s own header is the worked example of.
- [open-threads.md](../../../meta/open-threads.md) — where unresolved upstream
  findings like the bug above are tracked.
