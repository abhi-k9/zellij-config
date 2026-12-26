"""Dispatch launcher commands before forwarding native arguments unchanged."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess

from .common import ConfigError, automatic_updates, state_directory, zellij_executable


def launch(arguments: list[str]) -> int:
    """Handle zj commands, prepare new sessions, then hand the terminal to Zellij."""
    if arguments in (['--help'], ['-h']):
        print("""zj - start a Zellij workspace

Getting started
  zj                       Start with your default layout
  zj -s project -n dev     Create a named development workspace
  zj sessions              List active and saved sessions (EXITED)
  zj attach project        Rejoin a session after Ctrl+o then d
  zj keys [words]          List common keys or search, e.g. zj keys close tab

Layout and help
  zj layouts               List local layouts and the selected default
  zj config                Show a summary of effective startup settings
  zj -s demo -n zjstatus   Try numbered tabs for one new session
  Alt+/ or Ctrl+o then h   Search live keys inside Zellij
  zellij --help            All native options and commands

Diagnostics and updates
  zj doctor                Inspect paths, local resources and network settings
  zj doctor --verbose      Include helper paths and cache inventory
  zj doctor --json         Machine-readable checks and overall result
  zj doctor -n zjstatus    Verify the optional bar locally, without installing
  zj --check-updates       Compare plugin pins with live releases

These commands do not save layout preferences. Other arguments go to Zellij.""")
        return 0
    from .arguments import config_file, starts_session
    if arguments[:1] == ['keys']:
        from .preferences import read_settings
        from .shortcuts import reference
        settings = read_settings(config_file([]).parent)
        return reference(arguments[1:], settings['lock_key'].replace(' ', '+') if settings else 'F12')
    if arguments and arguments[0] in ('doctor', 'config', 'layouts'):
        from .diagnostics import inspect
        return inspect(arguments[0], arguments[1:])
    if arguments[:1] == ['sessions']:
        # Keep Zellij's native running/EXITED markers, options and exit status.
        arguments = ['list-sessions', *arguments[1:]]
    if arguments and arguments[0] == '--check-updates':
        if os.environ.get('ZJ_OFFLINE'):
            print('Plugin update checks are disabled by ZJ_OFFLINE.')
            return 2
        if len(arguments) > 2:
            raise ConfigError('Usage: zj --check-updates [FILE]')
        file = Path(arguments[1]).expanduser().resolve() if len(arguments) == 2 else config_file([])
        try:
            from .updates import scan
            result = scan(file)
        except (OSError, ConfigError, ValueError) as error:
            print(f'Could not check plugin pins: {error}')
            return 2
        print('\n'.join(result.lines))
        return result.code
    executable = zellij_executable(shutil.which)
    if starts_session(arguments):
        file = config_file(arguments)
        if file.is_file():
            from .runtime import prepare
            urls = [] if automatic_updates() else None
            offline = bool(os.environ.get('ZJ_OFFLINE'))
            arguments = prepare(file, arguments, state_directory(), offline=offline, update_urls=urls)
            if urls:
                try:
                    from .updates import background_updates
                    result = background_updates(file, urls)
                    if result and (result.different or result.incomplete):
                        print('\n'.join(result.lines), flush=True)
                        print('Pins are unchanged. Use the repository version command to review an upgrade.', flush=True)
                except (ConfigError, OSError, ValueError) as error:
                    # Update-notification trouble must not prevent opening the terminal.
                    print(f'zj: update check skipped: {error}', flush=True)
    if os.name == 'nt':
        return subprocess.call([executable, *arguments])
    os.execv(executable, [executable, *arguments])
    return 127
