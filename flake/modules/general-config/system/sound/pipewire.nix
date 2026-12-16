# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{
    nixos = { pkgs, ... }: {
        security.rtkit.enable = true; # https://nixos.wiki/wiki/PipeWire
        hardware.bluetooth.package = pkgs.bluez5-experimental;
        services.pipewire = {
            enable = true;
            wireplumber.enable = true;
            alsa.enable = true;
            alsa.support32Bit = true;
            pulse.enable = true;
        };
        # No Bluetooth settings: WirePlumber's defaults pick the roles and
        # codecs. Setting `bluez5.roles` replaces the whole default list
        # (see history below).

        # from https://github.com/jpas/etc-nixos/blob/365e5301e559af29eafec7f7c391f1c84b6c6477/profiles/hardware/sound.nix#L18
        systemd.user.services.pipewire-pulse = {
            bindsTo = [ "pipewire.service" ];
            after = [ "pipewire.service" ];
        };
        # pipewire also set in graphics.extraPackages presumably for hdmi/displayport
        # audio
    };
}

# history
#
# Until 2026-12-16 this module set Bluetooth properties: first in a
# WirePlumber 0.4 Lua file with misspelled `bluez6.*` keys, which WirePlumber
# 0.5 never read (issue #674), then (#677, 2026-12-16) in
# `services.pipewire.wireplumber.extraConfig."51-bluez-config"` as
# `bluez5.enable-sbc-xq`, `bluez5.enable-msbc`, `bluez5.enable-hw-volume` and
# `bluez5.roles = [ hsp_hs hsp_ag hfp_hf hfp_ag ]`. Once the keys applied,
# the roles list left a WH-1000XM5 on nire-tenacity with only `off` and the
# `headset-head-unit` profiles and no A2DP sink. Removed the whole block in
# favor of WirePlumber's defaults.
