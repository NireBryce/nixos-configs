# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki

# summary: Stop the USB hub retrying the internal SD reader once it fails.
#
# The internal SD card reader (Genesys 05e3:0764) sits on port 1 of xHCI
# 0000:c3:00.3: usb2-port1 on the USB3 bus, usb1-port1 its USB2 peer. It
# sometimes stops answering, and a reboot does not bring it back: only a full
# power drain did (charger out, power held, cold boot; 2026-12-05). While it
# is stuck, the hub spends 30-45 s after every resume retrying it (four
# address attempts and a port power cycle). The YubiKey is on the same
# controller, so the lock screen's touch prompt waited on that loop.
#
# early_stop gives the port two attempts and then "ignore[s] all future
# connections until this attribute is clear" (Linux
# Documentation/ABI/testing/sysfs-bus-usb). The port remembers this across
# suspend; a reboot re-creates the port and clears it. While the reader
# works, early_stop never triggers, so the SD slot keeps working. Once it
# triggers, the slot is gone until the next cold boot -- which is the only
# thing that recovered the reader anyway.
#
# Not fixed by this: whatever makes the reader stop answering. Ruled out on
# 2026-12-05: root-hub runtime PM (power/control=on, still failed), the card
# (removed, still failed), the charger, and kernel 6.18.63 -> 6.18.66.
# Investigation: wiki/experiments/tenacity-sd-reader-enumeration.md.
#
# Applied by udev when the hub driver binds to the controller's root hubs,
# and again on coldplug. The ports do not exist before the hub binds, and
# have no subsystem of their own to match. The bus number (usb1/usb2) comes
# from probe order, so the rule matches the PCI address and the script
# globs the port. The attempts made at boot, before udev runs, still use
# the default retries; the boot does not wait on them. A switch installs
# the rule without re-running it, so the setting appears at the next boot
# (2026-12-16: early_stop read "no" on both ports after a switch).
{
    nixos = { pkgs, ... }:
    let
        setEarlyStop = pkgs.writeShellScript "sd-reader-early-stop" ''
            for port in /sys"$1"/usb*-port1; do
                [ -e "$port/early_stop" ] && echo yes > "$port/early_stop"
            done
            exit 0
        '';
    in {
        services.udev.extraRules = ''
        ACTION=="add|bind", SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_interface", KERNEL=="*-0:1.0", DRIVER=="hub", KERNELS=="0000:c3:00.3", RUN+="${setEarlyStop} %p"
        '';
    };
}
