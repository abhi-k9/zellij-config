"""Read-only commands must not prepare a session or start update checks."""
from contextlib import redirect_stdout
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from unittest import mock

from test_regressions import Workspace
from zjconfig import diagnostics, launcher, preferences, runtime, updates


class InspectionTests(Workspace):
    def setUp(self):
        super().setUp()
        self.root = self.clone()
        self.config = self.root / 'config.kdl'
        self.state = self.base / 'state'

    def report(self, *arguments, expected=0, executable=None):
        env = {'ZELLIJ_CONFIG_FILE': str(self.config), 'ZELLIJ_CONFIG_DIR': str(self.root),
               'ZJ_ZELLIJ_BIN': executable or sys.executable, 'ZJ_STATE_DIR': str(self.state)}
        output = io.StringIO()
        with mock.patch.dict(os.environ, env), redirect_stdout(output), \
                mock.patch.object(runtime, 'prepare', side_effect=AssertionError('Unexpected launch')), \
                mock.patch.object(updates, 'background_updates', side_effect=AssertionError('Unexpected update')):
            code = launcher.launch([*arguments, '--json'])
        self.assertEqual(code, expected, output.getvalue())
        data = json.loads(output.getvalue())
        self.assertEqual(data['ok'], expected == 0)
        return data['checks']

    def test_python_version_is_not_zellij(self):
        checks = self.report('doctor', expected=1)
        self.assertTrue(any(c['level'] == 'fail' and c['name'] == 'Zellij executable' for c in checks))
        self.assertFalse(self.state.exists())

    def test_timeout_is_reported_as_json(self):
        with mock.patch('subprocess.run', side_effect=subprocess.TimeoutExpired('zellij', 5)):
            self.report('doctor', expected=1)

    @unittest.skipUnless(shutil.which('zellij'), 'Real Zellij required')
    def test_native_layout_resolution_and_typo(self):
        binary = shutil.which('zellij')
        shutil.copy2(self.root / 'layouts/minimal.kdl', self.root / 'layouts/extra.kdl')
        for name in ['minimal', 'compact', 'extra', str(self.root / 'layouts/extra.kdl')]:
            with self.subTest(name=name):
                self.report('doctor', '-n', name, executable=binary)
        checks = self.report('doctor', '-n', 'zjstats', executable=binary, expected=1)
        self.assertIn('Did you mean zjstatus?', str(checks))
        self.assertFalse(self.state.exists())

    @unittest.skipUnless(shutil.which('zellij'), 'Real Zellij required')
    def test_bad_swap_is_reported_without_echoing_private_kdl(self):
        swap = self.root / 'layouts/dev.swap.kdl'
        swap.write_text('layout { invalid_node "private-value"; }', encoding='utf-8')
        checks = self.report('doctor', '-n', 'dev', executable=shutil.which('zellij'), expected=1)
        self.assertIn('Zellij rejected', str(checks))
        self.assertNotIn('private-value', str(checks))

    def test_no_remote_layout_probe(self):
        with mock.patch('subprocess.run', return_value=mock.Mock(stdout='zellij 0.46.2')) as run:
            self.report('doctor', '-n', 'https://example.invalid/layout.kdl', expected=1)
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0][-1], '--version')

    def test_version_warning_and_duplicate_paths(self):
        directory = self.base / 'other'
        directory.mkdir()
        alternate = directory / ('zellij.exe' if os.name == 'nt' else 'zellij')
        alternate.touch(mode=0o755)
        with mock.patch('os.get_exec_path', return_value=[str(directory), str(directory)]), \
                mock.patch('subprocess.run', return_value=mock.Mock(stdout='zellij 0.45.1', returncode=0)):
            checks = self.report('doctor', '--verbose')
        warnings = [c['name'] for c in checks if c['level'] == 'warn']
        self.assertIn('Compatibility', warnings)
        self.assertEqual(warnings.count('Other Zellij on PATH'), 1)

    def test_config_and_layouts_use_preferences_but_never_print_env(self):
        (self.root / preferences.LOCAL_FILE).write_text(
            json.dumps({'schema': 1, 'theme': 'nord', 'layout': 'minimal', 'lock_key': 'Ctrl g'}))
        with self.config.open('a', encoding='utf-8') as file:
            file.write('env { EXAMPLE "private-value"; }\n')
        (self.root / 'layouts/extra.kdl').write_text('layout { pane; }\n')
        with mock.patch('subprocess.run', side_effect=AssertionError('Unexpected process')):
            settings = self.report('config')
            layouts = self.report('layouts')
        values = {c['name']: c['value'] for c in settings}
        self.assertEqual(values['theme'], 'nord')
        self.assertEqual(values['Selected layout'], 'minimal')
        self.assertEqual(values['Unlock key'], 'Ctrl+g')
        self.assertNotIn('private-value', str(settings))
        self.assertIn('extra', [c['name'] for c in layouts])
        self.assertNotIn('.swap', str(layouts))
        self.assertFalse(self.state.exists())

    def test_cache_counts_leave_recovery_files_intact(self):
        cache = runtime.runtime_directory(self.config, self.state)
        cache.mkdir(parents=True)
        for name in ('old.kdl', 'old.wasm', 'old.bundled.wasm'):
            (cache / name).write_bytes(b'preserve')
        (cache / 'layouts-old').mkdir()
        with mock.patch('subprocess.run', return_value=mock.Mock(stdout='zellij 0.46.2', returncode=0)):
            checks = self.report('doctor', '--verbose')
        counts = {c['name']: c['value'] for c in checks}
        self.assertEqual(counts['Config snapshots'], '1')
        self.assertEqual(counts['Layout sets'], '1')
        self.assertEqual(counts['Plugin files'], '2')
        self.assertEqual(len(list(cache.iterdir())), 4)
        self.assertEqual((cache / 'old.kdl').read_bytes(), b'preserve')

    def test_changed_snapshot_is_reported_and_preserved(self):
        (self.root / preferences.LOCAL_FILE).write_text('{"schema": 1, "layout": "dev"}')
        cache = runtime.runtime_directory(self.config, self.state)
        cache.mkdir(parents=True)
        settings = preferences.read_settings(self.root)
        directory = runtime.snapshot_layouts(self.root / 'layouts', cache, settings)
        with mock.patch('subprocess.run', return_value=mock.Mock(stdout='zellij 0.46.2', returncode=0)):
            self.assertIn('Layout snapshot', str(self.report('doctor')))
            changed = directory / 'dev.kdl'
            changed.write_bytes(b'changed')
            checks = self.report('doctor', expected=1)
        self.assertIn('Runtime layout snapshot changed', str(checks))
        self.assertEqual(changed.read_bytes(), b'changed')

    def test_copied_helper_drift_warning(self):
        helper = self.base / '.zellij-config'
        helper.mkdir()
        (helper / 'manage.py').write_bytes(b'old version')
        with mock.patch.object(diagnostics, '__file__', str(helper / 'zjconfig/diagnostics.py')), \
                mock.patch('subprocess.run', return_value=mock.Mock(stdout='zellij 0.46.2', returncode=0)):
            checks = self.report('doctor')
        self.assertTrue(any(c['level'] == 'warn' and c['name'] == 'Launcher' for c in checks))

    def test_sessions_keeps_native_options(self):
        with mock.patch.object(launcher, 'zellij_executable', return_value=sys.executable), \
                mock.patch.object(launcher.os, 'execv') as execute, \
                mock.patch.object(launcher.subprocess, 'call', return_value=0) as call:
            launcher.launch(['sessions', '--reverse', '--no-formatting'])
        argv = (call if os.name == 'nt' else execute).call_args.args[-1]
        self.assertEqual(argv, [sys.executable, 'list-sessions', '--reverse', '--no-formatting'])
