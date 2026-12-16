# Tenacity: SD card reader gets stuck, and the lock screen's YubiKey prompt

_Last modified: 2026-12-16_

On `nire-tenacity`, the internal SD card reader sometimes stops answering
and stays stuck across reboots until a full power drain. While stuck, the
kernel retries it for 30–45 s after every resume. Separately, the lock
screen's YubiKey touch stopped working after any long suspend. Both made
"slow coming out of suspend". Both have a fix in the tree since 2026-12-07.
Tenacity switched to them on 2026-12-16 without rebooting: the PAM change
is live, and the `early_stop` rule is installed but does not apply until
the next boot. The touch tests in [Fixes in the tree](#fixes-in-the-tree)
have not been run. What makes the reader get stuck is still unknown.

## Contents

- [Quick facts](#quick-facts)
- [Symptom](#symptom)
- [What the reader does](#what-the-reader-does)
- [Ruled out](#ruled-out)
- [The lock screen's touch request](#the-lock-screens-touch-request)
- [Fixes in the tree](#fixes-in-the-tree)
- [Open](#open)
- [History](#history)

## Quick facts

- Reader: Genesys `05e3:0764` ("USB Storage"), port 1 of xHCI
  `0000:c3:00.3` (`usb2-port1`, USB2 peer `usb1-port1`). The YubiKey is on
  port 2 of the same controller (`1-2`, `1050:0406`).
- Stuck signature: `xhci_hcd 0000:c3:00.3: Timeout while waiting for setup
  device command` and `usb 2-1: device not accepting address N, error -62`.
  Check: `journalctl -b -k -g 'usb 2-1: device not accepting'`.
- Recover a stuck reader: shut down, unplug the charger, hold power
  15–30 s, boot. A reboot does not cut its power and does not recover it.
- Fix for the retry loop: `host-config/tenacity/fixes/sd-reader-early-stop-tenacity.nix`
  (port `early_stop=yes`). Check it applied:
  `cat /sys/bus/usb/devices/usb2/2-0:1.0/usb2-port1/early_stop` prints `yes`.
  It takes effect at boot: a switch installs the udev rule but does not
  re-run it, so after a switch alone the file still prints `no`.
- Fix for the touch: `general-config/system/security/yubikey.nix` moves
  `pam_u2f` from the `kde` PAM service to `kde-fingerprint`, behind a
  wait-for-key step.

## Symptom

After a wake, the lock screen ignored a YubiKey touch for a long time or for
good, and the password worked. Two causes produced it:

1. **The reader's retry loop** (when the reader is stuck). The kernel
   spends 30–45 s retrying the reader after each resume, and the YubiKey on
   the same controller waits behind it. On 2026-10-21 kscreenlocker's worker
   started 12.8 s after the greeter (1.6 s on a good boot).
2. **The touch request had expired** (any long suspend, reader or not).
   2026-12-07, reader working: wake at 18:55:19, unlock by password at
   18:55:47, touch ignored throughout. See
   [the lock screen's touch request](#the-lock-screens-touch-request).

## What the reader does

Reader state per boot, from `journalctl -b <n> -k`:

| kernel | boots | reader enumerated |
|---|---|---|
| 6.18.53, .55 | 3 | 3 of 3 |
| 6.18.57 | 11 | 6 of 11 |
| 6.18.60 | 4 | 2 of 4 (a fifth boot logged no kernel version) |
| 6.18.63 | 5 | 2 of 5; failed every boot from 2026-11-27 |
| 6.18.66 | 4 | 0 of 2 reboots; after a power drain, absent once, then enumerated |

- **Stuck survives reboots.** From 2026-11-27 it failed on every boot,
  including two reboots on 2026-12-05 on the new kernel. After a full power
  drain (charger out, power held), the first boot (113 s, clock reset) saw
  no device on the port at all, with no retries; the boot after it
  enumerated the reader at once.
- **Not every resume makes it stuck.** After the power drain it survived
  three suspends with the card in, one of them 45 h (2026-12-05 to
  2026-12-07). Older boots ran 9–10 resumes clean. Once (6.18.57) it
  dropped out 47 s after boot with no suspend.
- **A second device fails with it.** While the reader was stuck, a
  low-speed device on `usb3-port1` (`0000:c3:00.4`) failed with `error -71`
  at each boot, with nothing plugged into any port. It was gone after the
  power drain too. What it is is not known; it does not touch the YubiKey's
  controller.

## Ruled out

All on 2026-12-05, with the reader stuck:

- **Root-hub runtime PM.** `usb2/power/control=on`, then the port disabled
  and re-enabled: three full rounds of retries, still failing. An earlier
  attempt that re-authorized `usb2` was not clean, because re-authorizing
  reset `power/control` to `auto`.
- **The card.** Removed (a Ventoy card), port re-enabled: still failing.
  The failure is before the kernel reads anything from the card, so its
  contents cannot matter.
- **The charger.** Unplugged; still failing after a reboot.
- **The kernel version.** The last clean boot and the first stuck boot
  (2026-11-25, 2026-11-27) ran the same 6.18.63 build. The 2026-12-05
  update to 6.18.66 (generation 107) did not recover it; the power drain
  did.
- **6.18.56's shorter SS root hub hold** (upstream `29480b05e6e2`, the
  previous suspect) is not ruled out as a contributor, but its runtime-PM
  path is what the `power/control=on` test bypassed.

## The lock screen's touch request

kscreenlocker (6.8.3) runs PAM service `kde` for the password and, beside
it, `kde-fingerprint` as a background authenticator
(`greeter/pamauthenticators.cpp`). It restarts the background one after
each failure, and stops restarting it after more than three failures less
than 2 s apart (`greeter/pamauthenticator.cpp`, `m_failedCount`).

Before 2026-12-07, `pam_u2f` ran first in `kde`. Its worker starts when the
screen locks, so it asked for one touch at lock time. Once that request
expired, the stack was waiting on the password and a touch did nothing.
After the 2026-12-07 wake, the worker that unlocked had been running since
the lock 45 h earlier. `kde-fingerprint` had no stack of its own (nixpkgs
defines it only with fprintd), fell through to `other`, and was given up
after four fast failures.

The fix puts `pam_u2f` in `kde-fingerprint`, so a new touch request starts
each time the previous one fails. A step before it waits up to about 10 s
for a YubiKey HID device. Without that wait, a lock with no key plugged in
fails four times within 2 s and the locker stops trying, so a key plugged in
later would never be asked.

## Fixes in the tree

| fix | file | effect |
|---|---|---|
| port `early_stop=yes` on `c3:00.3` port 1 | `host-config/tenacity/fixes/sd-reader-early-stop-tenacity.nix` | a stuck reader costs two attempts once, then the port is ignored until reboot; a working reader is unaffected |
| touch moved to `kde-fingerprint`, behind a wait step | `general-config/system/security/yubikey.nix` | the lock screen keeps a touch request open while locked; every host with the KDE lock screen gets it |

To test after a switch:

1. After a reboot, `early_stop` reads `yes` on `usb1-port1` and
   `usb2-port1`.
2. Lock, wait 2 minutes, touch: unlocks. (Checks that a request that
   expires starts a new one.)
3. Lock with the key out, wait 1 minute, plug it in, touch: unlocks.
4. Lock, suspend for an hour or more, wake, touch: unlocks.
5. Password still unlocks at once.

## Open

- What makes the reader stop answering. Next data point: the next time it
  is stuck, note the preceding sleep's length and whether the card was in.
- How long the YubiKey holds a touch request before failing it. If under
  2 s, the locker would stop restarting `kde-fingerprint`; test 2 above
  shows it.

## History

- 2026-10-21: written as a 6.18.57 regression with the shorter SS root hub
  hold as suspect, and the slow prompt put down to the reader alone;
  tabled until a kernel bump.
- 2026-12-05 to 2026-12-07: runtime PM, card, charger and kernel version
  ruled out; power drain found to recover the reader; the expired touch
  request found as a second cause of the slow unlock; both fixes added.
- 2026-12-16: switched to generation 109, no reboot. `kde-fingerprint` in
  the running system carries the wait step and `pam_u2f`; `early_stop`
  read `no` on both ports. After a 14 h suspend (00:56 to 15:00) the lock
  screen unlocked through the password authenticator; the journal does not
  show whether a touch was tried.
