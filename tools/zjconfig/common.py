"""Filesystem and network primitives shared by setup, validation and upgrades."""
from __future__ import annotations

import contextlib
import errno
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import threading
import urllib.error
import urllib.parse
import urllib.request


class ConfigError(Exception):
    """An actionable error suitable for the command line."""


def default_directory() -> Path:
    """Choose the config-directory default, preserving existing Unix legacy roots.

    Explicit installer --config-dir is handled by install(); ZELLIJ_CONFIG_FILE
    selects a launcher config file and does not change this deployment target.
    """
    if os.environ.get('ZELLIJ_CONFIG_DIR'):
        return Path(os.environ['ZELLIJ_CONFIG_DIR']).expanduser()
    home = Path.home()
    if os.name == 'nt':
        return Path(os.environ.get('APPDATA') or home / 'AppData/Roaming') / 'Zellij/config'
    legacy = home / '.config/zellij'
    if legacy.is_dir():
        return legacy
    if sys.platform == 'darwin':
        platform = home / 'Library/Application Support/org.Zellij-Contributors.Zellij'
        return platform if platform.is_dir() else legacy
    return Path(os.environ.get('XDG_CONFIG_HOME') or home / '.config') / 'zellij'


def zellij_executable(which=None) -> str:
    """Resolve one literal executable, without shell parsing or override fallback."""
    requested = os.environ.get('ZJ_ZELLIJ_BIN')
    # Keep explicit relative selectors such as ./chosen: pathlib normalization
    # could remove their separator and turn them into unrelated PATH searches.
    candidate = os.path.expanduser(requested) if requested else 'zellij'
    executable = (which or shutil.which)(candidate)
    if not executable:
        if requested:
            raise ConfigError(f'ZJ_ZELLIJ_BIN is not an executable: {requested}')
        raise ConfigError('zellij is not on PATH; install it or set ZJ_ZELLIJ_BIN to its executable path')
    return executable


def spawn_detached(command: list[str]) -> None:
    """Start a worker without terminal handles or an unreaped Unix child."""
    if os.name == 'nt':
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   close_fds=True, creationflags=subprocess.DETACHED_PROCESS |
                                   subprocess.CREATE_NEW_PROCESS_GROUP)
        threading.Thread(target=process.wait, daemon=True).start()
        return
    child = os.fork()
    if child:
        while True:
            try:
                _, status = os.waitpid(child, 0)
                break
            except InterruptedError:
                continue
        if status:
            raise OSError('Could not detach the update-check worker')
        return
    try:
        os.setsid()
        # The short-lived child is reaped above. The worker is reparented and
        # reaped by the OS, including when Zellij keeps running for days.
        if os.fork():
            os._exit(0)
        null = os.open(os.devnull, os.O_RDWR)
        for descriptor in [0, 1, 2]:
            os.dup2(null, descriptor)
        if null > 2:
            os.close(null)
        os.execv(command[0], command)
    finally:
        os._exit(1)


def sha256(path: Path) -> str:
    if not stat.S_ISREG(path.stat().st_mode):
        raise ConfigError(f'Expected a regular file for hashing: {path}')
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path):
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError(f'Expected a regular JSON file: {path}')
    try:
        with path.open(encoding='utf-8') as stream:
            return json.load(stream)
    except RecursionError as error:
        raise ValueError(f'JSON nesting is too deep: {path}') from error


def atomic_write(path: Path, data: bytes, mode: int = 0o600) -> None:
    """Replace a file via a sibling temporary, without following its final symlink.

    The caller supplies an existing parent directory. File data is fsynced, but
    parent directories are not; this is not a power-loss durability guarantee.
    """
    fd, temporary = tempfile.mkstemp(prefix='.' + path.name + '-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temporary)


def json_bytes(value) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode('utf-8')


class FileLock:
    """Nonblocking OS lock; retain the lock file after release to avoid races.

    A busy lock raises OSError rather than waiting. Closing the descriptor or
    ending the process releases ownership; a leftover file is not a stale lock.
    """

    def __init__(self, path: Path):
        self.path = path
        self.fd = None

    def __enter__(self):
        if self.path.is_symlink():
            raise ConfigError(f'Refusing a lock symlink: {self.path}')
        flags = os.O_RDWR | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0)
        self.fd = os.open(self.path, flags, 0o600)
        try:
            info = os.fstat(self.fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ConfigError(f'Unsafe lock file: {self.path}')
            if hasattr(os, 'getuid') and info.st_uid != os.getuid():
                raise ConfigError(f'Lock belongs to another user: {self.path}')
            try:
                if os.name == 'nt':
                    import msvcrt
                    if info.st_size == 0:
                        os.write(self.fd, b'0')
                    os.lseek(self.fd, 0, os.SEEK_SET)
                    msvcrt.locking(self.fd, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as error:
                if error.errno in [errno.EACCES, errno.EAGAIN, errno.EDEADLK]:
                    raise OSError(error.errno, f'Lock is in use: {self.path}; '
                                  'retry after the other helper finishes (do not delete the lock file)') from error
                raise
        except BaseException:
            os.close(self.fd)
            self.fd = None
            raise
        return self

    def __exit__(self, *_):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


def configuration_lock(directory: Path) -> FileLock:
    """Coordinate setup/restore/preferences across directory replacement.

    Callers resolve the physical directory first. A lock inside that directory
    would move into the backup on publication and could not protect new writers.
    """
    return FileLock(directory.parent / ('.' + directory.name + '.zj-install.lock'))


def private_tempdir(parent: Path, prefix: str) -> Path:
    """Private from creation on POSIX; restrict inherited Windows ACLs before use."""
    path = Path(tempfile.mkdtemp(prefix=prefix, dir=parent))
    try:
        if os.name == 'nt':
            identity = subprocess.run(['whoami', '/user', '/fo', 'csv', '/nh'],
                                      capture_output=True, check=True, timeout=10)
            match = re.search(rb'S-1-(?:\d+-)*\d+', identity.stdout)
            if not match:
                raise ConfigError('Could not establish the current Windows user SID')
            sid = match.group().decode('ascii')
            subprocess.run(['icacls', str(path), '/inheritance:r', '/grant:r',
                            f'*{sid}:(OI)(CI)F', '*S-1-5-18:(OI)(CI)F'],
                           capture_output=True, check=True, timeout=10)
        else:
            path.chmod(0o700)
    except BaseException:
        path.rmdir()
        raise
    return path


def load_versions(root: Path) -> dict:
    return validate_versions(read_json(root / 'versions.json'))


def deployment_ledger(directory: Path) -> Path | None:
    """Only regular, local ledgers can supply deployment or snapshot pins."""
    path = directory / '.zellij-config-versions.json'
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(mode):
        raise ConfigError(f'Unsafe deployment ledger: {path}')
    return path


def valid_repository(value: str) -> bool:
    parts = value.split('/')
    return len(parts) == 2 and all(part not in ('.', '..') and re.fullmatch(r'[A-Za-z0-9_.-]+', part)
                                   for part in parts)


def validate_versions(pins: dict) -> dict:
    """Check the identifiers, paths and digests used to construct URLs and local filenames."""
    if (not isinstance(pins, dict) or type(pins.get('schema')) is not int
            or pins['schema'] != 1 or not isinstance(pins.get('plugins'), list)):
        raise ConfigError('Unsupported versions.json schema')

    def text(value, label, pattern=None):
        if (not isinstance(value, str) or not value or not value.isprintable()
                or (pattern and not re.fullmatch(pattern, value))):
            raise ConfigError(f'Invalid {label} in version metadata')
        return value

    names, assets = set(), set()
    for plugin in pins['plugins']:
        if not isinstance(plugin, dict):
            raise ConfigError('Invalid plugin metadata')
        name = text(plugin.get('name'), 'plugin name', r'[A-Za-z0-9_-]+')
        asset = text(plugin.get('asset'), 'plugin asset', r'[A-Za-z0-9_.-]+\.wasm')
        if name.casefold() in names:
            raise ConfigError(f'Invalid or duplicate plugin name: {name}')
        if asset.casefold() in assets:
            raise ConfigError(f'Invalid or duplicate plugin asset: {asset}')
        if 'source' in plugin and plugin['source'] != 'bundled':
            raise ConfigError(f'Unsupported plugin source: {name}')
        if not valid_repository(text(plugin.get('repository'), 'GitHub repository')):
            raise ConfigError('Invalid GitHub repository in version metadata')
        text(plugin.get('tag'), 'bundled source commit' if plugin.get('source') == 'bundled' else 'plugin tag',
             r'[0-9a-f]{40}' if plugin.get('source') == 'bundled' else None)
        if 'artifact_path' in plugin:
            if plugin.get('source') != 'bundled':
                raise ConfigError('Only bundled source plugins support artifact_path')
            artifact_path = text(plugin['artifact_path'], 'bundled artifact path', r'[A-Za-z0-9_./-]+')
            if (any(part in ['', '.', '..'] for part in artifact_path.split('/'))
                    or artifact_path.split('/')[-1] != asset):
                raise ConfigError('Invalid bundled artifact path')
        text(plugin.get('sha256'), 'plugin digest', r'[0-9a-f]{64}')
        notice = text(plugin.get('license_path'), 'upstream license path', r'[A-Za-z0-9_./-]+')
        if notice.startswith('/') or any(part in ['', '.', '..'] for part in notice.split('/')):
            raise ConfigError('Invalid upstream license path')
        if plugin.get('license') != 'MIT':
            raise ConfigError(f'Review redistribution permission before bundling {name}')
        names.add(name.casefold())
        assets.add(asset.casefold())
    zellij = pins.get('zellij')
    if not isinstance(zellij, dict) or not isinstance(zellij.get('assets'), dict) or not zellij['assets']:
        raise ConfigError('Invalid Zellij metadata')
    text(zellij.get('tag'), 'Zellij tag')
    for asset, digest in zellij['assets'].items():
        text(asset, 'Zellij asset name', r'[A-Za-z0-9_.-]+')
        text(digest, 'Zellij digest', r'[0-9a-f]{64}')
    return pins


def plugin_url(plugin: dict) -> str:
    tag = urllib.parse.quote(plugin['tag'], safe='')
    if plugin.get('source') == 'bundled':
        path = plugin.get('artifact_path', 'plugins/' + plugin['asset'])
        return f"https://raw.githubusercontent.com/{plugin['repository']}/{tag}/{path}"
    return f"https://github.com/{plugin['repository']}/releases/download/{tag}/{plugin['asset']}"


class HTTPSRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme != 'https':
            raise ConfigError('Refusing an HTTPS downgrade redirect')
        return super().redirect_request(request, fp, code, message, headers, newurl)


MAX_DOWNLOAD_BYTES = 128 * 1024 * 1024


def fetch_bytes(url: str, limit: int = MAX_DOWNLOAD_BYTES, *, timeout=10, budget=45, attempts=2) -> bytes:
    """Fetch HTTPS with size/retry limits and inherited proxy/system CA settings.

    Each attempt gets its own elapsed budget, checked between reads. A blocking
    read is still subject to its socket timeout, so budget is not a hard total
    wall-clock deadline across reads, redirects and retries.
    """
    if urllib.parse.urlsplit(url).scheme != 'https':
        raise ConfigError('Only HTTPS download URLs are supported')
    opener = urllib.request.build_opener(HTTPSRedirects())
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'zellij-config/1'})
            deadline = time.monotonic() + budget
            with opener.open(request, timeout=timeout) as response:
                result = bytearray()
                while True:
                    if time.monotonic() > deadline:
                        raise TimeoutError(f'Download exceeded {budget} seconds')
                    block = response.read(min(65536, limit - len(result) + 1))
                    if not block:
                        return bytes(result)
                    result.extend(block)
                    if len(result) > limit:
                        raise ConfigError('Download exceeds the size limit')
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt + 1 == attempts:
                raise ConfigError(f'HTTP {error.code} fetching {url}') from error
        except (OSError, http.client.HTTPException) as error:
            if attempt + 1 == attempts:
                raise ConfigError(f'Could not download {url}: {error}') from error
        time.sleep(0.25)
    raise ConfigError(f'Could not download {url}')


def github_release(repository: str, tag: str = 'latest') -> dict:
    endpoint = 'latest' if tag == 'latest' else 'tags/' + urllib.parse.quote(tag, safe='')
    release = json.loads(fetch_bytes(f'https://api.github.com/repos/{repository}/releases/{endpoint}', 4 * 1024 * 1024))
    if (not isinstance(release, dict) or not isinstance(release.get('tag_name'), str)
            or not release['tag_name'].strip() or not release['tag_name'].isprintable()):
        raise ConfigError(f'Invalid release tag from {repository}')
    if tag != 'latest' and release['tag_name'] != tag:
        raise ConfigError(f'Release tag from {repository} differs from the requested tag')
    return release
