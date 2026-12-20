"""Prepare verified plugins and local preference snapshots outside the checkout."""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess
import shutil
import time

from .arguments import global_options
from .common import (
    ConfigError, FileLock, atomic_write, deployment_ledger, json_bytes, plugin_url,
    private_tempdir, read_json, validate_versions, zellij_executable,
)
from .kdl import ConfigDocument, Node, quote
from .plugin_files import acquire, verified_file


def needs_plugins(arguments: list[str]) -> bool:
    """Classify session startup using the selected Zellij CLI's known grammar.

    This also controls preference preparation and automatic notices. Review the
    command/option tables when upgrading Zellij; it is not a general CLI parser.
    """
    prefix = arguments[:arguments.index('--')] if '--' in arguments else arguments
    options = list(global_options(prefix))
    index = options[-1].stop if options else 0
    command_args = prefix[index:]
    if command_args[:1] == ['terminal']:
        # terminal -e owns the rest of argv, including a child's --help.
        for position, item in enumerate(command_args):
            if re.match(r'^-[cfbr]*e', item):
                command_args = command_args[:position]
                break
    if (any(option.name in ['--version', '-V', '--help', '-h'] for option in options)
            or any(item in ['--help', '-h', '--clean'] for item in command_args)):
        return False
    # These commands inspect or control a server; they don't start a new one.
    commands = {'setup', 'list-sessions', 'ls', 'list-aliases', 'la', 'kill-session', 'k',
                'kill-all-sessions', 'ka', 'delete-session', 'd', 'delete-all-sessions', 'da',
                'action', 'ac', 'plugin', 'p', 'pipe', 'edit', 'e', 'run', 'r',
                'web', 'watch', 'w', 'subscribe', 'events', 'prompt', 'help'}
    return index == len(prefix) or prefix[index] not in commands


def arguments_for_config(arguments: list[str], file: Path, runtime: Path) -> list[str]:
    """Replace the config-file selector, preserving layout/theme dir and argv."""
    options = list(global_options(arguments))
    directory = any(option.name == '--config-dir' for option in options)
    removed, retained = set(), {}
    for option in options:
        if option.name in ['--config', '-c']:
            removed.update(range(option.start, option.stop))
            if option.retained:
                retained[option.start] = option.retained
    result = [retained.get(index, item) for index, item in enumerate(arguments)
              if index not in removed or index in retained]
    prefix = ['--config', str(runtime)]
    if not directory:
        # An explicit environment directory may intentionally supply different
        # layouts/themes from the selected config file's own directory.
        selected = Path(os.environ['ZELLIJ_CONFIG_DIR']).expanduser() if os.environ.get('ZELLIJ_CONFIG_DIR') else file.parent
        prefix += ['--config-dir', str(selected)]
    return [*prefix, *result]


RETRY_SECONDS = 300


def resource_directory(arguments: list[str], file: Path) -> Path:
    """Follow native config-directory selection without changing its argv."""
    selected = os.environ.get('ZELLIJ_CONFIG_DIR')
    for option in global_options(arguments):
        if option.name == '--config-dir':
            selected = option.value
    return Path(selected).expanduser().resolve() if selected else file.parent


def layout_source(roots: list[Node], arguments: list[str], file: Path) -> Path:
    source = resource_directory(arguments, file) / 'layouts'
    configured = [node for node in roots if node.name == 'layout_dir']
    if configured and configured[-1].arguments:
        source = Path(configured[-1].arguments[0]).expanduser().resolve()
    return source


def runtime_directory(file: Path, state: Path) -> Path:
    key = hashlib.sha256(str(file.resolve()).encode('utf-8')).hexdigest()
    return state.resolve() / ('runtime-' + key)


def rendered_layouts(source: Path, settings: dict) -> dict[str, str]:
    """Use the same named layout inventory for configure, doctor and launch."""
    from .preferences import render_layout
    rendered = {}
    for path in sorted(source.glob('*.kdl')):
        if path.is_file():
            rendered[path.name] = render_layout(path.read_text(encoding='utf-8'), path.name, settings)
    # Zellij can supply its own default layout when a custom tree has none.
    if settings['layout'] != 'default' and settings['layout'] + '.kdl' not in rendered:
        raise ConfigError(f'Layout {settings["layout"]} is missing from {source}')
    return rendered


def layout_generation(source: Path, directory: Path, settings: dict) -> tuple[Path, dict[str, bytes]]:
    """Compute the layout path from rendered names and bytes. doctor can predict it without writing."""
    rendered = {name: text.encode('utf-8') for name, text in rendered_layouts(source, settings).items()}
    identity = hashlib.sha256(json_bytes({name: hashlib.sha256(data).hexdigest()
                                         for name, data in rendered.items()})).hexdigest()
    destination = directory / ('layouts-' + identity)
    return destination, rendered


def snapshot_layouts(source: Path, directory: Path, settings: dict) -> Path:
    """Snapshot available named KDL resources; retain older content generations.

    layout_dir selects the snapshot without rewriting explicit layout-file argv.
    Pair completeness is enforced by the repository checker, not by this copy.
    """
    destination, rendered = layout_generation(source, directory, settings)
    if destination.is_symlink() or (destination.exists() and not destination.is_dir()):
        raise ConfigError(f'Unsafe runtime layout directory: {destination}')
    if not destination.exists():
        stage = private_tempdir(directory, '.layouts-')
        try:
            for name, data in rendered.items():
                atomic_write(stage / name, data)
            os.replace(stage, destination)
        finally:
            if stage.exists():
                shutil.rmtree(stage)
    else:
        if {path.name for path in destination.glob('*.kdl')} != rendered.keys():
            raise ConfigError(f'Runtime layout snapshot changed: {destination}')
        for name, data in rendered.items():
            path = destination / name
            if path.is_symlink() or not path.is_file() or path.read_bytes() != data:
                raise ConfigError(f'Runtime layout snapshot changed: {path}')
    return destination


def store_if_changed(path: Path, data: bytes) -> None:
    if path.is_symlink() or not path.is_file() or path.stat().st_size != len(data) or path.read_bytes() != data:
        atomic_write(path, data)


def retry_later(path: Path, pin: dict, now: int) -> bool:
    """Honor a recent failure only for this URL and at most one cooldown into the future."""
    try:
        data = read_json(path)
        until = data.get('until') if isinstance(data, dict) else None
        return (isinstance(until, int) and data.get('url') == plugin_url(pin)
                and now < until <= now + RETRY_SECONDS)
    except (OSError, ValueError):
        return False


def plugin_manifest(file: Path) -> Path | None:
    # Setup preserves unrelated target files, including a user's versions.json.
    ledger = deployment_ledger(file.parent)
    if ledger is not None:
        return ledger
    source = file.parent / 'versions.json'
    return source if source.is_file() and not source.is_symlink() else None


def managed_plugins(file: Path, document: ConfigDocument, manifest: Path | None):
    pins = validate_versions(read_json(manifest)) if manifest else {'plugins': []}
    active = set(document.locations) if manifest else set()
    selected = []
    for pin in pins['plugins']:
        # A checkout uses pinned URLs. Setup rewrites the same pins to local paths.
        aliases = {plugin_url(pin), 'file:' + (file.parent / 'plugins' / pin['asset']).as_posix()}
        if active & aliases:
            selected.append((pin, active & aliases))
    return pins, selected


def prepare(file: Path, arguments: list[str], state: Path, *, offline=False, now=None) -> list[str]:
    """Return startup argv for a verified config generation, preserving source bytes.

    Only aliases matching adjacent pin metadata get managed plugin fallback.
    Preferences can apply without a manifest. No real Zellij parsing happens
    here; the installer/checker provide that separate validation step.
    """
    from .preferences import render_document, settings_bytes, settings_snapshot
    now = int(time.time()) if now is None else now
    file = file.resolve()
    settings, original_settings = settings_snapshot(file.parent)
    if settings is not None and settings['quit_confirmation'] == 'native':
        version = subprocess.run([zellij_executable(), '--version'], capture_output=True,
                                 text=True, check=True, timeout=5).stdout.strip()
        match = re.fullmatch(r'zellij (\d+)\.(\d+)\.\d+', version)
        if not match or tuple(map(int, match.groups())) < (0, 46):
            raise ConfigError('Native quit confirmation requires stable Zellij 0.46 or newer')
    if settings is not None and settings['git_status'] and not shutil.which('git'):
        print('zj: Git status disabled for this launch: git is not on PATH.', flush=True)
        settings = {**settings, 'git_status': False}
    manifest = plugin_manifest(file)
    if manifest is None and settings is None:
        return arguments
    document = ConfigDocument(file.read_text(encoding='utf-8'))
    pins, selected = managed_plugins(file, document, manifest)
    if not selected and settings is None:
        return arguments
    quote(str(file))  # Reject control characters before creating state.
    if state.is_symlink():
        raise ConfigError(f'Refusing an update/runtime state symlink: {state}')
    state = state.resolve()  # Embed absolute file: and layout paths regardless of the launch cwd.
    state.mkdir(parents=True, mode=0o700, exist_ok=True)
    directory = runtime_directory(file, state)
    with FileLock(directory.with_suffix('.lock')):
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ConfigError(f'Unsafe runtime directory: {directory}')
        if not directory.exists():
            temporary = private_tempdir(state, '.runtime-')
            try:
                os.replace(temporary, directory)
            finally:
                if temporary.exists():
                    temporary.rmdir()
        if os.name != 'nt':
            if directory.stat().st_uid != os.getuid():
                raise ConfigError(f'Runtime directory belongs to another user: {directory}')
            directory.chmod(0o700)
        replacements = {}
        missing = []
        for pin, aliases in selected:
            destination = directory / (pin['sha256'] + '.wasm')
            fallback = directory / (pin['sha256'] + '.bundled.wasm')
            # Keep downloads and bundled copies in separate cache files. Online
            # launches can then retry a release after falling back to its bundle.
            if pin.get('source') == 'bundled':
                candidates = [fallback]
            elif offline:
                candidates = [destination, fallback]
            else:
                candidates = [destination]
            for cached in candidates:
                if cached.is_symlink():
                    continue
                try:
                    verified_file(cached, pin)
                except (OSError, ConfigError):
                    continue
                for alias in aliases:
                    replacements[alias] = 'file:' + cached.as_posix()
                break
            else:
                retry = directory / (pin['name'] + '-' + pin['sha256'] + '.retry.json')
                cooling = not offline and pin.get('source') != 'bundled' and retry_later(retry, pin, now)
                missing.append((pin, aliases, destination, retry, cooling))

        def resolve(item):
            pin, _, _, _, cooling = item
            bundled = file.parent / 'plugins' / pin['asset']
            attempted = not offline and not cooling and pin.get('source') != 'bundled'
            try:
                data, origin = acquire(pin, bundled, offline=offline or cooling)
            except ConfigError:
                if not cooling:
                    raise
                # A missing/bad backup must not prevent trying an available
                # network just because an earlier request failed.
                attempted = True
                data, origin = acquire(pin, bundled)
            return data, origin, attempted

        if missing:
            # Only parallelize multiple reads/downloads. The lock owner
            # publishes verified results serially.
            if len(missing) == 1:
                resolved = [resolve(missing[0])]
            else:
                with ThreadPoolExecutor(max_workers=min(3, len(missing))) as pool:
                    resolved = list(pool.map(resolve, missing))
            for (pin, aliases, destination, retry, _), (data, origin, attempted) in zip(missing, resolved):
                if origin == 'download':
                    atomic_write(destination, data)
                    chosen = destination
                    retry.unlink(missing_ok=True)
                else:
                    # Snapshot verified fallback bytes outside the checkout too;
                    # later git pulls cannot change a running session's files.
                    chosen = directory / (pin['sha256'] + '.bundled.wasm')
                    store_if_changed(chosen, data)
                    if attempted:
                        atomic_write(retry, json_bytes({'url': plugin_url(pin), 'until': now + RETRY_SECONDS}))
                    kind = 'build' if pin.get('source') == 'bundled' else 'fallback'
                    print(f'zj: {pin["name"]}: using verified bundled {kind}', flush=True)
                for alias in aliases:
                    replacements[alias] = 'file:' + chosen.as_posix()
        if settings is None:
            configured = document.replace_locations(replacements)
        else:
            source = layout_source(document.roots, arguments, file)
            layouts = snapshot_layouts(source, directory, settings)
            configured = render_document(document, settings, layout_dir=layouts, locations=replacements)
        rendered = configured.encode('utf-8')
        # Source config, pins and local preferences can change during downloads.
        if (file.read_text(encoding='utf-8') != document.text
                or plugin_manifest(file) != manifest
                or (manifest is not None and validate_versions(read_json(manifest)) != pins)
                or settings_bytes(file.parent) != original_settings):
            raise ConfigError('Config or pins changed during plugin preparation; rerun zj')
        # Keep generations immutable: another launch must not switch the active
        # session's plugin selection or replace the config it watches.
        generation = hashlib.sha256(rendered).hexdigest()
        output = directory / (generation + '.kdl')
        store_if_changed(output, rendered)
    return arguments_for_config(arguments, file, output)
