# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki

{
    nixos = {
        # summary: keeps the VM-only tiny_power_button driver off the real power button

        # tiny_power_button is the kernel's power-button driver for VMs and
        # minimal systems with nothing in userspace to handle the key: a
        # press calls kill_cad_pid(SIGRTMIN+4), and systemd powers off at
        # once, before logind or the desktop sees the key. Its Kconfig says
        # `depends on !ACPI_BUTTON`, i.e. it replaces `button`; nixpkgs
        # builds both as modules, both alias acpi*:PNP0C0C:* and
        # acpi*:LNXPWRBN:*, so udev loads both and the first to bind the
        # button wins. When tiny wins, every press powers off, whatever
        # HandlePowerKey and PowerDevil say.
        #
        # Permanent: no host in the `boot` category wants tiny. durandal and
        # tenacity suspend on a press through `button` -> logind ->
        # PowerDevil; cube's logind powers off through `button` already,
        # with HandlePowerKey to change it. Upstream never makes the two
        # coexist, since its Kconfig assumes one is built: on 6.18.66 both
        # are platform drivers matching the same IDs, so without this line
        # which one binds is a probe-order race.
        #
        # The VM guests want the opposite and load tiny instead of `button`:
        # forge-runner-configuration.nix. The guests are not in this
        # category, so this blacklist never reaches them.
        #
        # Check on a host: `ls /sys/bus/platform/drivers/acpi-button/` lists
        # PNP0C0C:00, and /sys/bus/platform/drivers/tiny-power-button/ does
        # not exist.
        boot.blacklistedKernelModules = [ "tiny_power_button" ];
    };
}

# ── history ─────────────────────────────────────────────────────────────────
#
# 2026-10-20 to 2026-12-16 — added as a temporary workaround for 6.18.57
#
# On 6.18.55 a press suspended. 6.18.57 carried part of 6.19's rework that
# makes `button` a platform driver, without "ACPI: scan: Do not bind ACPI
# drivers to fixed event buttons", so tiny, still an ACPI driver, bound
# PNP0C0C:00 and every press powered off. Seen on tenacity 2026-10-20: `ls
# /sys/bus/acpi/drivers/tiny-power-button/` showed PNP0C0C:00, and a
# signal_generate trace showed acpi_ev_notify_dispatch -> kill_cad_pid. Same
# partial backport, other symptom:
# https://bbs.archlinux.org/viewtopic.php?pid=2312287
#
# The file then pinned `confirmedOn = "6.18.57"` and warned at eval on any
# other kernel. 6.18.58 to 6.18.60 finished the conversion upstream. Checked
# on tenacity 2026-12-16, kernel 6.18.66, from the built modules, with the
# blacklist still in place: tiny-power-button.ko registers through
# __platform_driver_register, and `button` (platform driver `acpi-button`)
# binds PNP0C0C:00. The ACPI-binding bug is gone, the probe-order race
# above remains, and no host wants tiny, so the blacklist became permanent
# and the warning was dropped.
