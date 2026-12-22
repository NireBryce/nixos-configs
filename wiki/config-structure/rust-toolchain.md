# Rust toolchain

_Last modified: 2026-12-22_

`flake/modules/packages-config/development/langs/rust/rust.nix` installs two
Rust toolchains into `environment.systemPackages`. One is nixpkgs' `cargo`,
`rustc`, `rustfmt`, `clippy` and `rust-analyzer`. The other is `rustup`,
whose package ships a proxy binary under each of those tools' names. Only
one file per name can be on PATH, and the mix that wins does not work until
rustup has a toolchain. It applies to each host whose
`host-config/<host>-configuration.nix` lists the `development` category in
`includes.nixos`; `grep -n '"development"' flake/modules/host-config/`
names them. `rust.nix` has only a `nixos` class, so the `development` entry
in `elly-home-manager.nix` does not install it.

## Contents

- [What is on PATH](#what-is-on-path)
- [What breaks](#what-breaks)
- [Fixing it](#fixing-it)
- [Related](#related)

## What is on PATH

Every one of these packages has the default `meta.priority`, so the
`system-path` buildEnv keeps one file per path by its collision rule, not by
anything `rust.nix` chooses. Check which package each name resolves to:

```sh
for tool in rustc cargo rustfmt cargo-clippy rust-analyzer; do
    printf '%s -> %s\n' "$tool" "$(readlink -f "$(command -v $tool)")"
done
```

On nire-tenacity, 2026-12-22:

```
rustc -> /nix/store/...-rustup-1.29.3/bin/rustup
cargo -> /nix/store/...-cargo-1.99.1/bin/cargo
rustfmt -> /nix/store/...-rustup-1.29.3/bin/rustup
cargo-clippy -> /nix/store/...-rustup-1.29.3/bin/rustup
rust-analyzer -> /nix/store/...-rustup-1.29.3/bin/rustup
```

`cargo` is nixpkgs'; the rest are rustup's proxies. `system-path` references
nixpkgs' `rustc` only through its `man` output: none of its binaries are
linked in.

## What breaks

A rustup proxy runs the tool from the default toolchain under
`~/.rustup/toolchains/`. With no default set, every proxied command fails, and
so does nixpkgs' `cargo`, because it runs `rustc` from PATH:

```
$ rustc --version
error: rustup could not choose a version of rustc to run, because one wasn't specified explicitly, and no default is configured.
help: run 'rustup default stable' to download the latest stable release of Rust and set it as your default toolchain.
$ cargo build      # in a fresh `cargo new` project
error: rustup could not choose a version of rustc to run, ...
```

`cargo build` exits 101. Running `rustup default stable` makes the proxies
work, with a toolchain rustup downloads rather than the one nixpkgs pins.

## Fixing it

`rust.nix` has to drop one side; which one has not been decided:

- **Drop `rustup`.** PATH gets nixpkgs' whole toolchain, which builds with
  nothing in `~/.rustup`. Switching toolchains or adding targets then needs
  nixpkgs or a project dev shell.
- **Drop nixpkgs' `cargo`, `rustc`, `rustfmt`, `clippy` and
  `rust-analyzer`.** PATH gets rustup's proxies only, and each user runs
  `rustup default stable` once.

After either change, rerun the check under "What is on PATH": every name
should resolve to the same package.

## Related

- The `builtins.removeAttrs rustc [ "doc" ]` in `rust.nix` keeps nixpkgs'
  standard-library HTML docs (about 0.7 GiB) out of `system-path`; its
  comment explains why picking `rustc.out` is not enough.
