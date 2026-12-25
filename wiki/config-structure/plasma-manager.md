# plasma-manager

_Last modified: 2026-12-25_

[plasma-manager](https://github.com/nix-community/plasma-manager) is the
Home Manager module that writes KDE Plasma settings into the rc files under
`~/.config`. Two hosts load it, each by appending to
`home-manager.users.elly.imports`: nire-tenacity, for the settings in
`host-config/tenacity/configuration/plasma-tenacity.nix`, and nire-durandal,
for one window rule in
`host-config/durandal/configuration/bitwarden-dialog-durandal.nix`. The
other hosts never load its module. The reasons for tenacity's wiring, and for
what the capture left out, are in
[categories/desktop-env.md](categories/desktop-env.md#see-also).

Read this page before removing or changing a declaration in
`plasma-tenacity.nix`. Removing one does not undo it on the machine.

## Contents

- [How it writes](#how-it-writes)
- [What happens to a key](#what-happens-to-a-key)
- [Device groups use decimal IDs](#device-groups-use-decimal-ids)
- [Other constraints](#other-constraints)
- [See also](#see-also)
## How it writes

- It runs as the Home Manager activation step `configure-plasma`, on every
  switch and on every boot (the `home-manager-elly` unit is wanted by
  `multi-user.target`).
- It edits keys inside the existing rc files. Lines it was not given stay as
  they are, because `programs.plasma.overrideConfig` is off (the default).
- Its input is the merged `programs.plasma.configFile`: the typed options
  (`input`, `kwin`, `powerdevil`, `shortcuts`, ...) are translated into it,
  next to anything written there directly.

## What happens to a key

`write_config.py` in plasma-manager's source decides this per key:

| In the evaluated `configFile` | Effect on the rc file at each activation |
|---|---|
| a value | written |
| `null` | key deleted (group too, if it ends up empty) |
| not present | not touched; the last value written stays |

The typed device options make the middle row common. An entry in
`input.mice` or `input.touchpads` emits every key the module knows for that
device, with `null` for each option left unset. The mouse entry for the G600
sets only `accelerationProfile`, so its `LeftHanded`, `NaturalScroll`,
`ScrollFactor` and the rest are all `null`.

What follows from that:

- **Removing a whole entry, or a `configFile` key, leaves its last value in
  place.** To undo a setting, keep the entry and write the value you want,
  or `null` to return the key to KDE's default. In 2026-11, the spare mouse
  (`  Mouse for Windows`, `045e:0009`) went from `leftHanded = true` to
  `false` this way, because deleting the entry would have left
  `LeftHanded=true` in `kcminputrc`.
- **Removing one option line from an entry deletes that key**, since the
  option falls back to `null`.
- **A System Settings change to an unset key of a declared device is lost**
  at the next switch or boot. Declare the key if the change should stay.
- `configFile` entries you write directly emit only the keys you give, so
  for them only the "not present" row applies until you write `null`.

Check what will be written before switching:

```sh
nix eval --json ./flake#nixosConfigurations.nire-tenacity.config.home-manager.users.elly.programs.plasma.configFile.kcminputrc
```

Each key appears with `"value": <x>`; `"value": null` means delete. After
a switch, read the file itself (`~/.config/kcminputrc`).

**`kwinrulesrc` is different on a host that declares a window rule.** With
any `programs.plasma.window-rules`, plasma-manager resets that file at each
activation and writes only the declared rules. On durandal, a window rule made
in System Settings is therefore gone after the next switch or boot; add it to
the module instead. Read in the source of the locked revision, and run with its
`write_config.py`, on 2026-12-25; not observed on durandal.

## Device groups use decimal IDs

Write `vendorId` and `productId` in hex, the form `lsusb` and
`/proc/bus/input/devices` print (`"045e"`, `"0009"` or `"9"`).
plasma-manager converts them with `fromHexString` and writes the group as
`[Libinput][<decimal vendor>][<decimal product>][<name>]`, the key kwin
reads: `045e` becomes `1118`. The `name` must match the device name
exactly, leading spaces included.

Writing decimal strings instead (as the `input.touchpads` example in
plasma-manager's option docs does) puts the settings in a group kwin never reads. The 2026-09-01 capture
did that, and the resulting groups (`[Libinput][4376][9]`, `[4403]`,
`[8993]`) are still in tenacity's `kcminputrc`. They are inert, and
nothing removes them: plasma-manager stopped emitting them, so they fall in
the "not present" row.

## Other constraints

- `configFile` values are scalars: string, number or bool. A list value,
  such as kwin's `TouchBorderActivate`, is written as the string KDE
  stores (`"2,6"`).
- `overrideConfig = true` would make every declaration authoritative by
  deleting the rc files in `resetFiles` (which includes `kcminputrc`,
  `kdeglobals` and `kwinrc`) at each activation. It is off because
  `plasma-tenacity.nix` is a curated subset of the live settings, and the
  rest would be reset to KDE defaults.
- plasma-manager ships `rc2nix` (`script/rc2nix.py` in its source), which
  prints Nix for the current rc files. For shortcuts, compare column 1
  with column 2 of `kglobalshortcutsrc` instead
  ([categories/desktop-env.md](categories/desktop-env.md#see-also)).

## See also

- Skill `plasma-manager`: the steps for changing or removing a declaration.
- [categories/desktop-env.md](categories/desktop-env.md): the session
  modules, and what the capture excluded.
- [module-files.md](module-files.md): why a Home Manager module can be
  reached from one host only.
