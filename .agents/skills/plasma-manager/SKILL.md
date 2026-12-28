---
name: plasma-manager
description: Changes, removes or captures plasma-manager declarations so the KDE rc files on the host end up as intended.
when_to_use: Editing plasma-tenacity.nix, undoing a Plasma setting declared in Nix, adding a mouse or touchpad entry, or a KDE setting that comes back or vanishes after a switch.
---

# Changing plasma-manager declarations

**Needs:** bash-guards
**Form:** reference

## Applies to

Use this before editing `host-config/tenacity/configuration/plasma-tenacity.nix`,
or any other module that sets `programs.plasma.*`:

- removing or reversing a declared setting (a shortcut, a kwin plugin, a
  mouse's `leftHanded`)
- adding an `input.mice`, `input.touchpads` or `input.keyboard` entry
- writing a raw `programs.plasma.configFile` key
- capturing a setting changed in System Settings into Nix
- a KDE setting that reappears, or is lost, after a switch or a reboot

Not for: the session modules (`kde-base`, `kde-desktop`, `jovian`), which are
NixOS modules and do not go through plasma-manager
(`wiki/config-structure/categories/desktop-env.md`).

## The rule

plasma-manager writes the evaluated `programs.plasma.configFile` into
`~/.config` at every activation (each switch, and each boot). Per key: a
value is written, `null` deletes the key, and a key it no longer emits is
left as it is. Mechanism and examples: `wiki/config-structure/plasma-manager.md`.

So:

- **To undo a setting, write the opposite value or `null`.** Never delete
  the declaration: the old value stays in the rc file with nothing managing
  it. 2026-11-28: the spare mouse's `leftHanded = true` became `false`
  rather than being removed.
- **An unset typed option on a declared device is `null`, so it deletes.**
  Dropping one line from a mouse entry resets that key to KDE's default,
  and a System Settings change to any undeclared key of that device is lost
  at the next activation.
- **One declared window rule makes `kwinrulesrc` plasma-manager's own.** With
  any `programs.plasma.window-rules`, the file is reset at every activation,
  so a rule made in System Settings is lost. durandal declares one
  (`bitwarden-dialog-durandal.nix`): add its other rules in Nix.
- **`overrideConfig = true` would delete every key that is not declared** from
  most KDE files. It is off here, and the rule above holds only while it is.
- **Device IDs go in as hex** (`"045e"`, as `lsusb` prints). plasma-manager
  turns them into the decimal group key kwin reads. Decimal input produces
  a group kwin ignores; the 2026-09-01 capture did that.

## Steps

1. Read the declaration and its comment in the module. Many entries record
   why they exist, or that a key was set by hand first.
2. Read the live value: `grep -n -A4 '<group or key>' ~/.config/<file>`.
   Note every group with the same device name: stale decimal-ID groups from
   2026-09 sit next to the real ones.
3. Make the change, following the rule above.
4. `git add` the file, then check what will be written:

   ```sh
   nix eval --json ./flake#nixosConfigurations.nire-tenacity.config.home-manager.users.elly.programs.plasma.configFile.<file>
   ```

   The key you changed shows `"value": <new value>`, or `"value": null` if
   it should be deleted. If the key is missing, nothing will change it on
   the host.
5. Report the rung reached. After a switch, read `~/.config/<file>` again:
   that is the *read the rendered artifact* rung. A running session may not
   pick a change up until the next login, so test there before calling it
   broken.

## Capturing a setting from System Settings

- Copy the rc file, change the setting in System Settings, and diff the
  two copies to find the key. plasma-manager's `rc2nix` prints Nix for whole
  files, but it often picks `configFile` where a typed option exists.
- Prefer a typed option (`programs.plasma.input`, `.kwin`, `.powerdevil`,
  `.shortcuts`) over `configFile`. `configFile` values are scalars only, so a
  list is written as KDE's string form (`"2,6"`).
- For shortcuts, compare column 1 (active) with column 2 (default) of
  `kglobalshortcutsrc`, and declare only the lines that differ.
- The capture is a curated subset. Check the exclusion list in
  `wiki/config-structure/categories/desktop-env.md` (See also) before adding
  panels, wallpaper, window rules or per-adapter Bluetooth state.

## See also

- `wiki/config-structure/plasma-manager.md`
- `wiki/config-structure/categories/desktop-env.md`
- Skill `home-manager-dotfiles` for the other Home Manager traps

_Version: 1_
_Last modified: 2026-12-25_
