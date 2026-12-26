#!/usr/bin/env python3
"""Exercise native controls and the optional status bar in isolated Linux PTYs."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import select
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time

from zjconfig.common import load_versions, zellij_executable
from zjconfig.plugin_files import verified


ROOT = Path(__file__).resolve().parents[1]
ANSI = re.compile(r'\x1b\][^\x07]*?(?:\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]')


class SmokeSession:
    """Drive a real Zellij client through a pseudoterminal with private config, sockets and state."""
    def __init__(self, directory: Path, executable: str, layout, profile=None, *, plain=False):
        self.executable = executable
        self.name = 'abi-' + directory.name
        self.directory = directory
        self.log = bytearray()
        self.fd = None
        self.pid = None
        self.deadline = time.monotonic() + 45
        self.environment = dict(os.environ)
        for name in ['ZELLIJ', 'ZELLIJ_SESSION_NAME', 'ZELLIJ_PANE_ID',
                     'ZELLIJ_CONFIG_FILE', 'ZELLIJ_CONFIG_DIR', 'ENV', 'BASH_ENV']:
            self.environment.pop(name, None)
        for name in ['XDG_CONFIG_HOME', 'XDG_CACHE_HOME', 'XDG_DATA_HOME',
                     'XDG_STATE_HOME', 'XDG_RUNTIME_DIR', 'ZJ_STATE_DIR', 'ZELLIJ_SOCKET_DIR']:
            path = directory / name.lower()
            path.mkdir(mode=0o700)
            self.environment[name] = str(path)
        self.environment.update(HOME=str(directory), TERM='xterm-256color', COLORTERM='truecolor',
                                SHELL='/bin/sh', ZJ_OFFLINE='1', ZJ_NO_UPDATE_CHECK='1',
                                ZJ_ZELLIJ_BIN=executable, ZJ_PYTHON=sys.executable)
        config = directory / 'configuration'
        config.mkdir()
        for name in ['layouts', 'themes', 'plugins']:
            shutil.copytree(ROOT / name, config / name)
        shutil.copy2(ROOT / 'versions.json', config / 'versions.json')
        shutil.copy2(ROOT / 'config.kdl', config / 'config.kdl')
        self.config = config
        self.layout = layout
        self.launcher = executable if plain else str(ROOT / 'launcher/zj')
        if profile:
            (config / '.zellij-config-local.json').write_text(
                json.dumps({'schema': 1, 'profile': profile, 'layout': layout}), encoding='utf-8')
        self.project = directory / 'project'
        self.project.mkdir()
        self.start(['-s', self.name] + ([] if layout == 'default' or profile else ['-n', layout]))

    def start(self, arguments):
        import fcntl
        import pty
        import termios

        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir(self.project)
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 150, 0, 0))
            os.execve(self.launcher, [self.launcher, '--config-dir', str(self.config),
                                      *arguments], self.environment)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 150, 0, 0))

    def drain(self, duration=0.05):
        end = time.monotonic() + duration
        while self.fd is not None and time.monotonic() < end:
            ready, _, _ = select.select([self.fd], [], [], max(0, end - time.monotonic()))
            if not ready:
                continue
            try:
                data = os.read(self.fd, 65536)
            except OSError:
                data = b''
            if not data:
                os.close(self.fd)
                self.fd = None
                break
            self.log.extend(data)
            # Zellij asks its terminal for the cursor position. The test is the
            # terminal here, so answer with row 1, column 1.
            if b'\x1b[6n' in data:
                os.write(self.fd, b'\x1b[1;1R')

    def text(self, start=0):
        return ANSI.sub('', bytes(self.log[start:]).decode(errors='replace'))

    def wait(self, condition, message):
        end = min(self.deadline, time.monotonic() + 12)
        while time.monotonic() < end:
            self.drain()
            if 'ERROR IN PLUGIN' in self.text():
                raise RuntimeError('A plugin crashed in the smoke-test session')
            if self.fd is None:
                raise RuntimeError('The smoke-test client exited unexpectedly')
            if condition():
                return
        raise RuntimeError(message)

    def key(self, value):
        os.write(self.fd, value)
        self.drain()

    def cli(self, *arguments, check=True):
        process = subprocess.Popen([self.executable, '--session', self.name, *arguments],
                                   env=self.environment, cwd=self.project,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        end = time.monotonic() + 5
        while True:
            try:
                output, error = process.communicate(timeout=0.05)
                break
            except subprocess.TimeoutExpired:
                self.drain()
                if time.monotonic() >= end:
                    process.kill()
                    process.communicate()
                    raise RuntimeError('Zellij CLI timed out: ' + ' '.join(arguments))
        if check and process.returncode:
            raise RuntimeError(error or output)
        return process.returncode, output

    def panes(self):
        code, output = self.cli('action', 'list-panes', '--all', '--json', check=False)
        return json.loads(output) if not code and output.strip() else []

    def expect(self, key, pattern):
        start = len(self.log)
        self.key(key)
        self.wait(lambda: re.search(pattern, self.text(start)), f'Expected terminal output: {pattern}')

    def client_exit(self):
        while self.fd is not None and time.monotonic() < self.deadline:
            self.drain()
        if self.fd is not None:
            raise RuntimeError('Client did not exit')
        _, status = os.waitpid(self.pid, 0)
        self.pid = None
        if status != 0 or 'ERROR IN PLUGIN' in self.text():
            raise RuntimeError(f'Client failed (status {status})')

    def reattach(self):
        self.client_exit()
        if not self.panes():
            raise RuntimeError('Session lost on detach')
        start = len(self.log)
        self.start(['attach', self.name])
        self.wait(lambda: 'NORMAL' in self.text(start), 'Reattach failed')
        # A new shell cannot know this unexported value.
        self.key(b'echo "$sentinel" > survived\r')
        output = self.project / 'survived'
        self.wait(lambda: output.is_file() and output.read_text().strip() == 'alive', 'Shell was replaced')
        output.unlink()

    def dialog(self):
        start = len(self.log)
        self.key(b'\x0f')
        self.expect(b'q', r'Close this window\?')
        self.wait(lambda: all(label in self.text(start) for label in
                              ('Detach', 'Quit', 'Cancel', 'Always do this')), 'Missing quit options')

    def run_controls(self):
        self.key(b'\x11')  # Ctrl+q must neither exit nor ask.
        self.expect(b'\x1b[24~', 'LOCKED')
        if 'Close this window?' in self.text():
            raise RuntimeError('Ctrl+q opened the quit dialog')
        self.expect(b'\x1b[24~', 'NORMAL')
        self.check_help(b'\x1b/')  # Alt+/
        self.check_help(b'\x0fh')  # Ctrl+o then h (terminals without Alt)
        self.key(b'\x14n')
        self.wait(lambda: len(json.loads(self.cli('action', 'list-tabs', '--json')[1])) == 3, 'New tab failed')
        self.key(b'\x10n')
        self.wait(lambda: sum(not p['is_plugin'] for p in self.panes()) == 4, 'New pane failed')
        self.key(b'\x10x')
        self.wait(lambda: sum(not p['is_plugin'] for p in self.panes()) == 3, 'Close pane failed')
        self.key(b'\x14x')
        self.wait(lambda: len(json.loads(self.cli('action', 'list-tabs', '--json')[1])) == 2, 'Close tab failed')
        self.expect(b'sentinel=alive\r', 'sentinel=alive')
        self.key(b'\x0fd')
        self.reattach()
        self.dialog()
        self.key(b'\x1b[A')  # Up from Quit selects Detach.
        self.key(b'\r')
        self.reattach()

    def check_help(self, shortcut):
        self.expect(shortcut, 'search keys and actions')
        self.expect(b'/', 'search keys and actions')
        self.expect(b'CloseTab', r'Tab\s+x\s+CloseTab')
        # Leave search, back out of the bindings page, then dismiss settings.
        # Standalone Escape can take a moment to disambiguate from Alt.
        for _ in range(4):
            self.key(b'\x1b')
            self.drain(1.2)
            if not any(p['is_floating'] and not p['is_suppressed'] for p in self.panes()):
                break
        else:
            raise RuntimeError('Settings stayed open')

    def check_status(self):
        """Require fresh output from the WASM bar after each transition."""
        import fcntl
        import termios

        for key, hint in [(b'\x10', 'd:Down x:Close'), (b'\x14', 'x:Close r:Rename'),
                          (b'\x0f', 'h:Keys d:Detach q:Quit'), (b'\x1b[24~', 'F12 unlock'),
                          (b'\x1b[24~', 'NORMAL')]:
            self.expect(key, hint)

        def observe(action, *labels):
            start = len(self.log)
            action()
            self.wait(lambda: all(label in self.text(start) for label in labels),
                      f'Missing status labels: {labels}')

        def resize(cols, rows=40):
            fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack('HHHH', rows, cols, 0, 0))

        observe(lambda: resize(40), 'NORMAL', '[1:main]', '2:shell')
        observe(lambda: resize(80, 24), 'NORMAL', '[1:main]')
        for key, hint in [(b'\x10', 'r:Right'), (b'\x14', 'x:Close'), (b'\x0f', 'h:Keys')]:
            observe(lambda: self.key(key), hint, '[1:main]', '2:shell')
        self.expect(b'\x1b', 'NORMAL')
        observe(lambda: resize(120, 30), '[1:main]', self.name)
        observe(lambda: resize(200, 50), '[1:main]', self.name)
        observe(lambda: resize(150), '[1:main]', self.name)
        observe(lambda: self.cli('action', 'rename-tab', 'shell'), '[1:shell]', '2:shell')
        observe(lambda: self.cli('action', 'rename-tab', '雪'), '[1:雪]')
        self.key(b'\x10r')
        self.wait(lambda: sum(not p['is_plugin'] for p in self.panes()) == 3, 'Split failed')
        observe(lambda: self.cli('action', 'next-swap-layout'), 'vertical', '[1:雪]')
        self.expect(b'\x14s', 'SYNC')
        observe(lambda: self.key(b'\x10f'), 'SYNC', '[1:雪] F')
        self.key(b'\x10f')
        self.key(b'\x14s')
        observe(lambda: self.cli('action', 'toggle-floating-panes'), '[1:雪] +')
        self.cli('action', 'toggle-floating-panes')
        self.cli('action', 'hide-bars')
        observe(lambda: self.cli('action', 'show-bars'), '[1:雪]')
        self.key(b'\x10Z')
        self.expect(b'\x10Z', r'\[1:雪\]')

    def exercise(self):
        self.wait(lambda: any(not p['is_plugin'] for p in self.panes()), 'No terminal pane')
        if self.layout == 'zjstatus':
            self.wait(lambda: 'Allow?' in self.text(), 'No first-use prompt')
            self.key(b'\x1b[<0;50;40M')
            self.key(b'\x1b[<0;50;40m')
            start = len(self.log)
            self.key(b'y')
            self.wait(lambda: 'NORMAL' in self.text(start) and self.name in self.text(start),
                      'Missing mode or session name in zjstatus')
            self.check_status()
        else:
            self.wait(lambda: 'NORMAL' in self.text(), 'Missing compact bar')
            if 'Allow?' in self.text() or any(p['plugin_url'] == 'zjstatus' for p in self.panes()):
                raise RuntimeError('Unexpected optional plugin in a compact layout')
        if self.layout == 'default':
            self.run_controls()
        self.dialog()
        self.expect(b'\x1b', 'NORMAL')
        self.dialog()  # Reopening proves that Escape actually dismissed it.
        self.key(b'\r')  # Quit is preselected. Never toggle "Always do this".
        self.client_exit()
        if self.panes():
            raise RuntimeError('Confirmed Quit left a running session')

    def close(self):
        # Name and socket directory belong only to this helper's private session.
        try:
            self.cli('kill-session', self.name, check=False)
        finally:
            if self.pid is not None:
                pid, _ = os.waitpid(self.pid, os.WNOHANG)
                if not pid:
                    try:
                        os.kill(self.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    os.waitpid(self.pid, 0)
            if self.fd is not None:
                os.close(self.fd)
                self.fd = None


def main():
    if not sys.platform.startswith('linux'):
        raise SystemExit('This real PTY smoke helper requires Linux; use native terminal checks elsewhere.')
    executable = str(Path(zellij_executable()).resolve())
    for pin in load_versions(ROOT)['plugins']:
        verified((ROOT / 'plugins' / pin['asset']).read_bytes(), pin)
    # Keep Unix socket paths comfortably below sockaddr_un's pathname limit.
    for layout, profile in [('default', None), ('minimal', None), ('dev', 'portable'), ('zjstatus', 'classic')]:
        with tempfile.TemporaryDirectory(prefix='zj-pty-', dir='/tmp') as directory:
            session = SmokeSession(Path(directory), executable, layout, profile, plain=layout == 'minimal')
            try:
                session.exercise()
                print(f'{layout} passed', flush=True)
            except Exception:
                print(session.text()[-6000:], file=sys.stderr)
                raise
            finally:
                session.close()


if __name__ == '__main__':
    main()
