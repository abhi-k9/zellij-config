"""Explicit version selection and verified Zellij/plugin artifact management."""
from __future__ import annotations

import hashlib
import io
from pathlib import Path
import platform
import re
import tarfile
import zipfile
from urllib.parse import quote

from .common import ConfigError, FileLock, atomic_write, fetch_bytes, github_release, json_bytes, load_versions, plugin_url
from .kdl import ConfigDocument


def checksums(pins: dict) -> bytes:
    return ('# Generated from versions.json; update with tools/manage.py versions update.\n' +
            ''.join(f"{p['sha256']}  {plugin_url(p)}\n" for p in pins['plugins'])).encode()


def documentation(pins: dict) -> bytes:
    """Generate the version guide from pins; edit this text before VERSIONS.md."""
    has_bundled = any(p.get('source') == 'bundled' for p in pins['plugins'])
    lines = ['# Selected versions', '', 'Generated from `versions.json`. Pins change only on an explicit update.', '',
             f"Zellij: **{pins['zellij']['tag']}**. These pins select artifacts; CI records validation.", '',
             '| Plugin | Tag / source commit | Artifact | SHA-256 |' if has_bundled else
             '| Plugin | Tag | Release artifact | SHA-256 |', '| --- | --- | --- | --- |']
    lines += [f"| {p['name']} | {p['tag']} | {plugin_url(p)} | `{p['sha256']}` |" for p in pins['plugins']]
    if has_bundled:
        lines += ['', 'Entries with `source: "bundled"` are repository-built plugins pinned to an',
                  'immutable artifact commit, not GitHub releases. Launch/setup use the verified',
                  'bundled bytes without downloading. `versions check` and `versions update --all`',
                  'leave these builds alone; explicit plugin updates require rebuilding and review.',
                  'See the [quit-confirmation build guide](docs/QUIT_CONFIRMATION.md) and',
                  '[Monocle compatibility build](plugin-sources/monocle/README.md).']
    lines += ['', '## Change versions when you choose', '',
              'Run these commands from the full source checkout, not a copied launcher helper.', '', '```sh',
              'python3 tools/manage.py versions check',
              'python3 tools/manage.py versions update --all',
              'python3 tools/manage.py versions update --plugin zjstatus=latest',
              'python3 tools/manage.py versions update --zellij latest',
              f"python3 tools/manage.py versions update --zellij {pins['zellij']['tag']}",
              'python3 tools/manage.py install-zellij --bin-dir ~/.local/bin',
              './check.sh', './launcher/zj --config-dir . attach --create project', '```', '',
              'On Windows use `python` instead of `python3` and `launcher/zj.cmd` to start.', '',
              '`versions check` contacts GitHub and reports selected versus latest tags without changing',
              'source files. A successful lookup exits 0 even when tags differ; it does not test',
              'compatibility or imply that a different tag is newer. The launcher\'s `--check-updates`',
              'command has its own 0/1/2 status contract; see the [configuration guide](docs/CONFIGURATION.md#update-notices).', '',
              'A plugin update downloads and verifies the selected WASM files and upstream notices',
              'before changing pins, bundled bytes, licenses and generated references. Selecting a',
              'Zellij version records the release asset digests; it does not download or replace the',
              'executable until `install-zellij` is run. On Windows choose a binary directory on PATH',
              'instead of copying the Unix `~/.local/bin` example unchanged.', '',
              'Checks use the executable selected by PATH or `ZJ_ZELLIJ_BIN`, not the manifest tag.',
              'After installing a different Zellij version, verify that executable with `--version`',
              'and point `ZJ_ZELLIJ_BIN` at it when testing multiple installations.', '',
              'Review `git diff` and run the checks before committing. A direct checkout is the live',
              'source configuration; new launcher sessions use its updated pins without setup.',
              'A separately deployed copy needs setup again. The Zellij executable changes only',
              'through the explicit install-zellij command (or your package manager). Updating installed',
              'standalone launcher copies is a separate `install --launcher-only` operation.', '',
              'If a new plugin release has no published GitHub digest, provide a trusted digest with',
              '`--sha256 NAME=HEX`; the updater refuses to treat its own computed hash as independent',
              'verification. Updates never select prereleases through `latest`. A trusted hash proves',
              'artifact identity, not compatibility: test the selected Zellij/plugin combination',
              'before adopting it. See the [local preferences and migration guide](docs/GENERALIZATION.md).', '']
    return '\n'.join(lines).encode()


def release_asset(release: dict, name: str) -> dict:
    assets = release.get('assets')
    if not isinstance(assets, list) or not all(isinstance(asset, dict) for asset in assets):
        raise ConfigError(f'Invalid release asset list for {name}')
    found = [asset for asset in assets if asset.get('name') == name]
    if len(found) != 1:
        raise ConfigError(f'Release must contain exactly one {name} asset')
    return found[0]


def published_digest(asset: dict, override: str | None = None) -> str:
    """Choose the expected hash before download, requiring both sources to agree if supplied."""
    digest = asset.get('digest', '') or ''
    if override:
        if not re.fullmatch('[0-9a-f]{64}', override):
            raise ConfigError('Expected a lowercase SHA-256 digest')
        if digest and digest != 'sha256:' + override:
            raise ConfigError('Supplied checksum disagrees with the published digest')
        return override
    if not isinstance(digest, str) or not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
        raise ConfigError('Upstream has no published SHA-256; supply a trusted --sha256 NAME=HEX value')
    return digest[7:]


def verified_asset(asset: dict, expected: str) -> bytes:
    if not isinstance(asset.get('browser_download_url'), str):
        raise ConfigError(f'Invalid download URL for {asset["name"]}')
    data = fetch_bytes(asset['browser_download_url'])
    if hashlib.sha256(data).hexdigest() != expected:
        raise ConfigError(f'Checksum mismatch for {asset["name"]}')
    return data


def license_terms(notice: bytes) -> str:
    """Allow copyright-holder/year changes; require review of changed terms."""
    text = notice.decode('utf-8')
    if 'Copyright' not in text or 'Permission is hereby granted, free of charge' not in text:
        raise ConfigError('Expected the upstream MIT copyright and permission notice')
    return ' '.join(' '.join(line for line in text.splitlines()
                            if not line.lstrip().startswith('Copyright')).split())


def check_versions(root: Path) -> int:
    """Report remote tag differences; successful lookups return 0 even if different."""
    pins = load_versions(root)
    for repository, tag in [('zellij-org/zellij', pins['zellij']['tag']),
                            *[(p['repository'], p['tag']) for p in pins['plugins']
                              if p.get('source') != 'bundled']]:
        latest = github_release(repository)['tag_name']
        print(f'{repository}: pinned {tag}; latest {latest}' + (' (different)' if latest != tag else ' (current)'))
    for plugin in pins['plugins']:
        if plugin.get('source') == 'bundled':
            print(f'{plugin["name"]}: bundled build pinned to {plugin["tag"]}; rebuild explicitly to change')
    return 0


def update(root: Path, selections: dict[str, str], zellij_tag: str | None,
           all_latest=False, overrides: dict[str, str] | None = None) -> None:
    """Publish selected pins and plugin bytes after verification, without upgrading Zellij.

    Zellij selections update asset hashes only. Rollback covers ordinary failures
    during per-file publication; the collection is not a crash-atomic transaction.
    """
    overrides = overrides or {}
    with FileLock(root / '.versions.lock'):
        pins = load_versions(root)
        original = json_bytes(pins)
        if all_latest:
            selections = {p['name']: 'latest' for p in pins['plugins'] if p.get('source') != 'bundled'} | selections
            zellij_tag = zellij_tag or 'latest'
        unknown = set(selections) - {p['name'] for p in pins['plugins']}
        if unknown:
            raise ConfigError('Unknown plugin(s): ' + ', '.join(sorted(unknown)))
        bundled = {p['name'] for p in pins['plugins'] if p.get('source') == 'bundled'} & set(selections)
        if bundled:
            raise ConfigError('Bundled plugins require a reviewed manual rebuild: ' + ', '.join(sorted(bundled)))
        unused = set(overrides) - set(selections)
        if unused:
            raise ConfigError('Checksum supplied for unselected plugin(s): ' + ', '.join(sorted(unused)))
        if not selections and not zellij_tag:
            raise ConfigError('Select --all, --plugin NAME=TAG, or --zellij TAG')
        changes: dict[Path, bytes] = {}
        config = root / 'config.kdl'
        original_config = config.read_bytes()
        document = ConfigDocument(original_config.decode('utf-8'))
        if document.locations != sorted(plugin_url(pin) for pin in pins['plugins']):
            raise ConfigError('Source config pins differ from versions.json; reconcile them before updating')
        replacements = {}
        for plugin in pins['plugins']:
            if plugin['name'] not in selections:
                continue
            release = github_release(plugin['repository'], selections[plugin['name']])
            tag = release['tag_name']
            asset = release_asset(release, plugin['asset'])
            override = overrides.get(plugin['name'])
            if tag == plugin['tag']:
                if (override or asset.get('digest')) and published_digest(asset, override) != plugin['sha256']:
                    raise ConfigError(f'Checksum changed for pinned {plugin["name"]} {tag}; review the release')
                print(f'{plugin["name"]}: already pinned to {tag}')
                continue
            old_url = plugin_url(plugin)
            digest = published_digest(asset, override)
            data = verified_asset(asset, digest)
            if not data.startswith(b'\0asm\x01\0\0\0'):
                raise ConfigError('Downloaded plugin is not WebAssembly v1')
            # Retain the exact pinned upstream notice, rather than inventing one.
            notice = fetch_bytes(f"https://raw.githubusercontent.com/{plugin['repository']}/{quote(tag, safe='')}/{plugin['license_path']}", 256 * 1024)
            previous_notice = root / 'licenses' / (plugin['name'] + '.txt')
            if license_terms(notice) != license_terms(previous_notice.read_bytes()):
                raise ConfigError(f'Review the changed license for {plugin["name"]} before updating')
            plugin['tag'], plugin['sha256'] = tag, digest
            replacements[old_url] = plugin_url(plugin)
            changes[root / 'plugins' / plugin['asset']] = data
            changes[root / 'licenses' / (plugin['name'] + '.txt')] = notice
        text = document.replace_locations(replacements)
        if zellij_tag:
            release = github_release('zellij-org/zellij', zellij_tag)
            old_tag = pins['zellij']['tag']
            pins['zellij']['tag'] = release['tag_name']
            for name, previous in pins['zellij']['assets'].items():
                digest = published_digest(release_asset(release, name))
                if old_tag == release['tag_name'] and digest != previous:
                    raise ConfigError(f'Checksum changed for pinned {name} {old_tag}; review the release')
                pins['zellij']['assets'][name] = digest
            text = text.replace('targeting ' + old_tag, 'targeting ' + release['tag_name'])
        if json_bytes(pins) == original:
            print('All selected pins are already current; no files changed.')
            return
        changes[config] = text.encode('utf-8')
        changes[root / 'versions.json'] = json_bytes(pins)
        changes[root / 'plugins.sha256'] = checksums(pins)
        changes[root / 'VERSIONS.md'] = documentation(pins)
        # Other updater processes honor the lock, but a contributor can edit the
        # source during a download. Recheck both inputs before replacing files.
        if config.read_bytes() != original_config or json_bytes(load_versions(root)) != original:
            raise ConfigError('The configuration changed during the download; retry after reviewing local edits')
        old = {path: path.read_bytes() if path.exists() else None for path in changes}
        written = []
        try:
            for path, data in changes.items():
                written.append(path)  # A signal can arrive after replace() but before it returns.
                atomic_write(path, data, 0o644)
        except BaseException:
            for path in reversed(written):
                if old[path] is None:
                    path.unlink(missing_ok=True)
                elif not path.exists() or path.read_bytes() != old[path]:
                    atomic_write(path, old[path], 0o644)
            raise
        print('Updated repository pins, verified plugins and notices. Review git diff, run checks, then explicitly reinstall.')


def install_zellij(root: Path, binary_dir: Path) -> Path:
    """Install one pinned platform artifact; do not change source pins or PATH."""
    pins = load_versions(root)
    system, machine = platform.system(), platform.machine().lower()
    arch = 'aarch64' if machine in ['aarch64', 'arm64'] else 'x86_64' if machine in ['x86_64', 'amd64'] else None
    target = {'Linux': 'unknown-linux-musl', 'Darwin': 'apple-darwin', 'Windows': 'pc-windows-msvc'}.get(system)
    if not arch or not target:
        raise ConfigError(f'Unsupported Zellij binary platform: {system}/{machine}')
    name = f'zellij-{arch}-{target}.' + ('zip' if system == 'Windows' else 'tar.gz')
    if name not in pins['zellij']['assets']:
        raise ConfigError(f'No pinned Zellij artifact for {name}')
    url = f"https://github.com/zellij-org/zellij/releases/download/{quote(pins['zellij']['tag'], safe='')}/{name}"
    data = verified_asset({'name': name, 'browser_download_url': url}, pins['zellij']['assets'][name])
    executable = 'zellij.exe' if system == 'Windows' else 'zellij'
    try:
        if system == 'Windows':
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                members = [info for info in archive.infolist() if not info.is_dir() and Path(info.filename).name == executable]
                if len(members) != 1 or members[0].file_size > 150 * 1024 * 1024:
                    raise ConfigError('Invalid Zellij archive member')
                payload = archive.read(members[0])
        else:
            with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
                members = [member for member in archive if member.name == 'zellij']
                if len(members) != 1 or not members[0].isfile() or members[0].size > 150 * 1024 * 1024:
                    raise ConfigError('Invalid Zellij archive member')
                payload = archive.extractfile(members[0]).read()
    except (tarfile.TarError, zipfile.BadZipFile, EOFError) as error:
        raise ConfigError(f'Invalid Zellij release archive: {name}') from error
    if not payload:
        raise ConfigError('Empty Zellij executable in release archive')
    binary_dir = binary_dir.expanduser().resolve()
    binary_dir.mkdir(parents=True, exist_ok=True)
    with FileLock(binary_dir / '.zj-binary.lock'):
        destination = binary_dir / executable
        atomic_write(destination, payload, 0o755)
    print(f'Installed verified {pins["zellij"]["tag"]}: {destination}')
    return destination
