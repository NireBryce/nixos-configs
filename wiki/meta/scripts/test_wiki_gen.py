#!/usr/bin/env python3
"""Fixture tests for wiki_gen.py, the generator behind `just wiki-gen`.

Against the real tree a clean `--check` proves only that today's tables
match today's sources, not that a changed source would be noticed or that a
hand-written cell survives a rewrite. So this builds a small repo in a temp
directory (hosts.nix, host configs, categories, wiki pages carrying the
regions), changes a source fact on purpose, and asserts what `--check`
reports and what a write run produces. Pure stdlib; runs via
`just wiki-gen-test`, part of `just preflight` and so of CI.
"""
import contextlib, datetime, io, os, pathlib, subprocess, sys, tempfile, unittest
import unittest.mock

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import wiki_gen  # noqa: E402

# Marks a folder as a category outright (wiki/config-structure/module-files.md): the fixture's
# categories hold their modules directly, with no subfolder to make them one.
CATEGORY = '{ folderIsCategory = true; }\n'
HOSTS_NIX = '''{
    flake.nixosConfigurations = {
        nire-alpha = mkHost "x86_64-linux" config.flake.modules.nixos.alphaConfiguration;
        nire-beta  = mkHost "x86_64-linux" config.flake.modules.nixos.betaConfiguration;
        guest      = mkHost "x86_64-linux" config.flake.modules.nixos.guestConfiguration;
    };
    flake.darwinConfigurations = {
        nire-gamma = mkDarwinHost "aarch64-darwin" config.flake.modules.darwin.gammaConfiguration;
    };
}
'''
MOD = '''# This is a dirs-as-categories module file, which means its name is its
{
    CLASS = with pkgs; [ ];
}
'''
HOSTS_MD = '''# Hosts

<!-- generated:hosts-table -->

| Host | Class | Role | Wipes `/root`? | Tailnet name |
|---|---|---|---|---|
| `nire-alpha` | nixos | workstation | yes | `ts-alpha` |
| `nire-beta` | nixos | server | yes | `ts-beta` |
| `nire-gamma` | darwin | laptop | n/a | `ts-gamma` |

<!-- /generated -->

Prose after the table.
'''
INDEX_MD = '''# Categories

<!-- generated:categories-index-system -->
<!-- /generated -->

Between the tables.

<!-- generated:categories-index-homelab -->
<!-- /generated -->
'''
COUNTS_MD = '''# Counts

<!-- generated:module-counts -->
<!-- /generated -->
'''
SKILLS_MD = '''# Skills index

<!-- generated:skills-index -->
<!-- /generated -->
'''
SKILL = '''---
name: NAME
description: Does the thing.
when_to_use: Asked to do the thing | or its cousin.
---

# Body
'''


def quiet(fn, *args, **kw):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*args, **kw)


class Fixture(unittest.TestCase):
    # The recent-pages regions go stale whenever a test adds a page, which
    # most of these tests do for their own reasons, so they run every
    # region but those; class Recent covers them.
    only = frozenset(wiki_gen.REGIONS) - frozenset(wiki_gen.RECENT_REGIONS)

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        modules_dir = 'flake/modules/'
        self.write(modules_dir + 'host-config/hosts.nix', HOSTS_NIX)
        self.write(modules_dir + 'host-config/alpha-configuration.nix',
                   '{\n    includes.nixos = [ "impermanence" "homelab" ];\n}\n')
        self.write(modules_dir + 'host-config/beta-configuration.nix',
                   '{\n    includes.nixos = [ "boot" ];\n}\n')
        self.write(modules_dir + 'host-config/gamma-configuration.nix',
                   '{\n    includes.darwin = [ "boot" ];\n}\n')
        general_dir = modules_dir + 'general-config/'
        for cat, cls in [('general-config/boot', 'darwin'),
                         ('general-config/impermanence', 'nixos'),
                         ('homelab-config/homelab', 'nixos'),
                         ('homelab-config/homelab/backup', 'nixos'),
                         ('general-config/impermanence/rollback', 'homeManager')]:
            self.write(modules_dir + cat + '/defaults.nix', CATEGORY)
            self.write(modules_dir + cat + '/thing.nix', MOD.replace('CLASS', cls))
        self.write(general_dir + 'boot/other.nix', MOD.replace('CLASS', 'nixos'))
        for page in ('boot', 'impermanence', 'homelab', 'backup'):
            self.write(f'wiki/config-structure/categories/{page}.md', f'# {page}\n')
        self.write('wiki/fleet/hosts.md', HOSTS_MD)
        self.write('wiki/config-structure/categories/00-INDEX.md', INDEX_MD)
        self.write('wiki/config-structure/module-style-guide-for-agents.md', COUNTS_MD)
        self.write('wiki/meta/skills-index.md', SKILLS_MD)
        for name in ('beta-skill', 'alpha-skill'):
            self.write(f'.agents/skills/{name}/SKILL.md',
                       SKILL.replace('NAME', name))

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def read(self, rel):
        return (self.root / rel).read_text()

    def gen(self):
        return quiet(wiki_gen.run, self.root, True, self.only)

    def check(self):
        return quiet(wiki_gen.run, self.root, False, self.only)[0]

    def fill_hand_cells(self):
        path = self.root / 'wiki/config-structure/categories/00-INDEX.md'
        path.write_text(path.read_text().replace(' |  |', ' | some hosts |'))


class Hosts(Fixture):
    def test_renders_from_hosts_nix(self):
        self.gen()
        text = self.read('wiki/fleet/hosts.md')
        self.assertIn('| `nire-alpha` | nixos | workstation | yes | `ts-alpha` |', text)
        # beta imports no impermanence: derived, and bold as the exception
        self.assertIn('| `nire-beta` | nixos | server | **no** | `ts-beta` |', text)
        self.assertIn('| `nire-gamma` | darwin | laptop | n/a | `ts-gamma` |', text)
        self.assertNotIn('guest', text)  # no nire- prefix, not a fleet host
        self.assertTrue(text.endswith('<!-- /generated -->\n\nProse after the table.\n'))

    def test_idempotent(self):
        self.gen()
        before = {path: path.read_text() for path in (self.root / 'wiki').rglob('*.md')}
        _, notes = self.gen()
        self.assertEqual(notes, [])
        self.assertEqual(before, {path: path.read_text() for path in before})

    def test_source_change_is_stale_until_regenerated(self):
        self.gen()
        self.fill_hand_cells()
        self.assertEqual(self.check(), [])
        path = self.root / 'flake/modules/host-config/hosts.nix'
        path.write_text(path.read_text().replace('nire-beta  = mkHost', 'nire-beta  = mkDarwinHost'))
        findings = self.check()
        self.assertEqual(len(findings), 1)
        self.assertTrue(findings[0].startswith("STALE GENERATED  wiki/fleet/hosts.md: region 'hosts-table'"))
        self.assertIn('just wiki-gen', findings[0])
        self.gen()
        self.assertIn('| `nire-beta` | darwin | server | n/a | `ts-beta` |', self.read('wiki/fleet/hosts.md'))
        self.assertEqual(self.check(), [])

    def test_hand_edit_to_derived_cell_is_reverted_role_kept(self):
        self.gen()
        self.fill_hand_cells()
        path = self.root / 'wiki/fleet/hosts.md'
        path.write_text(path.read_text().replace('workstation | yes', 'big desk | no'))
        self.assertTrue(any(finding.startswith('STALE GENERATED') for finding in self.check()))
        self.gen()
        self.assertIn('| `nire-alpha` | nixos | big desk | yes |', self.read('wiki/fleet/hosts.md'))

    def test_new_host_gets_empty_role_finding(self):
        self.gen()
        self.fill_hand_cells()
        self.write('flake/modules/host-config/delta-configuration.nix',
                   '{\n    includes.nixos = [ ];\n}\n')
        path = self.root / 'flake/modules/host-config/hosts.nix'
        path.write_text(path.read_text().replace(
            '        guest', '        nire-delta = mkHost "x86_64-linux" x;\n        guest'))
        findings, _ = self.gen()
        self.assertEqual(findings, [
            "EMPTY HAND CELL  wiki/fleet/hosts.md: region 'hosts-table' row "
            "'nire-delta' has no Role -- it is hand-written; fill it in (the "
            "generated columns come from flake/modules/host-config/hosts.nix "
            "and each host's import list)"])
        self.assertIn('| `nire-delta` | nixos |  | **no** | `ts-delta` |', self.read('wiki/fleet/hosts.md'))

    def test_removed_host_reports_dropped_hand_text(self):
        self.gen()
        path = self.root / 'flake/modules/host-config/hosts.nix'
        path.write_text(path.read_text().replace(
            '        nire-beta  = mkHost "x86_64-linux" config.flake.modules.nixos.betaConfiguration;\n', ''))
        _, notes = self.gen()
        self.assertTrue(any("'`nire-beta`'" in note and "'Role': 'server'" in note for note in notes), notes)
        self.assertNotIn('nire-beta', self.read('wiki/fleet/hosts.md'))

    def test_missing_host_config_is_an_error_not_a_guess(self):
        (self.root / 'flake/modules/host-config/beta-configuration.nix').unlink()
        findings = self.check()
        self.assertTrue(any(finding.startswith("GEN ERROR  wiki/fleet/hosts.md: region 'hosts-table'")
                            and 'beta-configuration.nix' in finding for finding in findings), findings)


class Categories(Fixture):
    def test_split_nested_classes_and_pageless(self):
        self.gen()
        text = self.read('wiki/config-structure/categories/00-INDEX.md')
        system, homelab = text.split('Between the tables.')
        self.assertIn('| [boot](boot.md) | `general-config/boot/` | nixos, darwin |  |', system)
        self.assertIn('| [impermanence](impermanence.md) | `general-config/impermanence/` '
                      '(+ nested `rollback`) | nixos, homeManager |  |', system)
        self.assertNotIn('rollback](', system)  # no page, no row
        self.assertNotIn('homelab', system)
        self.assertIn('| [backup](backup.md) | `homelab-config/homelab/backup/` | nixos |', homelab)
        self.assertIn('| [homelab](homelab.md) | `homelab-config/homelab/` (+ nested `backup`) |', homelab)
        self.assertLess(homelab.index('[backup]'), homelab.index('[homelab]'))

    def test_imported_by_survives_and_dir_page_links(self):
        self.gen()
        self.fill_hand_cells()
        self.write('wiki/config-structure/categories/homelab/00-INDEX.md', '# homelab\n')
        (self.root / 'wiki/config-structure/categories/homelab.md').unlink()
        self.assertTrue(any('categories-index-homelab' in finding for finding in self.check()))
        self.gen()
        self.assertIn('| [homelab](homelab/00-INDEX.md) | `homelab-config/homelab/` '
                      '(+ nested `backup`) | nixos | some hosts |',
                      self.read('wiki/config-structure/categories/00-INDEX.md'))


class Counts(Fixture):
    def test_counts(self):
        self.gen()
        text = self.read('wiki/config-structure/module-style-guide-for-agents.md')
        n_nix = len(list((self.root / 'flake/modules').rglob('*.nix')))
        self.assertIn(f'| total `.nix` files under `flake/modules/` | {n_nix} |', text)
        self.assertIn('| header comment (`# This is a dirs-as-categories module…`) | 6 |', text)
        self.assertIn('| `# summary:` / `# package summary:` comment | 0 |', text)
        self.assertIn('| `with pkgs;` package lists | 6 |', text)


class Markers(Fixture):
    def test_unknown_missing_broken(self):
        self.gen()
        self.fill_hand_cells()
        path = self.root / 'wiki/config-structure/module-style-guide-for-agents.md'
        path.write_text('# Counts\n\n<!-- generated:no-such -->\n<!-- /generated -->\n')
        self.write('wiki/other.md', '# x\n\n<!-- generated:hosts-table -->\n| a |\n')
        findings = self.check()
        kinds = sorted(finding.split('  ')[0] for finding in findings)
        self.assertEqual(kinds, ['BROKEN REGION', 'MISSING REGION', 'UNKNOWN REGION'], findings)

    def test_markers_in_code_are_not_regions(self):
        self.gen()
        self.fill_hand_cells()
        self.write('wiki/style.md', '# s\n\nInline `<!-- /generated -->` and:\n\n```\n'
                   '<!-- generated:hosts-table -->\n| x |\n<!-- /generated -->\n```\n')
        self.assertEqual(self.check(), [])

    def test_sibling_may_carry_same_region(self):
        self.gen()
        self.fill_hand_cells()
        self.write('wiki/hosts-for-agents.md',
                   '# Hosts, for agents\n\n<!-- generated:hosts-table -->\n<!-- /generated -->\n')
        findings, _ = self.gen()
        # The copy starts without hand cells, so each row asks for its Role.
        self.assertEqual(len(findings), 3)
        self.assertTrue(all(finding.startswith('EMPTY HAND CELL  wiki/hosts-for-agents.md') for finding in findings))


PAGE = 'wiki/config-structure/architecture.md'
DIAGRAM_MD = '''# Architecture

<!-- diagram:module-layout -- note -->

old drawing

<!-- /diagram -->

after
'''
# Prints one node per category in the JSON document on stdin, standing in for
# `nix run <flake>#module-graph`, and records that it ran.
STUB_NIX = '''#!/usr/bin/env python3
import json, os, sys
with open(os.environ['STUB_LOG'], 'a') as log:
    log.write('ran\\n')
if os.environ.get('STUB_FAIL'):
    sys.stderr.write('boom\\n')
    sys.exit(1)
for name in json.load(sys.stdin)['categories']:
    print('node ' + name)
'''


class Diagram(Fixture):
    def setUp(self):
        super().setUp()
        self.write(PAGE, DIAGRAM_MD)
        self.bin = self.root / 'stub-bin'
        self.bin.mkdir()
        stub = self.bin / 'nix'
        stub.write_text(STUB_NIX)
        stub.chmod(0o755)
        self.log = self.root / 'stub.log'
        env = {'PATH': f'{self.bin}{os.pathsep}{os.environ["PATH"]}',
               'STUB_LOG': str(self.log)}
        patcher = unittest.mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)

    def runs(self):
        return self.log.read_text().count('ran') if self.log.exists() else 0

    def test_default_run_and_check_never_invoke_nix(self):
        self.gen()
        self.check()
        self.assertEqual(self.runs(), 0)
        self.assertIn('old drawing', self.read(PAGE))

    def test_diagram_redraws_between_the_delimiters_only(self):
        self.assertTrue(wiki_gen.write_diagram(self.root))
        text = self.read(PAGE)
        self.assertIn('```mermaid\nnode boot\n', text)
        self.assertNotIn('old drawing', text)
        self.assertTrue(text.startswith('# Architecture\n\n<!-- diagram:module-layout -- note -->\n\n```mermaid'))
        self.assertTrue(text.endswith('<!-- /diagram -->\n\nafter\n'))

    def test_second_draw_changes_nothing(self):
        wiki_gen.write_diagram(self.root)
        self.assertFalse(wiki_gen.write_diagram(self.root))

    def test_failed_draw_leaves_the_page(self):
        with unittest.mock.patch.dict(os.environ, {'STUB_FAIL': '1'}):
            with self.assertRaises(wiki_gen.GenError):
                wiki_gen.write_diagram(self.root)
        self.assertEqual(self.read(PAGE), DIAGRAM_MD)

    def test_missing_delimiter_is_an_error(self):
        self.write(PAGE, '# Architecture\n')
        with self.assertRaises(wiki_gen.GenError):
            wiki_gen.write_diagram(self.root)
        self.write(PAGE, DIAGRAM_MD.replace('<!-- /diagram -->', ''))
        with self.assertRaises(wiki_gen.GenError):
            wiki_gen.write_diagram(self.root)

    def test_cli_flag_returns_status(self):
        self.assertEqual(quiet(wiki_gen.main, ['wiki_gen.py', '--diagram', str(self.root)]), 0)
        with unittest.mock.patch.dict(os.environ, {'STUB_FAIL': '1'}):
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(quiet(wiki_gen.main, ['wiki_gen.py', '--diagram', str(self.root)]), 1)


class Skills(Fixture):
    def test_one_row_per_skill_sorted_with_escaped_pipes(self):
        self.gen()
        text = self.read('wiki/meta/skills-index.md')
        alpha = text.index('`alpha-skill`')
        self.assertLess(alpha, text.index('`beta-skill`'))
        self.assertIn('[`alpha-skill`](../../.agents/skills/alpha-skill/SKILL.md)', text)
        self.assertIn('| Does the thing. | Asked to do the thing \\| or its cousin. |', text)

    def test_a_reworded_description_makes_the_table_stale(self):
        self.gen()
        self.fill_hand_cells()
        self.assertEqual(self.check(), [])
        path = self.root / '.agents/skills/alpha-skill/SKILL.md'
        path.write_text(path.read_text().replace('Does the thing.', 'Does another thing.'))
        findings = [finding for finding in self.check() if 'skills-index' in finding]
        self.assertEqual(len(findings), 1)
        self.assertTrue(findings[0].startswith(
            "STALE GENERATED  wiki/meta/skills-index.md: region 'skills-index'"))
        self.gen()
        self.assertIn('Does another thing.', self.read('wiki/meta/skills-index.md'))
        self.assertEqual(self.check(), [])

    def test_a_skill_without_a_description_is_a_finding_not_a_blank_row(self):
        self.write('.agents/skills/bare/SKILL.md', '---\nname: bare\n---\n\n# Body\n')
        findings = [finding for finding in self.check() if 'skills-index' in finding]
        self.assertEqual(len(findings), 1)
        self.assertTrue(findings[0].startswith('GEN ERROR  wiki/meta/skills-index.md'))
        self.assertIn('has no description', findings[0])


RECENT_MD = '# {title}\n\n_Last modified: 2026-12-01_\n\n<!-- generated:{name} -->\n<!-- /generated -->\n'


class Recent(Fixture):
    """The recent-pages regions through wiki_gen.run: registered, written,
    and stale after the change each one tracks. recent_pages.py's own
    tests (test_recent_pages.py) cover ordering, limits and renames."""
    only = frozenset(wiki_gen.RECENT_REGIONS)

    def setUp(self):
        super().setUp()
        self.write('wiki/meta/recently-changed.md',
                   RECENT_MD.format(title='Changed', name='recently-changed'))
        self.write('wiki/meta/recently-created.md',
                   RECENT_MD.format(title='Created', name='recently-created'))
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True,
                       env=wiki_gen.recent_pages.git_env())

    def test_written_then_current(self):
        self.gen()
        self.assertEqual(self.check(), [])
        text = self.read('wiki/meta/recently-created.md')
        self.assertIn(f'| [boot](../config-structure/categories/boot.md) | '
                      f'`wiki/config-structure/categories/boot.md` | '
                      f'{datetime.date.today().isoformat()} |', text)

    def commit_all(self):
        # The user's global config is ignored, so its commit.gpgsign can't
        # prompt a signing agent from a test.
        env = {**wiki_gen.recent_pages.git_env(),
               'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'}
        for args in (['add', '-A'],
                     ['-c', 'user.name=t', '-c', 'user.email=t@t',
                      'commit', '-q', '--no-verify', '-m', 'x']):
            subprocess.run(['git', '-C', str(self.root), *args], check=True,
                           env=env)

    def test_a_bumped_date_and_a_new_page_make_them_stale(self):
        self.commit_all()
        self.gen()
        self.write('wiki/fresh.md', '# Fresh\n\n_Last modified: 2026-12-04_\n')
        stale = sorted(finding.split("'")[1] for finding in self.check())
        self.assertEqual(stale, ['recently-changed', 'recently-created'])

    def test_not_a_git_checkout_is_a_gen_error(self):
        import shutil
        self.gen()
        shutil.rmtree(self.root / '.git')
        findings = self.check()
        self.assertEqual(len(findings), 1, findings)
        self.assertTrue(findings[0].startswith(
            'GEN ERROR  wiki/meta/recently-created.md'), findings)


if __name__ == '__main__':
    unittest.main()
