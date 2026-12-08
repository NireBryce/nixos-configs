# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{
    nixos = { config, pkgs, ... }:
    let
        # The udev add rule below runs this: foregrounding the session wakes
        # the display, so inserting the YubiKey lights up the lock screen the
        # remove rule just locked. `loginctl activate 1` -- what this rule did
        # before -- activated *session 1*, and session ids increment across
        # relogins, so it kept drifting off the graphical session (it was 4,
        # not 1, on tenacity 2026-09-14). Only seated sessions qualify:
        # several of a user's sessions can report State=active at once (on
        # tenacity, an unseated class=manager session tied with the
        # graphical one), and the unseated ones cannot be foregrounded.
        # Absolute paths throughout: udev's RUN+ environment has no usable
        # PATH.
        wakeSession = pkgs.writeShellScript "yubikey-wake-session" ''
            target=
            fallback=
            for sid in $(${pkgs.systemd}/bin/loginctl list-sessions --no-legend | \
                          ${pkgs.gawk}/bin/awk -v user="$1" '$3 == user { print $1 }'); do
                seat=$(${pkgs.systemd}/bin/loginctl show-session "$sid" -p Seat --value)
                [ -n "$seat" ] || continue
                if [ "$(${pkgs.systemd}/bin/loginctl show-session "$sid" -p State --value)" = active ]; then
                    target=$sid
                    break
                fi
                [ -n "$fallback" ] || fallback=$sid
            done
            session=''${target:-$fallback}
            [ -n "$session" ] && exec ${pkgs.systemd}/bin/loginctl activate "$session"
        '';

        # Runs before pam_u2f in the lock screen's touch service (below).
        # Exits 0 once a YubiKey's HID interface exists, 1 after about 10 s
        # without one. The wait is what keeps a late plug-in working:
        # kscreenlocker stops retrying a service after more than three
        # failures less than 2 s apart (greeter/pamauthenticator.cpp,
        # m_failedCount), and pam_u2f with no key present fails at once.
        # Matches the same HID_NAME prefix as the udev rules below. Absolute
        # paths: pam_exec gives the script no usable PATH.
        waitForYubikey = pkgs.writeShellScript "lockscreen-wait-for-yubikey" ''
            for _ in $(${pkgs.coreutils}/bin/seq 20); do
                for uevent in /sys/class/hidraw/*/device/uevent; do
                    if ${pkgs.gnugrep}/bin/grep -q '^HID_NAME=Yubico YubiKey' "$uevent" 2>/dev/null; then
                        exit 0
                    fi
                done
                ${pkgs.coreutils}/bin/sleep 0.5
            done
            exit 1
        '';
    in {
        # summary: YubiKey: u2f PAM, udev lock/wake rules, pcscd, OATH app, ykman
        environment.systemPackages = with pkgs; [
            pam_u2f
            yubioath-flutter
            yubikey-manager
        ];

        # This is linux only, and the reference for the required services
        # and config below: see Dr. Duh NixOS config
        services = {
            udev = {
                extraRules = ''
                    # Any YubiKey model. HID_NAME varies by model and by which USB
                    # interfaces are enabled (FIDO+CCID, OTP+FIDO+CCID, FIDO, ...),
                    # and the remove event carries no ID_VENDOR_ID to match on
                    # instead, so match the shared prefix.
                    SUBSYSTEM=="hid",\
                    ACTION=="remove",\
                    ENV{HID_NAME}=="Yubico YubiKey*",\
                    RUN+="${pkgs.systemd}/bin/loginctl lock-sessions"

                    SUBSYSTEM=="hid",\
                    ACTION=="add",\
                    ENV{HID_NAME}=="Yubico YubiKey*",\
                    RUN+="${wakeSession} ${config.users.users.elly.name}"
                '';
                packages = [ pkgs.yubikey-personalization ];
            };
            pcscd.enable = true; # smartcard service
        };

        security.pam = {
            # Login with a YubiKey touch instead of a password (but see `login`
            # and the lock screen below, the two exceptions). One enable turns
            # u2f on for EVERY PAM service -- each service's u2fAuth defaults to
            # security.pam.u2f.enable (nixpkgs pam.nix) -- so login, sudo,
            # polkit and sshd all get the `sufficient` rule, and hosts without
            # the key plugged in fall through to the password. Not restated per
            # service: the default is the mechanism, and a per-service list
            # would drift from it.
            #
            # `authfile` is lowercase. Nixpkgs renamed
            # security.pam.u2f.authFile -> settings.authfile; settings is
            # freeform, so the camelCase spelling passed eval and reached
            # pam_u2f as an unknown module argument, which it discards
            # silently. Masked 2026-04..2026-09-14 because the explicit path
            # equaled pam_u2f's built-in default
            # ($XDG_CONFIG_HOME/Yubico/u2f_keys).
            u2f = {
                enable = true;
                settings = {
                    cue = true; # Tells user they need to press the button
                    authfile = "${config.users.users.elly.home}/.config/Yubico/u2f_keys";
                };
            };

            services = {
                # The one exception to u2f-first: `login`, which SDDM's stack pulls
                # in as a substack, checks the password before waiting on a touch.
                # A greeter collects the password before PAM runs, so u2f-first
                # blocked a correct password on a touch the greeter never showed --
                # and a wayland session's VT sits unclaimed for that whole wait:
                # switching VTs meanwhile spawns an autovt getty on it, and the
                # session dies on "Failed to take control of /dev/ttyN" (tenacity,
                # 2026-10-20). Offset from unix's order, as nixpkgs' `order` docs
                # require, so a correct password returns `sufficient` straight away;
                # an empty or wrong one falls through to the touch, ahead of deny.
                login.rules.auth.u2f.order =
                    config.security.pam.services.login.rules.auth.unix.order + 10;

                # The KDE lock screen takes the touch from `kde-fingerprint`, not
                # from `kde`. kscreenlocker runs `kde` (password) and, beside it,
                # `kde-fingerprint` as a background authenticator that it restarts
                # each time it fails (greeter/pamauthenticators.cpp). pam_u2f in
                # `kde` asked for one touch when the screen locked; once that
                # request expired, a touch did nothing until a password attempt
                # restarted the stack, and after a suspend it had always expired
                # (tenacity, 2026-12-07: unlocking needed 28 s and the password).
                # In `kde-fingerprint` a new touch request starts each time the old
                # one fails. nixpkgs keeps fprintd out of `kde` for the same reason
                # (plasma6.nix: it "can block password login").
                #
                # Stack: wait for a key (requisite), pam_u2f (sufficient), deny.
                # unixAuth is off so this service never asks for a password; only
                # `kde` does. nixpkgs defines `kde-fingerprint` only when fprintd is
                # enabled, which no host here does; with fprintd these rules would
                # merge into its stack. `quiet_log` stops pam_exec logging the
                # wait step's exit 1 at LOG_ERR (pam_exec.c): a locked host with
                # no key plugged in, cube included, fails it every 10 s.
                kde.u2fAuth = false;
                kde-fingerprint = {
                    unixAuth = false;
                    rules.auth.yubikey-present = {
                        order      = config.security.pam.services.kde-fingerprint.rules.auth.u2f.order - 10;
                        control    = "requisite";
                        modulePath = "${pkgs.pam}/lib/security/pam_exec.so";
                        args       = [ "quiet" "quiet_log" "type=auth" "${waitForYubikey}" ];
                    };
                };
            };
        };
    };
}

# ── history ─────────────────────────────────────────────────────────────────
#
# 2026-09-14 — three silent-failure modes closed, recorded because each one
# looked like it was working:
#
# - `settings.authFile` (camelCase) had been ignored by pam_u2f since the
#   module was written (by 2026-04): the rendered PAM line carried
#   `authFile=`, which pam_u2f discards as an unknown module argument. The
#   explicit `services.login/sudo.u2fAuth = true` beside it were restating a
#   default (u2fAuth defaults to u2f.enable per service) and went with the
#   rewrite.
# - Both udev rules matched HID_NAME exactly `Yubico YubiKey FIDO+CCID` (the
#   then-only key, USB 1050:0406). A second model, or re-enabling the OTP
#   interface on this one, would have silently stopped lock-on-remove.
# - The add rule ran `loginctl activate 1` — session 1, not VT 1 — replaced by
#   the wakeSession script. `xset` had been tried for the wake and doesn't
#   work from udev; that was the old INEEDFIX.
