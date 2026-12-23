"""Prepare verified plugins and local preference snapshots outside the checkout."""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
import shutil
import time

from .arguments import global_options
from .common import (
    ConfigError, FileLock, atomic_write, deployment_ledger, json_bytes, plugin_url,
    private_tempdir, read_json, validate_versions,
)
from .kdl import ConfigDocument, Node, parse, quote
from .plugin_files import acquire, verified_file


def starts_session(arguments: list[str]) -> bool:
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


def compact_layout(document: ConfigDocument, arguments: list[str], file: Path, settings: dict | None) -> bool:
    """Skip acquisition only for named compact layouts with no other plugin use.

    Custom names, inline KDL, paths, startup plugins and layout overrides in
    subcommands take the conservative path. Let Zellij resolve those itself.
    """
    roots = document.roots
    if any(node.name == 'load_plugins' for node in roots):
        return False
    if [child.name for root in roots if root.name == 'plugins' for child in root.children] != ['zjstatus']:
        return False
    prefix = arguments[:arguments.index('--')] if '--' in arguments else arguments
    if any(arg.split('=', 1)[0] in ('--default-layout', '--layout-dir', '--layout-string') for arg in prefix):
        return False
    layout = settings['layout'] if settings else next(
        (node.arguments[0] for node in reversed(roots) if node.name == 'default_layout' and node.arguments), 'default')
    for option in global_options(arguments):
        if option.name in ('-n', '--new-session-with-layout', '-l', '--layout'):
            layout = option.value
    if layout not in ('default', 'minimal', 'dev'):
        return False

    def native(nodes):
        return all((node.name != 'plugin' or node.properties.get('location') == 'compact-bar')
                   and native(node.children) for node in nodes)

    source = layout_source(roots, arguments, file)
    try:
        return all(native(parse((source / (layout + suffix)).read_text(encoding='utf-8')))
                   for suffix in ('.kdl', '.swap.kdl'))
    except (ConfigError, OSError, UnicodeError):
        return False


def managed_plugins(file: Path, document: ConfigDocument, manifest: Path | None):
    pins = {'plugins': []}
    if manifest:
        pins = validate_versions(read_json(manifest), deployment=manifest.name == '.zellij-config-versions.json')
    active = set(document.locations)
    selected = []
    for pin in pins['plugins']:
        # A checkout uses pinned URLs. Setup rewrites the same pins to local paths.
        aliases = {'file:' + (file.parent / 'plugins' / pin['asset']).as_posix()}
        if 'source' not in pin:
            aliases.add(plugin_url(pin))
        if active & aliases:
            selected.append((pin, active & aliases))
    # A damaged checkout or stale deployment must not hand the stock
    # URL/path to Zellij's downloader without checking a trusted pin.
    matched = {url for _, aliases in selected for url in aliases}
    local = 'file:' + (file.parent / 'plugins/zjstatus.wasm').as_posix()
    for url in active - matched:
        if url == local or url.startswith('https://github.com/dj95/zjstatus/releases/download/'):
            raise ConfigError('Missing or mismatched zjstatus pin. Check the config and adjacent version inventory.')
    return pins, selected


def cached_plugin(file: Path, directory: Path, pin: dict, offline: bool, now: int) -> Path:
    """Reuse verified bytes, keeping offline fallbacks distinct from downloads."""
    destination = directory / (pin['sha256'] + '.wasm')
    fallback = directory / (pin['sha256'] + '.bundled.wasm')
    for cached in ([destination, fallback] if offline else [destination]):
        if cached.is_symlink():
            continue
        try:
            verified_file(cached, pin)
            return cached
        except (OSError, ConfigError):
            continue
    retry = directory / (pin['name'] + '-' + pin['sha256'] + '.retry.json')
    cooling = not offline and retry_later(retry, pin, now)
    bundled = file.parent / 'plugins' / pin['asset']
    try:
        data, origin = acquire(pin, bundled, offline=offline or cooling)
    except ConfigError:
        if not cooling:
            raise
        # A damaged backup must not prevent retrying an available network.
        data, origin = acquire(pin, bundled)
    if origin == 'download':
        atomic_write(destination, data)
        retry.unlink(missing_ok=True)
        return destination
    store_if_changed(fallback, data)
    if not offline and not cooling:
        atomic_write(retry, json_bytes({'url': plugin_url(pin), 'until': now + RETRY_SECONDS}))
    print(f'zj: {pin["name"]}: using verified bundled fallback', flush=True)
    return fallback


def prepare(file: Path, arguments: list[str], state: Path, *, offline=False, now=None,
            update_urls: list[str] | None = None) -> list[str]:
    """Return startup argv for a verified config generation, preserving source bytes.

    Only aliases matching adjacent pin metadata get managed plugin fallback.
    Preferences can apply without a manifest. No real Zellij parsing happens
    here; the installer/checker provide that separate validation step.
    """
    from .preferences import render_document, settings_bytes, settings_snapshot
    now = int(time.time()) if now is None else now
    file = file.resolve()
    settings, original_settings = settings_snapshot(file.parent)
    document = ConfigDocument(file.read_text(encoding='utf-8'))
    native = compact_layout(document, arguments, file, settings)
    if native and settings is None:
        # Preserve config-relative resources even for an explicit -c FILE.
        return arguments_for_config(arguments, file, file)
    if native:
        manifest, pins, selected = None, None, []
    else:
        manifest = plugin_manifest(file)
        pins, selected = managed_plugins(file, document, manifest)
        if update_urls is not None:
            mapping = {alias: plugin_url(pin) for pin, aliases in selected if 'source' not in pin for alias in aliases}
            update_urls.extend(sorted({mapping.get(url, url) for url in document.locations}))
        if not selected and settings is None:
            return arguments
    if settings is not None and settings['git_status'] and not shutil.which('git'):
        print('zj: Git status disabled for this launch: git is not on PATH.', flush=True)
        settings = {**settings, 'git_status': False}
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
        for pin, aliases in selected:
            chosen = cached_plugin(file, directory, pin, offline or 'source' in pin, now)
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
                or (not native and plugin_manifest(file) != manifest)
                or (pins is not None and manifest is not None and read_json(manifest) != pins)
                or settings_bytes(file.parent) != original_settings):
            raise ConfigError('Config or pins changed during plugin preparation; rerun zj')
        # Keep generations immutable: another launch must not switch the active
        # session's plugin selection or replace the config it watches.
        generation = hashlib.sha256(rendered).hexdigest()
        output = directory / (generation + '.kdl')
        store_if_changed(output, rendered)
    return arguments_for_config(arguments, file, output)
