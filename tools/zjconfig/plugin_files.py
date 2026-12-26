"""Verify release plugins and their offline copies."""
from __future__ import annotations

import hashlib
from pathlib import Path
import stat

from .common import MAX_DOWNLOAD_BYTES, ConfigError, plugin_url


def distribution_notices(root: Path, pins: dict) -> dict[str, bytes]:
    """Read the exact notices shared by repository validation and deployment."""
    notices = {}
    for pin in pins['plugins']:
        name = pin['name'] + '.txt'
        notice = (root / 'licenses' / name).read_bytes()
        if b'Copyright' not in notice or b'Permission is hereby granted, free of charge' not in notice:
            raise ConfigError(f'Missing required MIT notice for {pin["name"]}')
        notices[name] = notice
        dependencies = pin['name'] + '-dependencies.txt'
        data = (root / 'licenses' / dependencies).read_bytes()
        header = f"{pin['name']} {pin['tag']}\nRelease SHA-256 {pin['sha256']}\n".encode()
        if not data.startswith(header) or hashlib.sha256(data).hexdigest() != pin.get('dependency_notice_sha256'):
            raise ConfigError(f'Review and refresh dependency notices for {pin["name"]} {pin["tag"]}')
        notices[dependencies] = data
    return notices


def verified(data: bytes, pin: dict) -> bytes:
    """Check trusted pinned bytes and the WASM header, not plugin safety/behavior."""
    if hashlib.sha256(data).hexdigest() != pin['sha256']:
        raise ConfigError(f'Plugin checksum mismatch: {pin["name"]}')
    if not data.startswith(b'\0asm\x01\0\0\0'):
        raise ConfigError(f'Not a WebAssembly v1 plugin: {pin["asset"]}')
    return data


def verified_file(path: Path, pin: dict) -> bytes:
    """Apply the download size ceiling locally and avoid opening devices or pipes."""
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_DOWNLOAD_BYTES:
        raise ConfigError(f'Invalid plugin file: {path}')
    return verified(path.read_bytes(), pin)


def download(pin: dict) -> bytes:
    """Fetch and verify the pinned asset. The live CI probe tests this path explicitly."""
    from .network import fetch_bytes
    data = fetch_bytes(plugin_url(pin), timeout=3, budget=8, attempts=1)
    return verified(data, pin)


def acquire(pin: dict, bundled: Path, *, offline=False) -> tuple[bytes, str]:
    """Only contact the release host to recover missing or damaged local bytes."""
    try:
        return verified_file(bundled, pin), 'bundle'
    except (ConfigError, OSError) as failure:
        reason = f'No verified local copy of {pin["name"]}: {failure}'
        if offline:
            raise ConfigError(f'{reason}. Offline mode: restore {bundled}.') from failure
    try:
        return download(pin), 'download'
    except (ConfigError, OSError, ValueError) as error:
        raise ConfigError(f'{reason}. Download failed: {error}. Restore {bundled}.') from error
