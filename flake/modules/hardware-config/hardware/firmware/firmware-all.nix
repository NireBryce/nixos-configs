# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{ inputs, ... }:
{
    nixos = {
        # Leave hardware.enableAllFirmware off. It adds a fixed list of extra
        # packages to every host whatever its hardware, and one that fails to
        # build stops the whole system from building (2026-12-28:
        # facetimehd-calibration, MacBook webcam files, on nire-cube). A host
        # that needs one of them adds it in its own hardware module:
        #   hardware.firmware = [ pkgs.<name> ];
        hardware.enableRedistributableFirmware = true;
        # A package that a host adds that way can be unfree; the shared config
        # sets allowUnfree.
        nixpkgs.config = inputs.self.lib.nixpkgs.config;
    };
}
