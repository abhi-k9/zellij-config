"""Shared CLI for source management, local preferences and launcher state.

Source upgrades and deployment require explicit commands. Launching also writes
private cache/snapshot state and may schedule a release-notice worker.
"""
from __future__ import annotations

import json
from pathlib import Path
import signal
import subprocess
import sys

from .common import ConfigError, FileLock, atomic_write, configuration_lock, default_directory, json_bytes


def root_directory(*, restore=False) -> Path:
    """Resolve tools/zjconfig or .zellij-config/zjconfig without searching ancestors."""
    helper = Path(__file__).resolve().parent.parent
    root = helper.parent if helper.name == 'tools' else helper
    if not restore and not (root / 'versions.json').is_file():
        raise ConfigError('Cannot find versions.json alongside the helper package')
    return root


def require_repository(root: Path, command: str, *, restore=False) -> None:
    """Installed launch helpers carry pins, but no editable source inventory."""
    # Recovery uses the snapshot's ledger even if the checkout's inventory is damaged.
    required = ['tools/manage.py']
    if not restore:
        required.extend(['config.kdl', 'setup.sh', 'plugins.sha256'])
    if not all((root / name).is_file() for name in required):
        raise ConfigError(f'{command} requires the full zellij-config source checkout; '
                          'run tools/manage.py from that checkout. Installed helpers do not include repository sources.')


def assignments(values: list[str]) -> dict[str, str]:
    result = {}
    for value in values:
        key, separator, item = value.partition('=')
        if not separator or not key or not item or key in result:
            raise ConfigError('Expected distinct NAME=VALUE assignments')
        result[key] = item
    return result


def configure(options) -> int:
    """Persist only user-owned preferences; zj renders the managed KDL later."""
    from .kdl import parse, quote
    from .preferences import LOCAL_FILE, MAX_LOCAL_BYTES, read_settings, render_config, settings_snapshot, validate_settings
    from .runtime import layout_source, rendered_layouts
    directory = (options.config_dir or default_directory()).expanduser().resolve()
    quote(str(directory))
    config = directory / 'config.kdl'
    if not config.is_file():
        raise ConfigError(f'No config.kdl in {directory}; select an existing config with --config-dir')
    file = directory / LOCAL_FILE
    if file.is_symlink():
        raise ConfigError(f'Refusing a local preferences symlink: {file}')
    keys = ['profile', 'timezone', 'git_status', 'session_name', 'attach_to_session',
            'rust_backtrace', 'lock_key', 'layout', 'theme', 'pane_frames']
    updates = {key: getattr(options, key) for key in keys if getattr(options, key) is not None}
    for key in ['git_status', 'attach_to_session', 'rust_backtrace', 'pane_frames']:
        if key in updates:
            updates[key] = updates[key] == 'on'
    if options.project_sessions:
        if options.session_name is not None or options.attach_to_session is not None:
            raise ConfigError('--project-sessions cannot be combined with --session-name or --attach-to-session')
        updates.update(session_name=None, attach_to_session=False)
    if options.reset and updates:
        raise ConfigError('--reset cannot be combined with preference changes')

    def candidate():
        # Merge the same bytes that passed duplicate-key, symlink and size checks.
        _, contents = settings_snapshot(directory)
        raw = json.loads(contents) if contents is not None else {'schema': 1}
        raw.pop('quit_confirmation', None)
        raw.update(updates)
        effective = validate_settings(raw)
        if len(json_bytes(raw)) > MAX_LOCAL_BYTES:
            raise ConfigError('Local preferences exceed the 64 KiB limit')
        # Render and check helper-level syntax without Zellij or network access.
        # This does not validate theme availability, Zellij option semantics or
        # the interactive behavior of commands in a selected layout.
        roots = parse(render_config(config.read_text(encoding='utf-8'), effective))
        source = layout_source(roots, directory)
        for layout in rendered_layouts(source, effective).values():
            parse(layout)
        return raw

    if options.reset:
        if options.dry_run:
            print(f'Would remove {file}; no files changed.')
        else:
            with configuration_lock(directory), FileLock(directory / '.zj-preferences.lock'):
                if file.is_symlink():
                    raise ConfigError(f'Refusing a local preferences symlink: {file}')
                file.unlink(missing_ok=True)
            print(f'Removed local preferences from {directory}; new zj sessions use the source defaults.')
        return 0
    if not updates:
        print(json_bytes(read_settings(directory) or validate_settings({'schema': 1})).decode(), end='')
        return 0
    if options.dry_run:
        raw = candidate()
        print(f'Would write {file}:')
        print(json_bytes(raw).decode(), end='')
        print('No files, locks or downloads created.')
        return 0
    # Setup can replace the entire directory. Hold its outer lock while reading
    # the latest overrides, validating the merged result and publishing the file.
    with configuration_lock(directory), FileLock(directory / '.zj-preferences.lock'):
        if file.is_symlink():
            raise ConfigError(f'Refusing a local preferences symlink: {file}')
        raw = candidate()
        atomic_write(file, json_bytes(raw))
    print(f'Saved {file}; restart the session through zj to apply preferences.')
    return 0


def parse_options(argv):
    import argparse

    parser = argparse.ArgumentParser(
        description='Install, verify and explicitly update this Zellij configuration.',
        epilog='Installed launcher helpers support launch and configure; other commands require the full source checkout.')
    commands = parser.add_subparsers(dest='command', required=True)
    start = commands.add_parser('launch')
    start.add_argument('--argv64', help=argparse.SUPPRESS)
    start.add_argument('--update-worker', type=Path, help=argparse.SUPPRESS)
    start.add_argument('arguments', nargs=argparse.REMAINDER)
    if argv[:1] == ['launch']:
        # Encoded PowerShell arguments and internal workers only need this parser.
        return parser.parse_args(argv)

    from .layouts import LAYOUTS
    setup = commands.add_parser('install')
    setup.add_argument('--offline', action='store_true', help='Use the verified local zjstatus copy without downloads')
    setup.add_argument('--restore', action='store_true', help='Restore the latest validated snapshot')
    setup.add_argument('--dry-run', action='store_true', help='Print the plan; create no files or downloads')
    setup.add_argument('--config-dir', type=Path)
    setup.add_argument('--bin-dir', type=Path)
    setup.add_argument('--no-launcher', action='store_true')
    setup.add_argument('--launcher-only', action='store_true', help='Install only zj helpers; leave configuration untouched')
    commands.add_parser('shortcuts', help='Refresh the generated shortcut tables in both guides')
    verify = commands.add_parser('check')
    verify.add_argument('--static', action='store_true')
    preferences = commands.add_parser('configure', help='Save local preferences without editing tracked KDL')
    preferences.add_argument('--config-dir', type=Path)
    preferences.add_argument('--profile', choices=['portable', 'classic'])
    preferences.add_argument('--timezone')
    preferences.add_argument('--git-status', choices=['on', 'off'], help='Show the startup directory Git branch in zjstatus')
    preferences.add_argument('--session-name')
    preferences.add_argument('--attach-to-session', choices=['on', 'off'])
    preferences.add_argument('--project-sessions', action='store_true')
    preferences.add_argument('--rust-backtrace', choices=['on', 'off'])
    preferences.add_argument('--lock-key', choices=['Ctrl g', 'F12'])
    preferences.add_argument('--layout', choices=LAYOUTS,
                             help='Use the compact bar unless the optional zjstatus layout is selected')
    preferences.add_argument('--theme')
    preferences.add_argument('--pane-frames', choices=['on', 'off'])
    preferences.add_argument('--reset', action='store_true')
    preferences.add_argument('--dry-run', action='store_true', help='Preview changes without writing preferences')
    versions = commands.add_parser('versions').add_subparsers(dest='version_command', required=True)
    versions.add_parser('check')
    update = versions.add_parser('update')
    update.add_argument('--all', action='store_true')
    update.add_argument('--plugin', action='append', default=[], metavar='NAME=TAG')
    update.add_argument('--zellij', metavar='TAG')
    update.add_argument('--sha256', action='append', default=[], metavar='NAME=HEX')
    binary = commands.add_parser('install-zellij')
    binary.add_argument('--bin-dir', type=Path, required=True)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)

    def interrupted(_signum, _frame):
        raise KeyboardInterrupt('Interrupted')

    signal.signal(signal.SIGTERM, interrupted)
    try:
        # The shell wrappers have already isolated native arguments. Consume
        # exactly their separator, preserving even a second, user-supplied --.
        if argv[:2] == ['launch', '--']:
            from .launcher import launch
            return launch(argv[2:])
        options = parse_options(argv)
        restore = options.command == 'install' and options.restore
        if options.command not in ['launch', 'configure']:
            root = root_directory(restore=restore)
            require_repository(root, options.command, restore=restore)
        if options.command == 'install':
            from .install import default_binary_directory, install, install_launcher
            if options.launcher_only:
                if options.restore or options.no_launcher or options.config_dir is not None:
                    raise ConfigError('--launcher-only cannot be combined with --restore, --no-launcher or --config-dir')
                directory = (options.bin_dir or default_binary_directory()).expanduser().resolve()
                if options.dry_run:
                    print(f'Would install launcher helpers in {directory}')
                    print('No files, locks, backups or downloads created.')
                else:
                    install_launcher(root, directory)
                return 0
            if options.offline and options.restore:
                raise ConfigError('--restore and --offline cannot be combined')
            install(root, target=options.config_dir, offline=options.offline,
                    restore=options.restore, dry_run=options.dry_run,
                    bin_dir=options.bin_dir, no_launcher=options.no_launcher)
        elif options.command == 'configure':
            return configure(options)
        elif options.command == 'shortcuts':
            from .shortcuts import guides
            guides(root, write=True)
        elif options.command == 'check':
            from .check import check
            check(root, options.static)
        elif options.command == 'launch':
            if options.update_worker:
                from .common import automatic_updates
                if not automatic_updates():
                    return 0
                from .updates import cached_scan, locations
                file = options.update_worker.resolve()
                cached_scan(file, locations(file))
                return 0
            from .launcher import launch
            arguments = options.arguments
            if options.argv64 is not None:
                import base64
                if len(options.argv64) > 8 * 1024 * 1024:
                    raise ConfigError('Encoded argument list exceeds the helper limit')
                arguments = json.loads(base64.b64decode(options.argv64, validate=True))
                if not isinstance(arguments, list) or not all(isinstance(item, str) for item in arguments):
                    raise ConfigError('Invalid encoded launcher arguments')
            return launch(arguments)
        elif options.command == 'versions':
            from .versions import check_versions, update
            if options.version_command == 'check':
                return check_versions(root)
            update(root, assignments(options.plugin), options.zellij, options.all, assignments(options.sha256))
        elif options.command == 'install-zellij':
            from .versions import install_zellij
            install_zellij(root, options.bin_dir)
    except KeyboardInterrupt:
        print('Interrupted; owned staging resources were cleaned up. Rerun setup to recover an interrupted publication.', file=sys.stderr)
        return 130
    except (ConfigError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    return 0
