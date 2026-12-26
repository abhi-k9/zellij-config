"""Failure paths that must preserve a usable config on every supported host."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import copy
import hashlib
import io
import os
import subprocess
import sys
import unittest
from unittest import mock

from test_regressions import ROOT, Workspace
from zjconfig import cli, common, install, kdl, launcher, network, plugin_files, preferences, runtime, updates, versions


class RobustnessTests(Workspace):
    def legacy_powershell_copy(self):
        self.bin.mkdir()
        old = self.bin / 'zj.ps1'
        content = b'# zellij-config launcher\n# Previous release\n'
        old.write_bytes(content.replace(b'\n', b'\r\n'))
        known = mock.patch.object(install, 'LEGACY_PS1_HASHES', {hashlib.sha256(content).hexdigest()})
        known.start()
        self.addCleanup(known.stop)
        return old

    def test_launcher_refresh_retires_only_shipped_powershell_copy(self):
        old = self.legacy_powershell_copy()
        for _ in range(2):
            install.install_launcher(ROOT, self.bin)
            self.assertFalse(old.exists())
            for name in ('zj.cmd', 'zj-pwsh.ps1'):
                self.assertEqual((self.bin / name).read_bytes(), (ROOT / 'launcher' / name).read_bytes())
        for content in (b'# zellij-config launcher\n# local edit', b'personal script'):
            old.write_bytes(content)
            with redirect_stdout(io.StringIO()) as messages:
                install.install_launcher(ROOT, self.bin)
            self.assertEqual(old.read_bytes(), content)
            self.assertIn('may shadow zj.cmd', messages.getvalue())

    def test_launcher_refresh_preserves_powershell_copy_on_collision(self):
        old = self.legacy_powershell_copy()
        original = old.read_bytes()
        for name in ('zj.cmd', 'zj-pwsh.ps1'):
            collision = self.bin / name
            collision.write_bytes(b'personal launcher')
            install.install_launcher(ROOT, self.bin)
            self.assertEqual(collision.read_bytes(), b'personal launcher')
            self.assertEqual(old.read_bytes(), original)
            collision.unlink()

    def test_interrupted_powershell_migration_restores_old_launcher(self):
        old = self.legacy_powershell_copy()
        original = old.read_bytes()
        replace = os.replace

        def interrupt_after_rename(src, dest):
            replace(src, dest)
            if src == old:
                raise KeyboardInterrupt

        with mock.patch.object(os, 'replace', side_effect=interrupt_after_rename), self.assertRaises(KeyboardInterrupt):
            install.install_launcher(ROOT, self.bin)
        self.assertEqual(old.read_bytes(), original)
        for name in (*install.LAUNCHERS, '.zellij-config'):
            self.assertFalse((self.bin / name).exists())

    def test_launcher_install_preserves_binary_and_directory_collisions(self):
        self.bin.mkdir()
        # Include invalid UTF-8 to exercise wrapper ownership checks on an existing binary.
        original = b'\xff\xfe\x00unrelated executable'
        (self.bin / 'zj').write_bytes(original)
        (self.bin / 'zj.cmd').mkdir()
        (self.bin / 'zj.cmd/keep').write_bytes(b'keep')
        install.install_launcher(ROOT, self.bin)
        self.assertEqual((self.bin / 'zj').read_bytes(), original)
        self.assertEqual((self.bin / 'zj.cmd/keep').read_bytes(), b'keep')
        self.assertEqual((self.bin / 'zj-pwsh.ps1').read_bytes(), (ROOT / 'launcher/zj-pwsh.ps1').read_bytes())
        self.assertTrue((self.bin / '.zellij-config/manage.py').is_file())

    def test_interrupted_wrapper_update_rolls_back_helpers_and_wrappers(self):
        self.bin.mkdir()
        helper = self.bin / '.zellij-config'
        (helper / 'zjconfig').mkdir(parents=True)
        for name in ['manage.py', 'zjconfig/cli.py', 'versions.json']:
            (helper / name).write_bytes(b'previous')
        wrapper = self.bin / 'zj'
        wrapper.write_bytes(b'# zellij-config launcher (previous)')
        replace = os.replace

        def interrupt_after_rename(src, dest):
            replace(src, dest)
            if dest == self.bin / 'zj.cmd':
                raise KeyboardInterrupt

        with mock.patch.object(os, 'replace', side_effect=interrupt_after_rename), self.assertRaises(KeyboardInterrupt):
            install.install_launcher(ROOT, self.bin)
        self.assertEqual((helper / 'manage.py').read_bytes(), b'previous')
        self.assertEqual(wrapper.read_bytes(), b'# zellij-config launcher (previous)')
        self.assertFalse((self.bin / 'zj.cmd').exists())
        self.assertFalse((self.bin / 'zj-pwsh.ps1').exists())

    def test_install_checks_and_deploys_release_notice(self):
        source = self.clone()
        notice = source / 'licenses/zjstatus.txt'
        self.setup_config(source)
        installed = self.target / 'third-party-licenses' / notice.name
        self.assertEqual(installed.read_bytes(), notice.read_bytes())
        notice.write_bytes(b'incomplete')
        with self.assertRaisesRegex(common.ConfigError, 'Missing required MIT notice'):
            self.setup_config(source)
        self.assertEqual(installed.read_bytes(), (ROOT / 'licenses' / notice.name).read_bytes())

    def test_setup_rejects_incomplete_dependency_notices(self):
        source = self.clone()
        notice = source / 'licenses/zjstatus-dependencies.txt'
        self.setup_config(source)
        installed = self.target / 'third-party-licenses' / notice.name
        original = notice.read_bytes()
        self.assertEqual(installed.read_bytes(), original)
        notice.write_bytes(original[:-100])
        with self.assertRaisesRegex(common.ConfigError, 'dependency notices'):
            self.setup_config(source)
        self.assertEqual(installed.read_bytes(), original)

    def test_invalid_release_archives_never_install_a_binary(self):
        for system in ['Linux', 'Windows']:
            with self.subTest(system=system), mock.patch.object(versions.platform, 'system', return_value=system), \
                    mock.patch.object(versions.platform, 'machine', return_value='amd64'), \
                    mock.patch.object(versions, 'verified_asset', return_value=b'broken'), \
                    self.assertRaisesRegex(common.ConfigError, 'archive'):
                versions.install_zellij(ROOT, self.bin)
        self.assertFalse(self.bin.exists())

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'POSIX named pipes')
    def test_plugin_cache_never_opens_a_named_pipe(self):
        path = self.base / 'cached.wasm'
        os.mkfifo(path)
        with self.assertRaisesRegex(common.ConfigError, 'Invalid plugin file'):
            plugin_files.verified_file(path, {})
        runtime.store_if_changed(path, b'repaired')
        self.assertEqual(path.read_bytes(), b'repaired')

    def test_deeply_nested_cache_does_not_block_launch(self):
        stamp = self.base / 'cache.json'
        stamp.write_bytes(b'[' * 3000 + b']' * 3000)
        self.assertEqual(updates.cache_data(stamp), {})

    def test_dangling_slashdash_is_a_configuration_error(self):
        for text in ['/-', 'node /-', 'plugins { item /-']:
            with self.subTest(text=text), self.assertRaises(common.ConfigError):
                kdl.parse(text)

    def test_version_schema_requires_an_integer(self):
        pins = common.load_versions(ROOT)
        for schema in [True, 1.0, '1']:
            invalid = copy.deepcopy(pins)
            invalid['schema'] = schema
            with self.subTest(schema=schema), self.assertRaises(common.ConfigError):
                common.validate_versions(invalid)

    def test_corrupt_deployment_ledger_reports_an_incomplete_scan(self):
        config = self.base / 'config.kdl'
        config.write_text('plugins {}\n', encoding='utf-8')
        ledger = self.base / '.zellij-config-versions.json'
        for data in [[], {'plugins': [None]}, {'schema': True, 'plugins': []}]:
            ledger.write_bytes(common.json_bytes(data))
            with self.subTest(data=data), mock.patch.object(network, 'github_release') as fetch, \
                    redirect_stdout(io.StringIO()) as output:
                self.assertEqual(launcher.launch(['--check-updates', str(config)]), 2)
                self.assertIn('Could not check plugin pins', output.getvalue())
                fetch.assert_not_called()

    def test_oversized_preference_change_preserves_existing_file_and_dry_run(self):
        config = self.base / 'config.kdl'
        config.write_bytes((ROOT / 'config.kdl').read_bytes())
        file = self.base / preferences.LOCAL_FILE
        previous = common.json_bytes({'schema': 1, 'theme': 'catppuccin-mocha'})
        file.write_bytes(previous)
        # Unicode makes encoded bytes exceed the budget before character count.
        for extra in [[], ['--dry-run']]:
            file.write_bytes(previous)
            with self.subTest(extra=extra), redirect_stderr(io.StringIO()) as error:
                result = cli.main(['configure', '--config-dir', str(self.base),
                                   '--theme', '雪' * 22000, *extra])
                self.assertEqual(result, 1)
                self.assertIn('64 KiB', error.getvalue())
                self.assertEqual(file.read_bytes(), previous)

    def test_source_edit_cannot_introduce_an_unverified_deployment_alias(self):
        source = self.clone()
        private_tempdir = install.private_tempdir
        changed = False

        def edit_after_validation(parent, prefix):
            nonlocal changed
            stage = private_tempdir(parent, prefix)
            if prefix.startswith(self.target.name + '.stage-') and not changed:
                changed = True
                config = source / 'config.kdl'
                old = common.plugin_url(common.load_versions(source)['plugins'][0])
                config.write_text(config.read_text(encoding='utf-8').replace(
                    old, 'https://example.invalid/unverified.wasm'), encoding='utf-8')
            return stage

        with mock.patch.object(install, 'private_tempdir', side_effect=edit_after_validation):
            self.setup_config(source)
        self.assertTrue(changed)
        locations = kdl.plugin_locations((self.target / 'config.kdl').read_text(encoding='utf-8'))
        self.assertTrue(all(location.startswith('file:') for location in locations), locations)

    def test_native_validation_decodes_utf8_diagnostics_without_a_utf8_locale(self):
        script = '''
from pathlib import Path
import subprocess, sys
from unittest import mock
from zjconfig import common, install
run = subprocess.run
def native(*args, **kwargs):
    return run([sys.executable, '-c',
                "import sys; sys.stdout.buffer.write(bytes.fromhex('e99baa')); sys.exit(1)"], **kwargs)
try:
    with mock.patch.object(install.subprocess, 'run', side_effect=native):
        install.validate_kdl(Path(sys.argv[1]), sys.executable)
except common.ConfigError as error:
    sys.stdout.buffer.write(str(error).encode('utf-8'))
else:
    raise AssertionError('Invalid config unexpectedly passed')
'''
        environment = dict(os.environ, PYTHONPATH=str(ROOT / 'tools'), PYTHONUTF8='0',
                           PYTHONCOERCECLOCALE='0', LC_ALL='C')
        result = subprocess.run([sys.executable, '-c', script, str(self.base)], env=environment,
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('雪'.encode('utf-8'), result.stdout)

    def test_update_scan_keeps_private_urls_and_control_sequences_out_of_notices(self):
        config = self.base / 'config.kdl'
        urls = ['https://user:secret@github.com/org/repo/releases/download/v1/name.wasm',
                'https://example.invalid/plugin.wasm?key=secret',
                'https://github.com/org/repo/releases/download/%1B%5B2J/name.wasm',
                'https://github.com/../repo/releases/download/v1/name.wasm',
                'https://github.com/org/repo/releases/download/v1/one.wasm',
                'https://github.com/org/repo/releases/download/v2/two.wasm']
        with mock.patch.object(updates, 'state_directory', return_value=self.base), \
                mock.patch.object(network, 'github_release', return_value={'tag_name': 'v2'}) as fetch:
            result = updates.cached_scan(config, urls, now=100)
            fetch.assert_called_once_with('org/repo')
            self.assertEqual(result.checked, 2)
            self.assertTrue(result.different)
            self.assertTrue(result.incomplete)
            self.assertNotIn('secret', ''.join(result.lines))
            self.assertTrue(all(line.isprintable() for line in result.lines))
            self.assertNotIn(b'secret', next(self.base.glob('*.json')).read_bytes())

    def test_bad_cache_deadline_cannot_suppress_updates_indefinitely(self):
        config = self.base / 'config.kdl'
        with mock.patch.object(updates, 'state_directory', return_value=self.base), \
                mock.patch.object(updates, 'spawn_detached') as spawn:
            stamp, _ = updates.scan_cache(config, [])
            stamp.write_bytes(common.json_bytes({'next': 10**14}))
            updates.background_updates(config, [], now=100)
            spawn.assert_called_once()
            self.assertIsNotNone(updates.cached_scan(config, [], now=101))

    def test_case_colliding_plugin_paths_are_rejected_on_every_platform(self):
        for field in ['name', 'asset']:
            pins = common.load_versions(ROOT)
            pins['plugins'].append(dict(pins['plugins'][0], name='other', asset='other.wasm'))
            pins['plugins'][1][field] = pins['plugins'][0][field].capitalize()
            with self.subTest(field=field), self.assertRaisesRegex(common.ConfigError, 'duplicate'):
                common.validate_versions(pins)

    def test_deeply_nested_json_reports_a_preference_error(self):
        (self.base / preferences.LOCAL_FILE).write_bytes(b'[' * 3000 + b']' * 3000)
        with self.assertRaises(common.ConfigError):
            preferences.read_settings(self.base)

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'POSIX named pipes')
    def test_preference_pipe_is_rejected_before_open(self):
        os.mkfifo(self.base / preferences.LOCAL_FILE)
        with self.assertRaisesRegex(common.ConfigError, 'regular file'):
            preferences.read_settings(self.base)

    @unittest.skipIf(os.name == 'nt', 'POSIX directory modes')
    def test_setup_and_restore_keep_private_staging_permissions(self):
        self.old()
        self.target.chmod(0o755)
        self.setup_config()
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o700)
        self.setup_config(restore=True)
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o700)
        self.assertIn('ORIGINAL CONFIG', (self.target / 'config.kdl').read_text())
