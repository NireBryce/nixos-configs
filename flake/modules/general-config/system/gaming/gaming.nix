# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{
    nixos = { pkgs, ... }: {
        #* steam - (fhs)
        programs.steam = {
            enable = true;
            remotePlay.openFirewall = true; # Open ports in the firewall for Steam Remote Play
            # Off 2026-09-26: no host runs a Source dedicated server, and this opened
            # 27015 TCP+UDP on every interface. Uncomment when one does.
            # dedicatedServer.openFirewall = true;
            gamescopeSession.enable = true; # third party gamescope compositor
            localNetworkGameTransfers.openFirewall = true;
            # Installs protontricks overridden with extraCompatPaths. Listing
            # pkgs.protontricks in systemPackages as well (until 2026-09-27)
            # put a second, plain build beside it, both claiming
            # bin/protontricks.
            protontricks.enable = true;
            # proton-ge-bin is GE-Proton from nixpkgs: it shows up in Steam's
            # compatibility tool list and updates with the flake lock, so
            # protonup-qt downloads are no longer needed for it.
            extraCompatPackages = with pkgs; [
                proton-ge-bin
                steamtinkerlaunch
            ];

            # extest is left off. nixpkgs' extest.enable preloads only the
            # i686 libextest.so, and the Steam client has been 64-bit
            # (~/.local/share/Steam/steamrt64/steam) since at least
            # 2026-11-28, so the loader skips the library and it translates
            # nothing. The preload would also reach every game Steam starts,
            # in Gaming Mode as well as Plasma.
        };

        environment.systemPackages = with pkgs; [
            protonup-qt
            mangohud
            steamtinkerlaunch

            # SteamTinkerLaunch needs these and they aren't in the package?
            xxd
            xdotool
            xwininfo
            yad
        ];
    };
}
