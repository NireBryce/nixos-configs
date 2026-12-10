# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{
    nixos = { pkgs, ... }: {
        # package summary: rom -- progress display for nix builds, replaces nix-output-monitor (`nom`)
        environment.systemPackages = with pkgs; [
            rom # `rom` flamboyant nix output monitor                  https://github.com/manic-systems/rom
        ];
    };
}
