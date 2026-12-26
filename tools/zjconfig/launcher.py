"""Select launch resources, prepare private snapshots and show release notices.

    Pin/source files stay unchanged. Runtime plugin acquisition and notice scans
    have separate caches and separate offline/disable controls.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.parse

from .arguments import global_options
from .common import (
    ConfigError, FileLock, atomic_write, default_directory, deployment_ledger, github_release, json_bytes,
    plugin_url, read_json, spawn_detached, valid_repository, validate_versions, zellij_executable,
)
from .kdl import ConfigDocument, plugin_locations


def config_file(arguments: list[str]) -> Path:
    """Select config text independently from the layouts/themes resource directory."""
    selected, directory = None, None
    for option in global_options(arguments):
        if option.name == '--config-dir':
            directory = option.value
        elif option.name in ['--config', '-c']:
            selected = option.value
    # --config is a file selector; config-dir supplies layouts/themes, rather
    # than overriding an explicit file supplied through the environment.
    selected = selected or os.environ.get('ZELLIJ_CONFIG_FILE')
    return (Path(selected).expanduser() if selected else
            Path(directory).expanduser() / 'config.kdl' if directory else
            default_directory() / 'config.kdl').resolve()


def locations(file: Path) -> list[str]:
    file = file.resolve()
    found = plugin_locations(file.read_text(encoding='utf-8'))
    # Verified local installs retain their exact upstream pins for update checks.
    ledger = deployment_ledger(file.parent)
    if ledger is not None:
        pins = validate_versions(read_json(ledger), deployment=True)
        mapping = {'file:' + (file.parent / 'plugins' / pin['asset']).as_posix(): plugin_url(pin)
                   for pin in pins['plugins'] if 'source' not in pin}
        found = [mapping.get(location, location) for location in found]
    return sorted(set(found))  # Python strings preserve case-sensitive tag identity.


@dataclass
class Scan:
    lines: list[str] = field(default_factory=list)
    different: bool = False
    incomplete: bool = False
    checked: int = 0

    @property
    def code(self):
        """Exit 0 for current pins, 1 for differences, or 2 for an inconclusive scan."""
        return 2 if self.incomplete or not self.checked else 1 if self.different else 0


def scan(file: Path, urls: list[str] | None = None) -> Scan:
    result = Scan(lines=[f'Plugin pins in {file}:'])
    latest_tags = {}
    for location in locations(file) if urls is None else urls:
        # Custom URLs may contain credentials, local paths or terminal control
        # characters. Never echo them or store them in the notification cache.
        try:
            parsed = urllib.parse.urlsplit(location)
        except ValueError:
            result.incomplete = True
            result.lines.append('  Invalid plugin URL')
            continue
        parts = parsed.path.strip('/').split('/')
        repository = '/'.join(parts[:2])
        if (parsed.scheme != 'https' or parsed.netloc.lower() != 'github.com' or len(parts) != 6
                or parts[2:4] != ['releases', 'download']
                or not valid_repository(repository)):
            result.lines.append('  Skipped a plugin without a GitHub release pin')
            continue
        pin = urllib.parse.unquote(parts[4])
        if not pin or not pin.isprintable():
            result.incomplete = True
            result.lines.append(f'  {repository}: invalid release tag')
            continue
        try:
            if repository not in latest_tags:
                latest_tags[repository] = github_release(repository)['tag_name']
            latest = latest_tags[repository]
            result.checked += 1
            if latest == pin:
                result.lines.append(f'  {parts[1]:16} {pin:10} current')
            else:
                result.different = True
                result.lines.append(f'  {parts[1]:16} {pin:10} -> {latest} (different latest release)')
        except (ConfigError, KeyError, ValueError) as error:
            result.incomplete = True
            result.lines.append(f'  {repository}: could not check ({error})')
            # End this foreground/worker scan after its first failed lookup;
            # normal launch schedules the network work in a detached process.
            break
    return result


def state_directory() -> Path:
    if os.environ.get('ZJ_STATE_DIR'):
        return Path(os.environ['ZJ_STATE_DIR']).expanduser()
    if os.name == 'nt':
        return Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData/Local') / 'zellij-config'
    return Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local/state') / 'zellij-config'


def scan_cache(file: Path, urls: list[str]) -> tuple[Path, Path]:
    # Include the active URLs so changing a pin makes a new scan due immediately.
    key = hashlib.sha256(json_bytes(['v2', str(file.resolve()), urls])).hexdigest()
    directory = state_directory()
    if directory.is_symlink():
        raise ConfigError('Refusing a symlink for the update state directory')
    directory.mkdir(parents=True, mode=0o700, exist_ok=True)
    return directory / (key + '.json'), directory / (key + '.lock')


def cache_data(stamp: Path) -> dict:
    try:
        data = read_json(stamp)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def scan_due(data: dict, now: int) -> bool:
    """Expired, corrupt and implausibly distant timestamps must allow a refresh."""
    deadline = data.get('next')
    interval = 86400 if data.get('complete') is False else 2592000
    return type(deadline) is not int or not now < deadline <= now + interval


def cached_scan(file: Path, urls: list[str], now: int | None = None) -> Scan | None:
    """Cache this scan's result; incomplete scans retry sooner than complete ones.

    A new result replaces the previous notice, including partial failure results.
    """
    now = int(time.time()) if now is None else now
    stamp, lock = scan_cache(file, urls)
    with FileLock(lock):
        data = cache_data(stamp)
        if not scan_due(data, now):
            return None
        result = scan(file, urls)
        wait = 86400 if result.code == 2 else 2592000
        atomic_write(stamp, json_bytes({'next': now + wait, 'complete': result.code != 2,
                                      'notice': asdict(result), 'shown': False}))
        return result


def automatic_updates() -> bool:
    # Explicit opt-in. Keep the original veto for users with shared shell profiles.
    return (os.environ.get('ZJ_AUTO_UPDATE_CHECK') == '1'
            and not os.environ.get('ZJ_OFFLINE') and not os.environ.get('ZJ_NO_UPDATE_CHECK'))


def background_updates(file: Path, urls: list[str], now=None) -> Scan | None:
    """Only local cache I/O at startup; the detached worker owns network I/O."""
    now = int(time.time()) if now is None else now
    stamp, lock = scan_cache(file, urls)
    result, command = None, None
    try:
        with FileLock(lock):
            data = cache_data(stamp)
            notice = data.get('notice')
            if isinstance(notice, dict) and not data.get('shown'):
                lines = notice.get('lines')
                if (isinstance(lines, list) and all(isinstance(line, str) and line.isprintable() for line in lines)
                        and isinstance(notice.get('checked'), int)
                        and isinstance(notice.get('different'), bool)
                        and isinstance(notice.get('incomplete'), bool)):
                    result = Scan(**{key: notice[key] for key in ['lines', 'checked', 'different', 'incomplete']})
                data['shown'] = True
                atomic_write(stamp, json_bytes(data))
            due = scan_due(data, now)
            pending = isinstance(data.get('worker_until'), int) and now < data['worker_until'] <= now + 600
            if due and not pending:
                # Reserve before spawning; rapid launches don't create a worker
                # per terminal. A crashed worker can be retried after 10 minutes.
                data['worker_until'] = now + 600
                atomic_write(stamp, json_bytes(data))
                command = [sys.executable, str(Path(__file__).resolve().parents[1] / 'manage.py'),
                           'launch', '--update-worker', str(file.resolve())]
        # Release the reservation lock before the worker starts: a very fast
        # child must be able to acquire the same lock to refresh the cache.
        if command:
            try:
                spawn_detached(command)
            except OSError:
                with FileLock(lock):
                    current = cache_data(stamp)
                    if current.get('worker_until') == now + 600:
                        current.pop('worker_until')
                        atomic_write(stamp, json_bytes(current))
    except OSError:
        # Includes a worker holding the nonblocking cache lock: skip immediately.
        pass
    return result


def doctor(arguments: list[str]) -> int:
    """Report launcher path selection without preparing or downloading plugins."""
    import argparse
    from .preferences import read_settings
    from .plugin_files import verified_file
    from .runtime import (
        compact_layout, layout_generation, layout_source, managed_plugins,
        plugin_manifest, runtime_directory, selected_layout, verified_cache,
    )
    parser = argparse.ArgumentParser(prog='zj doctor', allow_abbrev=False, description=doctor.__doc__)
    parser.add_argument('-c', '--config')
    parser.add_argument('--config-dir')
    parser.add_argument('-n', '--new-session-with-layout', metavar='LAYOUT',
                        help='Inspect a one-off layout instead of the configured default')
    parser.parse_args(arguments)
    file = config_file(arguments)
    ok = True
    cache = runtime_directory(file, state_directory())
    offline = bool(os.environ.get('ZJ_OFFLINE'))
    print(f'[OK] Python: {sys.version.split()[0]}')
    try:
        executable = str(Path(zellij_executable()).absolute())
        result = subprocess.run([executable, '--version'], capture_output=True,
                                encoding='utf-8', errors='replace', timeout=5, check=True)
        print(f'[OK] Zellij executable: {executable}')
        print(f'[INFO] Version: {result.stdout.strip()}')
    except (ConfigError, OSError, subprocess.SubprocessError) as error:
        print(f'[FAIL] Zellij executable: {error}')
        locate = 'where.exe zellij' if os.name == 'nt' else 'command -v zellij'
        print(f'       Check PATH with {locate} and review ZJ_ZELLIJ_BIN.')
        ok = False
    print(f'[INFO] Offline: {"on" if offline else "off"}')
    print(f'[INFO] Automatic plugin checks: {"enabled when applicable" if automatic_updates() else "off"}')
    print(f'[INFO] Source config: {file}')
    try:
        document = ConfigDocument(file.read_text(encoding='utf-8'))
        settings = read_settings(file.parent)
        resource_file = file
        name = selected_layout(document.roots, arguments, settings)
        native = compact_layout(document, arguments, file, settings)
        selected = []
        if not native:
            _, selected = managed_plugins(file, document, plugin_manifest(file))
            if not selected and not settings:
                # Unmanaged passthrough leaves resource discovery to Zellij.
                resource_file = default_directory().resolve() / 'config.kdl'
        source = layout_source(document.roots, arguments, resource_file)
        print(f'[INFO] Layout source directory: {source}')
        print(f'[INFO] Selected layout: {name}')
        if native:
            print('[OK] Built-in compact bar. No external plugin needed.')
        elif name == 'zjstatus' and not (source / 'zjstatus.kdl').is_file():
            raise ConfigError(f'Restore the missing layout {source / "zjstatus.kdl"}')
        elif name in ('default', 'minimal', 'dev') and selected:
            print('[WARN] Expected compact layout or swap changed or missing. Check the layout pair.')
        for pin, _ in selected:
            try:
                if verified_cache(cache, pin):
                    origin = 'cache'
                else:
                    verified_file(file.parent / 'plugins' / pin['asset'], pin)
                    origin = 'bundle'
                print(f'[OK] {pin["name"]}: verified {origin}')
            except (OSError, ConfigError) as error:
                if offline or 'source' in pin:
                    raise ConfigError(f'Restore {pin["asset"]} for offline use: {error}') from error
                print(f'[WARN] Restore {pin["asset"]} or allow online recovery on launch.')

        layouts = source
        if settings:
            if settings['git_status'] and not shutil.which('git'):
                print('[WARN] Git missing from PATH. The optional branch display will be disabled.')
                settings = {**settings, 'git_status': False}
            layouts, _ = layout_generation(source, cache, settings)
        print(f'[INFO] Effective layout directory: {layouts}')
    except (ConfigError, OSError, ValueError) as error:
        print(f'[FAIL] Configuration: {error}')
        print('       Check the source path and preferences. Use zj doctor --config-dir DIR to select a checkout.')
        ok = False
    print(f'[INFO] Launcher plugin cache: {cache}')
    return int(not ok)


def launch(arguments: list[str]) -> int:
    """Handle zj commands, prepare new sessions, then hand the terminal to Zellij."""
    if arguments in (['--help'], ['-h']):
        print("""zj - start a Zellij workspace

Getting started
  zj                       Start with your default layout
  zj -s project -n dev     Create a named development workspace
  zj attach project        Rejoin a session after Ctrl+o then d
  zj keys [words]          List common keys or search, e.g. zj keys close tab

Layout and help
  zj -s demo -n zjstatus   Try numbered tabs for one new session
  Alt+/ or Ctrl+o then h   Search live keys inside Zellij
  zellij --help            All native options and commands

Diagnostics and updates
  zj doctor                Inspect paths, local resources and network settings
  zj doctor -n zjstatus    Verify the optional bar locally, without installing
  zj --check-updates       Compare plugin pins with live releases

These commands do not save layout preferences. Other arguments go to Zellij.""")
        return 0
    if arguments[:1] == ['keys']:
        from .preferences import read_settings
        from .shortcuts import reference
        settings = read_settings(config_file([]).parent)
        return reference(arguments[1:], settings['lock_key'].replace(' ', '+') if settings else 'F12')
    if arguments[:1] == ['doctor']:
        return doctor(arguments[1:])
    if arguments and arguments[0] == '--check-updates':
        if os.environ.get('ZJ_OFFLINE'):
            print('Plugin update checks are disabled by ZJ_OFFLINE.')
            return 2
        if len(arguments) > 2:
            raise ConfigError('Usage: zj --check-updates [FILE]')
        file = Path(arguments[1]).expanduser().resolve() if len(arguments) == 2 else config_file([])
        try:
            result = scan(file)
        except (OSError, ConfigError, ValueError) as error:
            print(f'Could not check plugin pins: {error}')
            return 2
        print('\n'.join(result.lines))
        return result.code
    executable = zellij_executable(shutil.which)
    from .runtime import starts_session, prepare
    if starts_session(arguments):
        file = config_file(arguments)
        if file.is_file():
            urls = [] if automatic_updates() else None
            offline = bool(os.environ.get('ZJ_OFFLINE'))
            arguments = prepare(file, arguments, state_directory(), offline=offline, update_urls=urls)
            if urls:
                try:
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
