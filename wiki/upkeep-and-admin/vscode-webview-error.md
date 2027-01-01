# VS Code webviews fail to load after an upgrade

_Last modified: 2026-12-31_

This page is for a VS Code window that shows an error in place of an extension's
panel, such as the Claude Code panel:

```
Error loading webview provided by 'Anthropic.claude-code': Error: Could not
register service worker: InvalidStateError: Failed to register a
ServiceWorker: The document is in an invalid state..
```

The likely cause is that a switch upgraded VS Code while the old version was
still running. A window opened after the switch starts the new version, and both
versions use the same `~/.config/Code/Service Worker` folder.

## Contents

- [Check the cause](#check-the-cause)
- [Fix it](#fix-it)
- [If the error remains](#if-the-error-remains)
- [What has been confirmed](#what-has-been-confirmed)

## Check the cause

List the VS Code versions that are running:

```sh
pgrep -af '/lib/vscode/code' | grep -o 'vscode-[0-9.]*[0-9]' | sort -u
```

Two lines of output, such as `vscode-1.144.0` and `vscode-1.151.1`, mean that an
old VS Code is still running.

## Fix it

1. Let running agent sessions and terminal commands finish, because quitting VS
   Code stops them. A Claude Code session can be resumed from its history
   afterwards.
2. Quit VS Code with **File > Exit** (Ctrl+Q) in every window, old and new.
3. Run the command under [Check the cause](#check-the-cause) again, and expect
   no output.
4. Start VS Code.

Restart VS Code after each switch that upgrades it, so that the error does not
come back.

## If the error remains

If a clean start still shows the error, quit VS Code again and move the service
worker folder aside. VS Code creates a new one.

```sh
mv ~/.config/Code/"Service Worker" ~/.config/Code/"Service Worker.bak"
```

## What has been confirmed

On 2026-12-31 on `nire-durandal`, windows of VS Code 1.151.1 showed the error
while 1.144.0 was still running, and the 1.144.0 process had files in the
`Service Worker` folder open. Nobody has yet confirmed that quitting both
versions clears the error.
