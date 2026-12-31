# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{
    nixos = { pkgs, ... }: {
        # summary: client and disk-image tooling for the VMs libvirt.nix hosts

        # Split from libvirt.nix so that file stays about the daemon and its
        # options. Nothing here configures libvirtd; it is all things you run
        # against it.
        #
        # `libvirt` and `qemu` themselves are deliberately absent: the libvirtd
        # module already puts cfg.package and cfg.qemu.package into
        # environment.systemPackages, so `virsh` and `qemu-img` are on PATH
        # already and listing them here would pin a second copy. `spice-gtk` is
        # out for the same reason -- virtualisation.spiceUSBRedirection in
        # libvirt.nix installs it, for the polkit actions that go with the
        # setuid spice-client-glib-usb-acl-helper wrapper.
        #
        # `quickemu` was removed 2026-12-16: its package builds its own QEMU
        # (`qemu.override { smbdSupport = true; }`), a second QEMU of about
        # 1 GiB beside libvirtd's, and no host had a quickemu VM.
        environment.systemPackages = with pkgs; [
            virt-viewer     # standalone SPICE/VNC console, no virt-manager needed
            virt-top        # top(1) for domains
            guestfs-tools   # virt-cat, virt-df, virt-sysprep, virt-customize
            # The plain libguestfs package has no appliance, the small VM that
            # guestfish boots to open a disk image (seen on nire-cube, 2026-12-31).
            libguestfs-with-appliance   # guestfish, and its library

            # Windows guest paravirt drivers, as an ISO to attach at install
            # time -- storage and network in a Windows guest are unusably slow
            # or absent until they are loaded. Unfree; allowUnfree is already
            # set system-side in basic-nix-settings.nix.
            virtio-win
        ];
    };
}

# history
#
# 2026-11-04 to 2026-12-30: guestfs-tools and libguestfs were left out
# because nixpkgs marked libguestfs broken and the nire-cube toplevel did
# not evaluate with them listed.
