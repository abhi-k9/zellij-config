"""Acquire verified release plugins or explicitly bundled source builds."""
from __future__ import annotations

import hashlib
from pathlib import Path
import stat

from .common import MAX_DOWNLOAD_BYTES, ConfigError, fetch_bytes, plugin_url


def distribution_notices(root: Path, pins: dict) -> dict[str, bytes]:
    """Read the exact notices shared by repository validation and deployment."""
    notices = {}
    library = 'rust-std.COPYRIGHT.txt'
    if any(pin.get('source') == 'bundled' for pin in pins['plugins']):
        notices[library] = (root / 'licenses' / library).read_bytes()
        digest = hashlib.sha256(notices[library]).hexdigest().encode()
    for pin in pins['plugins']:
        name = pin['name'] + '.txt'
        notice = (root / 'licenses' / name).read_bytes()
        if b'Copyright' not in notice or b'Permission is hereby granted, free of charge' not in notice:
            raise ConfigError(f'Missing required MIT notice for {pin["name"]}')
        if pin.get('source') == 'bundled' and b'SHA-256 ' + digest not in notice:
            raise ConfigError(f'Bundled build license notices drifted: {pin["name"]}')
        notices[name] = notice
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


def acquire(pin: dict, bundled: Path, *, offline=False) -> tuple[bytes, str]:
    """Use local builds directly; release artifacts prefer a verified download."""
    error = None
    local_build = pin.get('source') == 'bundled'
    if not offline and not local_build:
        try:
            data = fetch_bytes(plugin_url(pin), timeout=3, budget=8, attempts=1)
            return verified(data, pin), 'download'
        except (ConfigError, OSError, ValueError) as failure:
            error = failure
    try:
        # A fallback must pass the same digest and header checks as a download.
        return verified_file(bundled, pin), 'bundle'
    except (ConfigError, OSError) as failure:
        if local_build:
            raise ConfigError(f'No valid bundled build for {pin["name"]}: {failure}') from failure
        reason = f'Download unavailable ({error}); ' if error else 'Offline mode; '
        raise ConfigError(reason + f'no valid bundled fallback for {pin["name"]}: {failure}') from failure
