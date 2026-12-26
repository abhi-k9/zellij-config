"""Preference ownership, real-parser integration and captured startup arguments.

The native startup fixture captures argv instead of opening an interactive TUI;
terminal key handling, rendering and application recovery need on-machine tests.
"""
from __future__ import annotations

import json
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
from unittest import mock

from test_regressions import ROOT, Workspace
from zjconfig import cli, common, install, kdl, launcher, network, plugin_files, preferences, runtime, updates
from zjconfig.layouts import COMPACT_LAYOUTS, LAYOUTS


class ConfigurationTests(Workspace):
    def source(self):
        directory = self.base / 'source with spaces 雪'
        directory.mkdir()
        shutil.copy2(ROOT / 'config.kdl', directory / 'config.kdl')
        shutil.copy2(ROOT / 'versions.json', directory / 'versions.json')
        shutil.copytree(ROOT / 'layouts', directory / 'layouts')
        shutil.copytree(ROOT / 'plugins', directory / 'plugins')
        return directory

    def configure(self, directory, *arguments):
        return cli.main(['configure', '--config-dir', str(directory), *arguments])

    def test_offline_startup_defers_maintenance_and_network_imports(self):
        # Use a fresh interpreter so the test suite's own imports cannot mask
        # regressions. Stop at the same native handoff on Unix and Windows.
        source = self.source()
        probe = """
import os, subprocess, sys
sys.path.insert(0, sys.argv[1])
from zjconfig import cli

def handoff(*args):
    raise SystemExit(0)

os.execv = subprocess.call = handoff
for args in (['--help'], ['keys', 'close', 'pane'], ['sessions'], [], ['-n', 'zjstatus']):
    try:
        code = cli.main(['launch', '--', *args])
    except SystemExit as exit_status:
        code = exit_status.code
    assert code == 0, (args, code)
    unwanted = {'zjconfig.updates', 'zjconfig.network', 'zjconfig.versions', 'zjconfig.install',
                'zjconfig.check', 'urllib.request', 'http.client', 'argparse'}
    assert not unwanted.intersection(sys.modules), (args, unwanted.intersection(sys.modules))
"""
        env = dict(os.environ, ZELLIJ_CONFIG_FILE=str(source / 'config.kdl'), ZELLIJ_CONFIG_DIR=str(source),
                   ZJ_ZELLIJ_BIN=sys.executable, ZJ_OFFLINE='1', ZJ_STATE_DIR=str(self.base / 'state'))
        result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', probe, str(ROOT / 'tools')],
                                env=env, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_shipped_layout_inventory_and_plugin_choices(self):
        expected = {'default', 'minimal', 'dev', 'zjstatus'}
        self.assertEqual(set(LAYOUTS), expected)
        self.assertEqual(set(COMPACT_LAYOUTS), expected - {'zjstatus'})
        source = self.source()
        paths = {name + suffix for name in expected for suffix in ('.kdl', '.swap.kdl')}
        self.assertEqual({p.name for p in (source / 'layouts').glob('*.kdl')}, paths)
        for name in expected:
            with self.subTest(layout=name):
                self.assertEqual(self.configure(source, '--layout', name, '--dry-run'), 0)
                plan = runtime.resolve_launch(source / 'config.kdl', ['--config-dir', str(source), '-n', name])
                self.assertEqual(plan.name, name)
                self.assertEqual(plan.native, name != 'zjstatus')
                self.assertEqual([pin['name'] for pin, _ in plan.selected], ['zjstatus'] if name == 'zjstatus' else [])
        with self.assertRaises(common.ConfigError):
            preferences.validate_settings({'schema': 1, 'layout': []})

    def test_unmanaged_config_uses_native_resources_and_preserves_arguments(self):
        source = self.source()
        file = source / 'config.kdl'
        file.write_text('plugins {}', encoding='utf-8')
        args = ['--config', str(file)]
        resources = self.base / 'native'
        with mock.patch.dict(os.environ, {'ZELLIJ_CONFIG_DIR': ''}), \
                mock.patch.object(runtime, 'default_directory', return_value=resources):
            plan = runtime.resolve_launch(file, args)
            self.assertEqual(plan.source, resources / 'layouts')
            self.assertEqual(runtime.prepare(file, args, self.base / 'state'), args)
            alternate = self.base / 'explicit'
            plan = runtime.resolve_launch(file, [*args, '--config-dir', str(alternate)])
            self.assertEqual(plan.source, alternate / 'layouts')
        self.assertFalse((self.base / 'state').exists())

    def test_doctor_predicts_launch_paths_without_creating_state(self):
        source = self.source()
        self.configure(source, '--layout', 'minimal')
        state = self.base / 'state'
        output = io.StringIO()
        with mock.patch.dict(os.environ, {'ZJ_STATE_DIR': str(state), 'ZJ_ZELLIJ_BIN': sys.executable,
                                          'ZELLIJ_CONFIG_FILE': str(source / 'config.kdl')}), \
                mock.patch('subprocess.run', return_value=mock.Mock(stdout='zellij 0.46.2', returncode=0)), \
                redirect_stdout(output):
            self.assertEqual(cli.main(['launch', '--', 'doctor', '--config-dir', str(source)]), 0)
        self.assertFalse(state.exists())
        # Compare doctor's read-only prediction with the files a real preparation step creates.
        args = runtime.prepare(source / 'config.kdl', ['--config-dir', str(source)], state, offline=True)
        snapshot = Path(args[1])
        layouts = next(n.arguments[0] for n in kdl.parse(snapshot.read_text(encoding='utf-8')) if n.name == 'layout_dir')
        for value in [sys.executable, source / 'config.kdl', source / 'layouts', Path(layouts), snapshot.parent]:
            self.assertIn(str(value), output.getvalue())

    def test_legacy_preference_only_removed_on_explicit_write(self):
        source = self.source()
        path = source / preferences.LOCAL_FILE
        for value in ('popup', 'status', 'native', None, 'off'):
            raw = {'schema': 1, 'profile': 'classic', 'theme': 'nord', 'quit_confirmation': value}
            before = common.json_bytes(raw)
            path.write_bytes(before)
            self.assertNotIn('quit_confirmation', preferences.read_settings(source))
            self.assertEqual(self.configure(source), 0)
            self.assertEqual(self.configure(source, '--layout', 'dev', '--dry-run'), 0)
            args = runtime.prepare(source / 'config.kdl', [], self.base / 'state', offline=True)
            self.assertIn('on_quit "ask_quit"', Path(args[1]).read_text(encoding='utf-8'))
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(self.configure(source, '--layout', 'dev'), 0)
            self.assertEqual(common.read_json(path), {'schema': 1, 'profile': 'classic',
                                                     'theme': 'nord', 'layout': 'dev'})

    def test_compact_launch_skips_download_cache_verification_and_background_updates(self):
        source = self.source()
        shutil.rmtree(source / 'plugins')
        state = self.base / 'state'
        with mock.patch.dict(os.environ, {'ZJ_OFFLINE': '', 'ZJ_NO_UPDATE_CHECK': '', 'ZJ_AUTO_UPDATE_CHECK': '1', 'ZJ_STATE_DIR': str(state),
                                          'ZELLIJ_CONFIG_FILE': str(source / 'config.kdl')}), \
                mock.patch.object(launcher, 'zellij_executable', return_value=sys.executable), \
                mock.patch.object(launcher.os, 'execv'), mock.patch.object(launcher.subprocess, 'call'), \
                mock.patch.object(runtime, 'cached_plugin') as acquire, \
                mock.patch.object(updates, 'background_updates') as worker:
            for args in ([], ['-nminimal'], ['--layout=dev'], ['attach', '--create', 'work'], ['a', 'existing']):
                launcher.launch(args)
            self.assertFalse(state.exists())
            self.configure(source, '--layout', 'zjstatus')
            launcher.launch(['-s', 'new', '-n', 'dev'])
            self.configure(source, '--layout', 'minimal')
            launcher.launch([])
        acquire.assert_not_called()
        worker.assert_not_called()
        self.assertFalse(list(state.rglob('*.wasm')))

    def test_missing_metadata_allows_compact_but_never_bypasses_bar_integrity(self):
        source = self.source()
        config = source / 'config.kdl'
        (source / 'versions.json').unlink()
        state = self.base / 'state'
        self.assertIn(str(config), runtime.prepare(config, [], state))
        with self.assertRaisesRegex(common.ConfigError, 'mismatched zjstatus pin'):
            runtime.prepare(config, ['-n', 'zjstatus'], state, offline=True)
        self.assertFalse(state.exists())

    def test_optional_custom_and_overridden_layouts_require_verified_bytes(self):
        source = self.source()
        (source / 'plugins/zjstatus.wasm').write_bytes(b'corrupt')
        config = source / 'config.kdl'
        state = self.base / 'state'
        layout = source / 'layouts/zjstatus.kdl'
        for args in (['-n', 'zjstatus'], ['--layout=zjstatus'], ['-lcustom'], ['-l', str(layout)],
                     ['--layout-string', layout.read_text(encoding='utf-8')], ['options', '--default-layout', 'zjstatus']):
            with self.subTest(args=args), self.assertRaisesRegex(common.ConfigError, 'checksum'):
                runtime.prepare(config, args, state, offline=True)
        shutil.copy2(layout, source / 'layouts/default.kdl')
        with self.assertRaisesRegex(common.ConfigError, 'checksum'):
            runtime.prepare(config, [], state, offline=True)
        (source / 'plugins/zjstatus.wasm').unlink()
        self.configure(source, '--layout', 'zjstatus')
        with self.assertRaisesRegex(common.ConfigError, 'No verified local copy'):
            runtime.prepare(config, [], state, offline=True)
        with config.open('a', encoding='utf-8') as stream:
            stream.write('\nload_plugins { zjstatus; }\n')
        with self.assertRaisesRegex(common.ConfigError, 'No verified local copy'):
            runtime.prepare(config, ['-n', 'dev'], state, offline=True)

    def test_configure_dry_run_merge_and_reset_leave_source_kdl_untouched(self):
        source = self.source()
        before = {p: p.read_bytes() for p in source.rglob('*.kdl')}
        self.assertEqual(self.configure(source, '--profile', 'classic', '--dry-run'), 0)
        self.assertFalse((source / preferences.LOCAL_FILE).exists())
        self.assertFalse((source / '.zj-preferences.lock').exists())
        self.assertEqual(self.configure(source, '--profile', 'classic'), 0)
        self.assertEqual(self.configure(source, '--timezone', 'UTC', '--git-status', 'off'), 0)
        raw = common.read_json(source / preferences.LOCAL_FILE)
        self.assertEqual(raw['profile'], 'classic')
        self.assertEqual(raw['timezone'], 'UTC')
        self.assertFalse(raw['git_status'])
        self.assertEqual(self.configure(source, '--reset', '--dry-run'), 0)
        self.assertTrue((source / preferences.LOCAL_FILE).is_file())
        self.assertEqual(self.configure(source, '--reset'), 0)
        self.assertFalse((source / preferences.LOCAL_FILE).exists())
        self.assertEqual(before, {p: p.read_bytes() for p in source.rglob('*.kdl')})

    def test_invalid_changes_do_not_replace_existing_preferences(self):
        source = self.source()
        self.assertEqual(self.configure(source, '--profile', 'classic'), 0)
        file = source / preferences.LOCAL_FILE
        previous = file.read_bytes()
        self.assertEqual(self.configure(source, '--timezone', 'Not/ARealTimezone'), 1)
        self.assertEqual(self.configure(source, '--reset', '--profile', 'portable'), 1)
        self.assertEqual(self.configure(source, '--project-sessions', '--session-name', 'conflict'), 1)
        self.assertEqual(file.read_bytes(), previous)
        self.assertEqual(self.configure(source, '--project-sessions'), 0)
        self.assertIsNone(preferences.read_settings(source)['session_name'])
        self.assertFalse(preferences.read_settings(source)['attach_to_session'])

    def test_configure_checks_active_layout_dir_for_both_preview_and_save(self):
        source = self.source()
        layouts = self.base / 'shared layouts'
        layouts.mkdir()
        config = source / 'config.kdl'
        with config.open('a', encoding='utf-8') as stream:
            stream.write('\nlayout_dir ' + kdl.quote(layouts.as_posix()) + '\n')
        for extra in [['--dry-run'], []]:
            self.assertEqual(self.configure(source, '--layout', 'dev', *extra), 1)
            self.assertFalse((source / preferences.LOCAL_FILE).exists())
        (source / 'layouts/dev.kdl').rename(layouts / 'dev.kdl')
        for extra in [['--dry-run'], []]:
            self.assertEqual(self.configure(source, '--layout', 'dev', *extra), 0)
        args = runtime.prepare(config, [], self.base / 'state', offline=True)
        text = Path(args[1]).read_text(encoding='utf-8')
        snapshot = Path(next(n.arguments[0] for n in kdl.parse(text) if n.name == 'layout_dir'))
        self.assertEqual([p.name for p in snapshot.iterdir()], ['dev.kdl'])
        (snapshot / 'dev.swap.kdl').write_text('layout {}\n', encoding='utf-8')
        with self.assertRaisesRegex(common.ConfigError, 'snapshot changed'):
            runtime.prepare(config, [], self.base / 'state', offline=True)

    def test_runtime_profiles_keep_config_directory_and_immutable_layout_pairs(self):
        source = self.source()
        config = source / 'config.kdl'
        before = config.read_bytes()
        resources = self.base / 'separate resources'
        shutil.copytree(source / 'layouts', resources / 'layouts')
        (resources / 'layouts/custom.kdl').write_text('layout { pane; }\n', encoding='utf-8')
        arguments = ['--config-dir', str(resources), '--session', 'project', '--layout', 'zjstatus']
        self.assertEqual(self.configure(source, '--profile', 'classic', '--layout', 'zjstatus'), 0)
        with mock.patch.object(network, 'fetch_bytes') as fetch:
            prepared = runtime.prepare(config, arguments, self.base / 'state', offline=True)
        fetch.assert_not_called()
        self.assertIn(str(resources), prepared)
        first = Path(prepared[prepared.index('--config') + 1])
        text = first.read_text(encoding='utf-8')
        self.assertIn('session_name "main"', text)
        self.assertIn('RUST_BACKTRACE "1"', text)
        layouts = Path(next(n.arguments[0] for n in kdl.parse(text) if n.name == 'layout_dir'))
        old_layout = (layouts / 'zjstatus.kdl').read_bytes()
        self.assertIn(b'America/Denver', old_layout)
        self.assertIn(b'command_git_branch_command', old_layout)
        self.assertTrue((layouts / 'zjstatus.swap.kdl').is_file())
        self.assertTrue((layouts / 'custom.kdl').is_file())
        self.assertEqual(self.configure(source, '--timezone', 'UTC', '--git-status', 'off'), 0)
        updated = runtime.prepare(config, arguments, self.base / 'state', offline=True)
        second = Path(updated[updated.index('--config') + 1])
        self.assertNotEqual(first, second)
        newer = Path(next(n.arguments[0] for n in kdl.parse(second.read_text()) if n.name == 'layout_dir'))
        self.assertNotIn('command_git_branch_command', (newer / 'zjstatus.kdl').read_text())
        self.assertEqual((layouts / 'zjstatus.kdl').read_bytes(), old_layout)
        self.assertEqual(config.read_bytes(), before)

    def test_runtime_combines_alias_and_preference_edits_in_one_config_parse(self):
        source = self.source()
        self.assertEqual(self.configure(source, '--profile', 'classic', '--layout', 'zjstatus'), 0)
        config = source / 'config.kdl'
        marker = '// full config parse marker'
        with config.open('a', encoding='utf-8') as stream:
            stream.write('\n' + marker + '\n')
        with mock.patch.object(kdl, 'tokens', wraps=kdl.tokens) as tokenize:
            args = runtime.prepare(config, [], self.base / 'state', offline=True)
        self.assertEqual(sum(marker in call.args[0] for call in tokenize.call_args_list), 1)
        rendered = Path(args[1]).read_text(encoding='utf-8')
        self.assertIn('on_quit "ask_quit"', rendered)
        self.assertIn('session_name "main"', rendered)
        self.assertEqual(rendered.count('location="file:'), len(common.load_versions(source)['plugins']))

    def test_preferences_apply_without_managed_plugins(self):
        source = self.source()
        (source / 'versions.json').unlink()
        (source / 'config.kdl').write_text('plugins {}\n', encoding='utf-8')
        self.assertEqual(self.configure(source, '--profile', 'classic'), 0)
        with mock.patch.object(network, 'fetch_bytes') as fetch:
            prepared = runtime.prepare(source / 'config.kdl', [], self.base / 'state', offline=True)
        fetch.assert_not_called()
        self.assertIn('session_name "main"', Path(prepared[1]).read_text())

    def test_explicit_layout_files_keep_their_own_contents(self):
        source = self.source()
        self.configure(source, '--profile', 'classic', '--layout', 'zjstatus')
        selected = source / 'layouts/zjstatus.kdl'
        before = selected.read_bytes()
        arguments = ['--layout', str(selected)]
        prepared = runtime.prepare(source / 'config.kdl', arguments, self.base / 'state', offline=True)
        self.assertEqual(prepared[prepared.index('--layout') + 1], str(selected))
        self.assertEqual(selected.read_bytes(), before)
        self.assertNotIn('command_git_branch_command', selected.read_text())

    def test_missing_optional_git_disables_widget_with_a_diagnostic(self):
        source = self.source()
        self.configure(source, '--profile', 'classic', '--layout', 'zjstatus')
        output = io.StringIO()
        with mock.patch.object(runtime.shutil, 'which', return_value=None), redirect_stdout(output):
            prepared = runtime.prepare(source / 'config.kdl', [], self.base / 'state', offline=True)
        self.assertIn('Git status disabled', output.getvalue())
        text = Path(prepared[1]).read_text()
        directory = Path(next(n.arguments[0] for n in kdl.parse(text) if n.name == 'layout_dir'))
        self.assertNotIn('command_git_branch_command', (directory / 'zjstatus.kdl').read_text())
        self.assertTrue(preferences.read_settings(source)['git_status'])

    def test_malformed_preferences_fail_before_runtime_network_or_state(self):
        source = self.source()
        (source / preferences.LOCAL_FILE).write_text('{"schema": 1, "unknown": true}', encoding='utf-8')
        with mock.patch.object(network, 'fetch_bytes') as fetch, self.assertRaises(common.ConfigError):
            runtime.prepare(source / 'config.kdl', [], self.base / 'state')
        fetch.assert_not_called()
        self.assertFalse((self.base / 'state').exists())

    def test_preferences_edit_during_plugin_acquisition_requires_retry(self):
        source = self.source()
        self.configure(source, '--layout', 'zjstatus')
        original = plugin_files.acquire

        def changed(pin, bundled, **kwargs):
            (source / preferences.LOCAL_FILE).write_text('{"schema": 1, "profile": "portable"}', encoding='utf-8')
            return original(pin, bundled, **kwargs)

        with mock.patch.object(runtime, 'acquire', side_effect=changed), self.assertRaisesRegex(common.ConfigError, 'changed'):
            runtime.prepare(source / 'config.kdl', [], self.base / 'state', offline=True)

    def test_deployment_preserves_and_reapplies_target_preferences(self):
        self.setup_config()
        self.configure(self.target, '--profile', 'classic', '--layout', 'zjstatus')
        raw = (self.target / preferences.LOCAL_FILE).read_bytes()
        self.setup_config()
        self.assertEqual((self.target / preferences.LOCAL_FILE).read_bytes(), raw)
        prepared = runtime.prepare(self.target / 'config.kdl', [], self.base / 'state', offline=True)
        text = Path(prepared[1]).read_text()
        self.assertIn('session_name "main"', text)
        layout_directory = Path(next(n.arguments[0] for n in kdl.parse(text) if n.name == 'layout_dir'))
        layout = (layout_directory / 'zjstatus.kdl').read_text()
        self.assertIn('command_git_branch_command', layout)
        self.assertIn('America/Denver', layout)
        # Reset must work immediately after redeployment, without another setup.
        self.configure(self.target, '--reset')
        prepared = runtime.prepare(self.target / 'config.kdl', [], self.base / 'state', offline=True)
        active = kdl.parse(Path(prepared[1]).read_text())
        self.assertNotIn('session_name', [node.name for node in active])

    def test_invalid_target_preferences_prevent_download_and_publication(self):
        self.setup_config()
        before = (self.target / 'config.kdl').read_bytes()
        (self.target / preferences.LOCAL_FILE).write_text('{"schema": 99}', encoding='utf-8')
        with mock.patch.object(install.shutil, 'which', return_value=sys.executable), \
                mock.patch.object(install, 'acquire') as acquire, self.assertRaises(common.ConfigError):
            install.install(ROOT, target=self.target, no_launcher=True)
        acquire.assert_not_called()
        self.assertEqual((self.target / 'config.kdl').read_bytes(), before)

    def test_installed_helper_can_configure_the_selected_directory(self):
        source = self.source()
        install.install_launcher(ROOT, self.bin)
        result = subprocess.run([sys.executable, str(self.bin / '.zellij-config/manage.py'),
                                 'configure', '--config-dir', str(source), '--profile', 'classic'],
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(preferences.read_settings(source)['profile'], 'classic')

    def test_source_preferences_are_not_imported_into_a_deployment(self):
        source = self.source()
        # A minimal full source fixture needs notices for normal installation.
        shutil.copytree(ROOT / 'licenses', source / 'licenses')
        shutil.copytree(ROOT / 'themes', source / 'themes')
        self.configure(source, '--profile', 'classic')
        self.setup_config(source)
        self.assertFalse((self.target / preferences.LOCAL_FILE).exists())
        self.assertNotIn('session_name', [node.name for node in kdl.parse((self.target / 'config.kdl').read_text())])

    def test_real_zellij_accepts_each_profile_and_its_runtime_layouts(self):
        binary = shutil.which('zellij')
        if not binary:
            self.skipTest('Zellij required for real preference validation')
        source = self.source()
        for profile, lock_key in [('portable', 'F12'), ('classic', 'F12'), ('portable', 'Ctrl g')]:
            self.configure(source, '--profile', profile, '--lock-key', lock_key, '--layout', 'zjstatus')
            prepared = runtime.prepare(source / 'config.kdl', [], self.base / 'state', offline=True)
            for layout in ['default', 'dev', 'zjstatus', 'minimal']:
                result = subprocess.run([binary, *prepared, '--layout', layout, 'setup', '--check'],
                                        capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_native_normal_start_uses_selected_binary_and_rendered_resources(self):
        if os.name == 'nt':
            self.skipTest('POSIX executable fixture; Windows wrapper transport has separate tests')
        source = self.source()
        self.configure(source, '--profile', 'classic', '--layout', 'zjstatus')
        binary = self.base / 'zellij with spaces 雪'
        binary.write_text('#!' + sys.executable + '\nimport json, sys\nprint(json.dumps(sys.argv[1:]))\n', encoding='utf-8')
        binary.chmod(0o700)
        environment = dict(os.environ, ZJ_PYTHON=sys.executable, ZJ_ZELLIJ_BIN=str(binary),
                           ZJ_STATE_DIR=str(self.base / 'state'), ZJ_OFFLINE='1')
        result = subprocess.run(['sh', str(ROOT / 'launcher/zj'), '--config-dir', str(source),
                                 '--session', 'project 雪', '--layout', 'zjstatus'],
                                env=environment, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        arguments = json.loads(result.stdout.splitlines()[-1])
        text = Path(arguments[arguments.index('--config') + 1]).read_text()
        self.assertIn('session_name "main"', text)
        self.assertIn(str(source), arguments)
        self.assertIn('project 雪', arguments)
        self.assertIn('layout_dir', text)
