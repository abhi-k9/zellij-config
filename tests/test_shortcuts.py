"""Check the shipped shortcuts, generated references and offline launcher UX."""
from contextlib import redirect_stdout
import io
import os
import sys
from unittest import mock

from test_regressions import ROOT, Workspace
from zjconfig import common, kdl, launcher, plugin_files, preferences, shortcuts


class ReferenceTests(Workspace):
    def test_regeneration_is_scoped_and_repeatable(self):
        root = self.clone()
        for name in ('docs/QUICK_START.md', 'cheatsheets/zellij-cheatsheet.html'):
            file = root / name
            original = file.read_bytes()
            self.assertIn(b'Close tab and all its panes', original)
            file.write_bytes(original.replace(b'Close tab and all its panes', b'Wrong action'))
            with self.assertRaisesRegex(common.ConfigError, 'Stale shortcuts'):
                shortcuts.guides(root)
            shortcuts.guides(root, write=True)
            shortcuts.guides(root)
            self.assertEqual(file.read_bytes(), original)
            file.write_bytes(original + b'<!-- shortcuts:end -->')
            with self.assertRaisesRegex(common.ConfigError, 'markers'):
                shortcuts.guides(root, write=True)
            file.write_bytes(original)

    def test_missing_conflicting_and_undocumented_bindings_are_rejected(self):
        original = (ROOT / 'config.kdl').read_text(encoding='utf-8')
        for old, new, diagnostic in (
            ('bind "h"', 'bind "q"', 'Conflicting'),
            ('bind "h"', 'bind "y"', 'Undocumented'),
            ('bind "Alt /"', '/- bind "Alt /"', 'expected'),
            ('SwitchToMode "Normal"; Quit;', 'Detach;', 'expected Quit'),
            ('bind "F12"', '/- bind "F12"', 'Missing F12'),
        ):
            with self.subTest(new=new), self.assertRaisesRegex(common.ConfigError, diagnostic):
                shortcuts.check_bindings(kdl.parse(original.replace(old, new, 1)))

    def test_stale_status_preview_is_flagged(self):
        root = self.clone()
        sheet = root / 'cheatsheets/zellij-plugins-cheatsheet.html'
        sheet.write_bytes(sheet.read_bytes().replace(b'h:Keys', b'y:Keys'))
        with self.assertRaisesRegex(common.ConfigError, 'session'):
            shortcuts.check_hints(root)

    def test_offline_help_and_search_without_an_executable(self):
        settings = {'schema': 1, 'lock_key': 'Ctrl g'}
        (self.base / preferences.LOCAL_FILE).write_bytes(common.json_bytes(settings))
        with mock.patch.dict(os.environ, {'ZELLIJ_CONFIG_FILE': str(self.base / 'config.kdl')}), \
                mock.patch.object(launcher, 'zellij_executable', side_effect=AssertionError('Unexpected execution')):
            for args, expected, code in [
                (['--help'], 'zj keys', 0),
                (['keys'], 'Ctrl+g', 0),
                (['keys', 'CLOSE', 'tab'], 'Ctrl+t then x', 0),
                (['keys', 'CloseFocus'], 'Ctrl+p then x', 0),
                (['keys', 'maximize'], 'Ctrl+p then f', 0),
                (['keys', 'unrecognized'], 'No match', 1),
            ]:
                output = io.StringIO()
                with self.subTest(args=args), redirect_stdout(output):
                    self.assertEqual(launcher.launch(args), code)
                    self.assertIn(expected, output.getvalue())
                    self.assertNotIn('\x1b', output.getvalue())

    def test_doctor_verifies_requested_bar_without_writes_or_recovery(self):
        root = self.clone()
        state = self.base / 'state'
        env = {'ZJ_STATE_DIR': str(state), 'ZJ_ZELLIJ_BIN': sys.executable,
               'ZELLIJ_CONFIG_FILE': str(root / 'config.kdl'), 'ZJ_AUTO_UPDATE_CHECK': '1'}

        def diagnose(offline, expected_code, message):
            output = io.StringIO()
            with mock.patch.dict(os.environ, dict(env, ZJ_OFFLINE=offline)), redirect_stdout(output):
                self.assertEqual(launcher.launch(['doctor', '-n', 'zjstatus']), expected_code)
            self.assertIn(message, output.getvalue())
            self.assertFalse(state.exists())
            self.assertNotIn('\x1b', output.getvalue())

        with mock.patch.object(plugin_files, 'fetch_bytes') as fetch, \
                mock.patch('subprocess.run', return_value=mock.Mock(stdout='zellij 0.46.2', returncode=0)):
            diagnose('1', 0, '[OK] zjstatus: verified bundle')
            (root / 'plugins/zjstatus.wasm').write_bytes(b'damaged')
            diagnose('1', 1, '[FAIL] Configuration')
            diagnose('', 0, '[WARN] Restore zjstatus.wasm')
            fetch.assert_not_called()

    def test_exact_sequences_and_named_tab_numbers(self):
        for query, expected in [
            ('Ctrl+t x', 'Ctrl+t then x'), ('ctrl t x', 'Ctrl+t then x'),
            ('Ctrl+t, then Tab', 'Ctrl+t then Tab'), ('Ctrl+p a', 'Ctrl+p then a'),
            ('Ctrl+s s', 'Search scrollback'), ('Ctrl+n h', 'Expand left'),
            ('Ctrl+n H', 'Shrink'), ('Ctrl+n Shift+h', 'Shrink'),
            ('How do I close a tab?', 'Ctrl+t then x'), ('Ctrl+q', 'Unbound'),
            ('Ctrl+g', 'Passed to the application'),
            *((f'go to tab {i}', f'Ctrl+t then {i}') for i in range(1, 10)),
        ]:
            with self.subTest(query=query), redirect_stdout(io.StringIO()) as output:
                self.assertEqual(shortcuts.reference(query.split()), 0)
                header, match = output.getvalue().splitlines()
                self.assertIn(expected, match)

    def test_lock_preference_replaces_unbound_advice(self):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(shortcuts.reference(['ctrl+g'], 'Ctrl+g'), 0)
        self.assertIn('Lock or unlock', output.getvalue())
        self.assertNotIn('Passed to the application', output.getvalue())

    def test_no_such_tab_shortcut(self):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(shortcuts.reference(['tab', '10']), 1)
        self.assertIn('No match', output.getvalue())
