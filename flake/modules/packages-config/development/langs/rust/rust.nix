# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{
    nixos = { pkgs, ... }: {
        # package summary: rust -- Rust toolchain (rustc, cargo, rustup, clippy, LSP)

        # rustup's proxies take the place of nixpkgs' rustc, rustfmt, clippy
        # and rust-analyzer on PATH, and fail until a rustup toolchain is set:
        # wiki/config-structure/rust-toolchain.md.
        environment.systemPackages = with pkgs; [
            cargo
            # Without its `doc` output: the standard library's HTML docs, about
            # 0.7 GiB. `documentation.doc.enable` (on by default) adds `doc` to
            # environment.extraOutputsToInstall, and buildEnv installs every
            # extra output the package has, even when one output is picked
            # with `rustc.out`. Removing the attribute is what keeps it out.
            # `rustup doc` serves docs for rustup's own toolchains.
            (builtins.removeAttrs rustc [ "doc" ])
            rustup
            rustfmt
            clippy
            rust-analyzer
        ];
    };
}
