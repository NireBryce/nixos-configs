# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{ inputs, ... }:
{
    homeManager = {
        # `nixpkgs.config` cannot be set here. Home Manager is NixOS-managed
        # with useGlobalPkgs, which makes it reject every `nixpkgs.*` option
        # outright rather than ignore it. allowUnfree therefore comes from the
        # nixos module below, which applies to the same pkgs instance.
        #
        # This also drops the `allowUnfreePredicate = (_: true)` workaround for
        # home-manager issue #2942 that used to sit here. If unfree packages
        # start failing in home config, that is the first thing to look at.
    };

    nixos = { config, lib, ... }: {
        # Delete channel symlinks left from before channels were disabled.
        # nixpkgs' pre-switch check (nixos/modules/config/nix-channel/
        # pre-switch-check.sh) warns on every switch while they exist, and
        # Nix may still read them when NIX_PATH is unset
        # (https://github.com/NixOS/nix/issues/9574). Only symlinks named
        # like channel profiles are removed. Pre-switch checks run before
        # activation, so the switch that first runs this still prints the
        # warning; the next one does not.
        system.activationScripts.remove-stale-channels = lib.mkIf (!config.nix.channel.enable) ''
            remove_channel_links() {
                local directory="$1"
                [[ -d "$directory" ]] || return 0
                find "$directory" -maxdepth 1 -type l \
                    \( -name channels -o -name channels_root -o -name 'channels-*-link' \) \
                    -printf 'removing stale channel link %p\n' -delete
            }
            remove_channel_links /nix/var/nix/profiles/per-user/root
            while IFS=: read -r _ _ _ _ _ home _; do
                [[ -n "$home" && "$home" != / ]] || continue
                remove_channel_links "$home/.nix-defexpr"
                remove_channel_links "$home/.local/state/nix/profiles"
            done < <(getent passwd)
        '';

        # https://github.com/nix-community/nixd/blob/main/nixd/docs/configuration.md
        # set $NIX_PATH env to your flake input.
        # maybe lets things expecting channels work better
        nix = {
            nixPath = [ "nixpkgs=${inputs.nixpkgs}" ];

            settings = {
                trusted-users = [ "root" ];
                # Who may talk to the Nix daemon at all (default "*").
                # wheel only, 2026-09-26: service accounts (cube's
                # `container`, DynamicUser units) have no business
                # building or fetching. root is always allowed.
                allowed-users = [ "@wheel" ];
                experimental-features = [
                    "nix-command"
                    "flakes"
                ];
            };

            # FIX: `comma` fix https://github.com/nix-community/comma/issues/43 (25.12.01)
            # make nix-index not use channels https://github.com/nix-community/nix-index/issues/167
            channel.enable = false;
        };

        nixpkgs.config = inputs.self.lib.nixpkgs.config;
    };

    # Same reasoning as the nixos block, minus nix.channel.enable -- not
    # confirmed to exist on nix-darwin, and channel management is a much
    # smaller concern on a machine nobody points at nixos-unstable by
    # habit, so it was left out rather than guessed at.
    darwin = {
        nix = {
            nixPath = [ "nixpkgs=${inputs.nixpkgs}" ];
            settings = {
                trusted-users = [ "root" ];
                experimental-features = [
                    "nix-command"
                    "flakes"
                ];
            };
        };
        nixpkgs.config = inputs.self.lib.nixpkgs.config;
    };
}
