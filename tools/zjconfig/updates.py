"""Explicit release checks and opt-in, cached background notices."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import os
from pathlib import Path
import sys
import time
import urllib.parse

from .common import (
    ConfigError, FileLock, atomic_write, deployment_ledger, github_release, json_bytes,
    plugin_url, read_json, spawn_detached, valid_repository, validate_versions, state_directory,
)
from .kdl import plugin_locations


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
