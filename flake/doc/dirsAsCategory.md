# `dirsAsCategory`, and the trailhead out of it

> **History since 2026-10-16.** The shims and `_lib/category-collector.nix`
> this note describes were replaced by the `dirs-as-categories` flake input:
> no shims, categories found from the tree's shape, module names from
> filenames. [`../../wiki/config-structure/module-files.md`](../../wiki/config-structure/module-files.md) is
> the current design and why. Kept for the reasoning and the history below,
> which still explain categories; the collector's last version is
> `git show 5808bfe2:flake/modules/_lib/category-collector.nix`. The
> trailhead out of categories still applies in spirit: dirs-as-categories'
> `includes` lists are what a per-module opt-in would edit.

> **Written by Claude Code.** A working note, not documentation: it records how one mechanism here works and what it cost to find out. Accurate as far as it was checked, and more thorough about its own reasoning than a human would bother being.


Two things: how the category mechanism works and why it is shaped the way it is,
and — if you ever want to — how to convert it to per-module opt-in.

**Nothing here is a recommendation to convert.** Categories were chosen
deliberately (`0c0b5f0`), and repaired rather than replaced during the
flake-parts port. This document exists so that decision stays reversible by
someone who wasn't there, not to argue against it.

---

## How it works

Every category directory holds a copy of `dirsAsCategory.nix`. Since
2026-08-27 that copy is a small shim — the actual logic lives in one place,
`modules/_lib/category-collector.nix`, and every copy is now byte-identical
(confirmed by hashing all of them; before this change three had drifted by a
comment word, and `packages-config/_templates/dirsAsCategory.nix`, inert because
`import-tree` ignores `/_` paths, carried an extra header paragraph — see
`history` below for why that drift didn't need fixing on its own):

```nix
{ config, lib, ... }:
let
  shimFile = __curPos.file;
  findModulesRoot = dir: if baseNameOf dir == "modules" then dir else findModulesRoot (dirOf dir);
in
import (findModulesRoot (dirOf shimFile) + "/_lib/category-collector.nix") {
  inherit config lib shimFile;
}
```

(Code only; every copy also carries the same short header comment.)

`shimFile = __curPos.file` has to stay in the shim, not move into the
shared file: `__curPos.file` resolves to wherever that token is written in
source, at parse time, so if the shared file computed it, every category would
resolve to the shared file's own path instead of the caller's. The collector
derives two things from it: the category's directory (`dirOf`) and **the
shim's own filename** (`baseNameOf`), which it uses both to skip the shim and
to recognise a nested category. No shim filename is written down in the
collector, `modules.py` or `tools/docchecks/tree.py` (the scripts find shims by their
`_lib/category-collector.nix` import), so renaming every shim together needs
no other change. `findModulesRoot`
walks up to find `modules/` so the shim can reach `_lib/` from any nesting
depth with the same text everywhere — **not** via `inputs.self`, which
looks like the obvious depth-independent path and does not work here: unlike
a NixOS module's use of `inputs.self` (evaluated downstream once `self`
already exists), a `dirsAsCategory.nix` shim is itself one of the flake-parts
modules that compose `self`, so referencing `inputs.self` from inside it
forces the very fixed point it contributes to and fails as `infinite
recursion encountered`. Confirmed by trying it before writing the walk-up
version.

The shared file derives the category name from the shim's directory, walks
it collecting `.nix` filenames (skipping anything whose name starts with `_`,
as import-tree does), and declares one aggregate per module class:

```nix
categoryName = baseNameOf categoryDir;   # categoryDir = dirOf shimFile
# …
flake.modules.nixos.${categoryName}.imports       = importsFor "nixos";
flake.modules.homeManager.${categoryName}.imports = importsFor "homeManager";
flake.modules.darwin.${categoryName}.imports      = importsFor "darwin";
```

`importsFor` resolves the collected names to real module references and drops
any name that class does not declare:

```nix
declaredIn = class: name: config.flake.modules.${class} ? ${name};
moduleFor  = class: name: config.flake.modules.${class}.${name};
importsFor = class: map (moduleFor class) (lib.filter (declaredIn class) collectedNames);
```

(`forClass` and `collectModules` until 2026-10-15; renamed, behaviour
unchanged.)

**Membership is therefore implicit: a module belongs to the category of the
directory it is filed in.** Adding a module is a one-file change — create the
file in the right place and it is in. That is the mechanism's whole appeal.

**Every `.nix` file under the directory counts, at any depth** — including
one sitting directly beside the shim, which is skipped by name. Subdirectories
are grouping only. (Until 2026-09-28 files directly in a category's own
directory were skipped; see History.) `category-collector.nix`'s header has a
worked tree diagram.

**A nested category (`hardware-config/hardware/amd/`, `homelab`'s seven children,
`packages-config/development/langs`, ...) is referenced by name instead of
walked from scratch by every ancestor.** If a subdirectory owns its own
`dirsAsCategory.nix`, the collector adds that subdirectory's own name to the
list — `importsFor` then resolves it exactly like a plain module name, because
a nested category's aggregate lives in the same `flake.modules.<class>`
namespace a leaf module's does, and the "always define all three classes,
even empty" rule below guarantees it exists for every class regardless of
what that subtree actually collected.

Getting delegation right took two wrong attempts, both caught by
evaluating rather than by reading the diff — History has both.

### Reading membership as data

Since 2026-10-15 the collector also publishes what it collected, as
`flake.categoryGraph.<category> = { dir; files; nested; }` (option declared
in `modules/category-graph.nix`): the category's directory, the module files
it collects itself, and the names of the categories nested directly in it,
paths relative to `modules/`. It comes from the same directory walk
(`entriesUnder`) that `collectedNames` reads names from, so it cannot drift
from the import lists, and it reads only `readDir` -- never `flake.modules` -- so
it adds no self-reference. Read it with `nix eval --json ./flake#categoryGraph`
rather than parsing files.

Adding it changed no host: every NixOS and darwin toplevel and every Home
Manager activation drvPath was identical before and after, and breaking
the walk on purpose did move cube's, so the refactored walk is the live one.
The same held for the readability rewrite that followed (new names,
`host-fingerprint.nix` fingerprints identical too).

### Things that are load-bearing

- **Always define all three classes, even when the filtered list is empty.**
  Making the attribute itself conditional — `lib.optionalAttrs (importsFor … != [])` —
  looks tidier and recurses: computing the attribute names of
  `flake.modules.nixos` would require reading `flake.modules.nixos`. Empty
  aggregates are harmless. Conditional ones are not.
- **The class filter is not optional.** A directory cannot know what a module
  declares. `micro.nix` declares only `homeManager`; without the filter,
  `flake.modules.nixos.editors` asks for `config.flake.modules.nixos.micro`,
  which does not exist.
- **Nested categories overlap their parents on purpose.** `hardware-config/hardware` and
  `hardware-config/hardware/amd` both collect `amdcpu` and `amdgpu`, because a category's
  collection reaches through its nested ones. That gives coarse and fine handles on the same modules. It looks
  like a bug and is not.
- **Every shim must share one filename.** The collector recognises a nested
  category by the *calling* shim's own filename, so a lone renamed shim stops
  being seen as a category by its parent. (Until 2026-09-28 the name was
  hardcoded in the collector instead, and a rename from `dirsAsProvides.nix`
  once left it stale: nested categories collected a phantom module called
  `dirsAsCategory`, masked by the class filter.) `just modules`' `shims`
  check reports a shim whose name or contents drifted from the rest.
- **Modules must take their name from their filename.** The collector looks
  each file up as `<filename minus .nix>`, so a module declaring a hardcoded,
  different name is in no category and nothing errors. `just modules`'
  `names` check reports one.

### Verifying a change to it

The self-reference — reading `config.flake.modules.<class>` from a file that
also *defines* an attribute in it — is the part that can plausibly blow up. It
resolves cleanly today, but that was established by building a model with
flake-parts' exact option type and `apply`
(`flake-parts/extras/modules.nix:33,72`) and evaluating it, not by reasoning.
Do the same rather than assuming, and check three things: a category imports
only modules declaring its class, an imported module's config actually applies,
and no category name is missing.

---

## What the alternative is

The sibling `flake-parts` branch uses per-module opt-in instead. Each module
declares which aggregates it belongs to, next to its own definition:

```nix
{ config, ... }:
{
    flake.modules.homeManager.pkgs-cli.imports =
        [ config.flake.modules.homeManager.ripgrep ];

    flake.modules.homeManager.ripgrep = { pkgs, ... }: {
        home.packages = [ pkgs.ripgrep ];
    };
}
```

`flake.modules.<class>.<name>` is a `deferredModule`, so many files can define
the same aggregate and the module system merges them. A separate `roles.nix`
declares only the hierarchy between aggregates; nothing lists a roster.

### Why you might want it

- **Directory and membership come apart.** A module can live wherever it reads
  best and still belong to whatever aggregate is right. Under categories, moving
  a file changes what installs it — which cuts against the whole reason this
  repo uses `import-tree` (paths carry no meaning).
- **One module, several aggregates, no duplication.** Today the only way a
  module joins two categories is to sit under both, or for one category to
  nest inside the other.
- **Roles get cheap.** `base` / `desktop` / `handheld` with modules opting into
  more than one is awkward to express through directories, and it is exactly
  what a second host needs. This is the strongest reason, and it becomes real
  the moment tenacity comes back.
- **It is explicit.** You can grep a module and see where it goes.

### What it costs

- **~150 one-line additions**, one per module.
- **No file lists a roster any more.** There is no `desktop.nix` to open. The
  sibling branch answers this with `just modules`, a static-analysis script that
  reconstructs membership, plus `--reverse` to invert it. If you convert, port
  that in the same change or the layout gets genuinely hard to read — this was
  raised there *after* adoption and the script is what settled it.
- **A new silent failure mode.** Omit the opt-in line and nothing happens: the
  module is valid, evaluates cleanly, installs nothing, and no evaluation can
  ever produce an error. Categories cannot fail this way, because membership is
  automatic. The sibling branch runs a reachability check as a flake check
  specifically to cover this, and it is not optional there.
- **Name collisions merge instead of erroring.** Module names share one
  namespace per class, so a copy-paste that forgets to rename yields one module
  silently carrying both configs. Their `add-pkg.sh` refuses duplicate names for
  this reason.

---

## How to convert, if you decide to

Order matters; each step's precondition is the previous one.

1. **Get a fingerprint first.** Capture
   `nixosConfigurations.<host>.config.system.build.toplevel.drvPath` and an
   attribute sample (`environment.systemPackages` names, `systemd.services`,
   `users.users`, `environment.etc`) on a tree that evaluates. A fingerprint of
   a broken tree is worthless, and this refactor is meant to preserve behaviour
   exactly.

2. **Decide the aggregate names before touching files.** The natural choice is
   to keep the existing category names — `development`, `editors`, `gui-other`,
   `linux-utils`, `nix-utils`, `shell-apps`, `terminals`, and the `general-config/*` ones —
   so the conversion changes only *how* membership is established, not what the
   groups are called. `aspect-durandal.nix`'s `moduleList` is then still the
   host's roster, unchanged. Renaming at the same time makes the diff
   unreviewable.

3. **Generate the opt-in lines from the categories themselves.** The current
   `dirsAsCategory` output *is* the answer key: for each category, the list of
   modules and the classes each declares. Emit one `imports` line per
   module/class pair and insert it above that module's own declaration. Do this
   mechanically — hand-editing 150 files invites exactly the omission that has
   no error.

4. **Keep an intermediate tier if the roles are ever going to differ.** Package
   categories feeding a role, rather than each package joining the role
   directly, is what lets a host take some categories and not others later
   without touching 100+ files.

5. **Delete the `dirsAsCategory.nix` copies last**, once the opt-in lines are in
   and the fingerprint matches. Deleting first means the tree stops working and
   you lose the ability to diff against it. (This count was 24 when first
   written and is 37 as of the 2026-08-27 refactor below — recount rather than
   trusting either number; nothing here derives it mechanically.)

6. **Add the reachability check in the same change.** Not after. Step 3's
   failure mode is silent, and it is the only one that no amount of evaluating
   will surface. `git show flake-parts:linux-flake/scripts/modules.py` is a
   starting point; note it deliberately uses two different edge models —
   segment-scoped for display, file-level for the check — because segment
   scoping loses `let`-bound references and reported 119 of 160 modules as dead.

Expect `drvPath` to change from import reordering alone: permuting
`environment.systemPackages` changes the hash without changing the package set.
Compare sets, not hashes.

---

## History

**2026-08-27 — factored out of 37 duplicated copies.** Before this, every
`dirsAsCategory.nix` (38 of them, `_templates`' inert copy included) carried
the full ~35-line logic inline, copy-pasted. Hashing all of them first found
they weren't quite identical — one comment word
(`"Subcategories are directories at this level"` vs `"... , ie under ./"`)
had drifted across three files, and the inert `_templates` copy carried an
extra explanatory header paragraph plus a reference to the mechanism's
pre-rename filename, `dirBasedProvides.nix`. None of that was a behavior
difference — every copy still produced the same `collectModules`/`forClass`
logic — so none of it needed preserving as `history` anywhere: it was drift
in wording, not a stranded decision or a bug.

The refactor moves the logic into `modules/_lib/category-collector.nix`
(kept out of `import-tree`'s sweep the same way `nirePackages/_lib/` and
`nirePackages/_templates/` already are — any path containing `/_`), leaving
each copy as the two-line shim shown above. Verified by getting `drvPath`
fingerprints for `nire-durandal` and `nire-cube` (the deepest nested-category
user, via `homelab`) before touching anything, converting one file
(`general-config/boot/`) first and re-checking before rolling out to the rest, and
confirming both hosts' `drvPath` came back **byte-identical**, not just
attribute-equal, after all 37 were converted. `just modules` stayed clean
throughout.

Reaching the shared file was tried via `inputs.self` first, specifically
because it looked like the obvious depth-independent path; it isn't one, for
the reason in the code comment above, and cost one throwaway single-file
test (`general-config/boot/`, still under version control at that point so nothing was
lost) to find out before it would have been baked into all 37.

**The same session also added nested-category delegation, in three passes**
— see "A nested category ... is referenced by name" above for the mechanism
that shipped; the two wrong versions follow this paragraph. Worth recording here specifically because of how close it
came to shipping quietly wrong at each intermediate step: the first version
was dead code (never fired at this repo's actual nesting depth), which meant
the very fingerprint checks that verified the rest of this refactor —
byte-identical `drvPath` on `durandal` and `cube` — passed for that version
too, for the mundane reason that nothing had actually changed, not because
delegation was safe. Making it fire at the real depth is what surfaced the
`libvirt-vm-llm-sandbox` drop, and only because that specific case was
checked by evaluating `config.systemd.services` directly rather than
trusting `drvPath` equality to keep holding as the code changed further. The
fix (`bareModulesOf`, carrying a nested category's own bare files along with
the delegated reference) was then verified the same way, plus a full
attribute-set diff (`environment.systemPackages`, `systemd.services`,
`users.users`) against the pre-refactor baseline on every one of the six
configurations, not just the one that had already broken once. A green
fingerprint check proves the version you ran it against; it says nothing
about the next edit, which is why the fix got the same treatment as the bug
that preceded it, not just a spot-check on the one host already known to be
at risk.

The two wrong versions:

- **First version: dead code.** The boundary check lived only inside
  `collectModules`, which `modulesOf` invokes already *inside* each of
  `categoryDir`'s immediate subdirectories — so the check never got to
  examine an immediate subdirectory as a delegation candidate, only a third
  level of nesting this repo doesn't have anywhere. The `drvPath` fingerprint
  used to verify the refactor came back byte-identical for this version too,
  for the mundane reason that nothing had actually changed, not because it
  was safe.
- **Second version: live, but silently wrong.** Applying the same check one
  level up (so `hardware` delegates to `amd`'s aggregate and `homelab`
  delegates to `virtualization`'s) made it fire at the real depth, and
  silently dropped `libvirt-vm-llm-sandbox` from `nire-cube`'s
  `systemd.services` entirely. Cause: `virtualization-cube.nix` (the
  `nire-llm-sandbox` VM's cube wiring — both since removed, 2026-08-28; see
  `wiki/meta/history.md`) sat bare in `homelab-config/homelab/virtualization/`'s own root,
  deliberately excluded from the
  `virtualization` category's own aggregate (a `.nix` file bare in a
  category's own root was then collected by nothing — the rule removed
  2026-09-28, below) — but it reached `nire-cube` at all only because
  `homelab` used to walk into `virtualization/` independently, as *its*
  subdirectory, where a bare file one level in was never excluded (see
  `wiki/config-structure/categories/virtualization.md`'s "This exclusion is category-scoped,
  not tree-scoped" section). Delegating straight to `virtualization`'s
  aggregate collapsed that independence and lost exactly that file.
  Confirmed by evaluating `nire-cube`'s `config.systemd.services` before and
  after, not just reasoned about.

The fix that actually shipped delegates AND separately re-collects any bare
`.nix` files sitting directly in the nested category's own root — the files
its own aggregate deliberately excludes, that a plain recursive walk would
otherwise still have swept in. That's `bareModulesOf` in
`category-collector.nix`. Verified against all six configurations
(`nire-durandal`, `nire-cube`, `nire-tenacity`, `nire-lego`,
`nire-llm-sandbox`, `nire-lysithea`): `environment.systemPackages`,
`systemd.services`, and `users.users` all came back exactly identical to the
pre-refactor baseline, `libvirt-vm-llm-sandbox` included. `drvPath` itself
does shift on most hosts — expected, per "Expect `drvPath` to change from
import reordering alone" below, since a nested category is now referenced
once instead of having its modules listed a second time.

**2026-09-28 — the subdirectories-only exception removed.** From the first
version (`54a8f036`, 2026-04-11) a category skipped the `.nix` files sitting
directly in its own directory. That version also exposed each subdirectory
as its own handle (`<category>/<subdir>`), so a module had to sit in a
subdirectory to have a handle to join, and the category directory was
expected to hold only the shim. The per-subdirectory handles didn't survive
the flake-parts port; the exception did, unremarked, and cost two
workarounds:

- A file directly in a top-level category reached no host, with no error.
  AGENTS.md, both module style guides, `modules.py add` (which refused such
  paths) and `modules.py orphans` (which excluded a file's own category from
  what reaches it) all carried the rule so nobody would trip on it.
- When nested categories switched to delegation by name (2026-08-27, above),
  a nested category's own top-level files — excluded from its aggregate —
  would have reached nothing at all, so the collector gained `bareModulesOf`
  to add them back into the parent.

It was also used on purpose once: `virtualization-cube.nix`, cube's VM
wiring, sat directly in `homelab-config/homelab/virtualization/` so it
reached cube through `homelab` without joining `virtualization`, which
durandal imported at the time (agent-lessons-learned §38 on why a VM definition
shouldn't ride along with shared libvirt setup).

Checked before removing it:

- **Nested categories never depended on it.** The first nested shims
  (`0c0b5f06`, 2026-06-02) came seven weeks after the exception. Without it,
  a nested category's top-level files are in its own aggregate and reach
  the parent through that, so `bareModulesOf` has nothing left to do.
- **Only seven files were affected**, all directly in nested categories:
  `virtualization-cube.nix`, `terminal-multiplexers/tmux/tmux.nix`, and five in
  `shell-apps/text-tools/`. Found by running the old and new collector
  over all 40 category directories and diffing the collected names.
- **No host imports a parent category together with one nested under it,**
  and none imports those three nested categories directly. That matters
  because flake-parts sets no `key` on `flake.modules` entries
  (`extras/modules.nix`: `# TODO: set key?`), so a module reached twice is
  evaluated twice.
- **No new name collisions.** Names come from filenames whichever category
  collects a file; `just modules` checks them the same way either way
  (agent-lessons-learned §34, §35).

The change: the collector lost the exception and `bareModulesOf`;
`virtualization-cube.nix` moved to `host-config/cube/vms/` (renamed
`cube-vm/` 2026-09-29), cube-only
because only cube's configuration imports the `cube` category; `modules.py`
`orphans` and `add` dropped their copies of the rule. Verified with
`scripts/host-fingerprint.nix` on every configuration (`nire-durandal`,
`nire-cube`, `nire-tenacity`, `forge-runner`, `nire-lysithea`): every sampled
attribute identical before and after, `libvirt-vm-forge-runner` included.
Every toplevel `drvPath` moved; `nix-diff` traced each one to Home Manager's
package environment (`home-manager-path`, plus `-fonts` and
`-applications` on lysithea), whose `chosenOutputs` held the same entries
in a different order — import reordering, per "Expect `drvPath` to change"
above.

**2026-09-28 — the shim names itself; `_` paths skipped.** The collector
used to hardcode `"dirsAsCategory.nix"` twice (to skip the shim, and to spot
a nested category), and `modules.py`/`check_docs.py` hardcoded it again.
Now each shim passes its own path (`shimFile`) and the collector takes the
filename from it; the scripts find shims by their import of
`_lib/category-collector.nix`. The walk also skips `_`-prefixed entries,
matching import-tree: helpers like `VMs/_lib/libvirt-vm.nix` used to be
collected as names (`libvirt-vm`) and dropped only because no module
declared them. `modules.py` gained `names` and `shims` checks, with fixture
tests (`just modules-test`). Verified: every configuration's fingerprint,
`drvPath` included, byte-identical before and after; the renamed-shim and
`_`-skip paths exercised directly against a throwaway tree.

## Related reading

- `2026-08-08-PORT-PLAN-(COMPLETED).md` — Phase 2d, where the
  repair-not-replace decision was made.
- `git show flake-parts:SESSION-HANDOFF.md` §6 — the sibling branch's account of
  the opt-in pattern: what it replaced, its four failure modes, and the
  mechanics of converting ~140 files to it.
