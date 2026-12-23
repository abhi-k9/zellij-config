"""Staged installs and reversible directory publication on Unix and Windows."""
from __future__ import annotations

from datetime import datetime
import hashlib
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import time

from .common import (
    ConfigError, FileLock, atomic_write, configuration_lock, default_directory, deployment_ledger, json_bytes,
    load_versions, plugin_url, private_tempdir, read_json, sha256, validate_versions, zellij_executable,
)
from .kdl import ConfigDocument, quote
from .plugin_files import acquire, distribution_notices, verified_file


def remove(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def validate(directory: Path, zellij: str) -> None:
    """Check shipped files and effective preferences without baking local values."""
    validate_kdl(directory, zellij)
    from .preferences import read_settings, render_directory
    settings = read_settings(directory)
    if settings is not None:
        with tempfile.TemporaryDirectory(prefix='zj-preferences-') as temporary:
            staged = Path(temporary)
            shutil.copy2(directory / 'config.kdl', staged / 'config.kdl')
            for name in ['layouts', 'themes']:
                if (directory / name).is_dir():
                    shutil.copytree(directory / name, staged / name)
            render_directory(staged, settings)
            validate_kdl(staged, zellij)


def validate_kdl(directory: Path, zellij: str) -> None:
    """Run Zellij's parser for config and named layouts with adjacent swap files.

    This checks configuration syntax, not executable availability, plugin
    permissions, terminal rendering or application/session recovery.
    """
    for layout in [None, *sorted((directory / 'layouts').glob('*.kdl'))]:
        if layout and layout.name.endswith('.swap.kdl'):
            continue
        args = [zellij, '--config', str(directory / 'config.kdl'), '--config-dir', str(directory)]
        if layout:
            args.extend(['--layout', str(layout)])
        # Zellij emits UTF-8 even when Python's Windows/Unix locale is different.
        result = subprocess.run(args + ['setup', '--check'], encoding='utf-8', errors='replace',
                                capture_output=True, timeout=30)
        if result.returncode:
            raise ConfigError(f'Zellij rejected {layout or directory / "config.kdl"}:\n{result.stdout}{result.stderr}')


def copy_private_tree(source: Path, stage: Path) -> None:
    """Copy entries without letting copytree apply source permissions to the private root."""
    for entry in source.iterdir():
        dest = stage / entry.name
        if entry.is_symlink():
            dest.symlink_to(os.readlink(entry), target_is_directory=entry.is_dir())
        elif entry.is_dir():
            shutil.copytree(entry, dest, symlinks=True)
        else:
            shutil.copy2(entry, dest)


def materialize(directory: Path) -> None:
    """Copy a managed directory link's contents, without following nested links."""
    if directory.is_symlink():
        if not directory.is_dir():
            raise ConfigError(f'Managed directory link has no readable target: {directory}')
        staged = private_tempdir(directory.parent, directory.name + '.materialized-')
        shutil.copytree(directory.resolve(), staged, symlinks=True, dirs_exist_ok=True)
        directory.unlink()
        os.replace(staged, directory)
    elif directory.exists() and not directory.is_dir():
        raise ConfigError(f'Expected a directory: {directory}')
    else:
        directory.mkdir(exist_ok=True)


def snapshots(target: Path) -> list[tuple[int, int, Path, Path]]:
    """Order restorable backups by time. Each record carries the backup and its config tree."""
    found = []
    # iterdir avoids treating brackets or other legal path characters as globs.
    for entry in target.parent.iterdir():
        if not entry.name.startswith(target.name + '.backup-') or entry.is_symlink() or not entry.is_dir():
            continue
        legacy = re.fullmatch(re.escape(target.name) + r'\.backup-(\d{8}-\d{6})(?:-(\d+))?', entry.name)
        if legacy and (entry / 'config.kdl').is_file():
            stamp = int(datetime.strptime(legacy[1], '%Y%m%d-%H%M%S').timestamp()) * 10**9
            found.append((stamp, int(legacy[2] or 0), entry, entry))
            continue
        metadata = entry / 'snapshot.json'
        if metadata.is_symlink():
            raise ConfigError(f'Invalid snapshot metadata: {metadata}')
        if metadata.is_file():
            try:
                data = read_json(metadata)
            except ValueError as error:
                raise ConfigError(f'Invalid snapshot metadata: {metadata}: {error}') from error
            if (not isinstance(data, dict) or data.get('format') != 'zjconfig-backup-v1'
                    or type(data.get('created_ns')) is not int or data['created_ns'] < 0
                    or type(data.get('has_tree')) is not bool):
                raise ConfigError(f'Invalid snapshot metadata: {metadata}')
            tree = entry / 'tree'
            if tree.is_symlink():
                raise ConfigError(f'Invalid snapshot tree: {entry}')
            if not data['has_tree']:
                if tree.exists():
                    raise ConfigError(f'Invalid snapshot tree: {entry}')
                continue
            if not tree.is_dir():
                raise ConfigError(f'Invalid snapshot tree: {entry}')
            found.append((data['created_ns'], 0, entry, tree))
    return sorted(found, key=lambda item: (item[0], item[1], str(item[2])))


def recover(target: Path) -> None:
    journal = target.parent / ('.' + target.name + '.zj-journal.json')
    if journal.is_symlink():
        raise ConfigError(f'Unsafe recovery journal: {journal}')
    if not journal.exists():
        return
    try:
        data = read_json(journal)
    except ValueError as error:
        raise ConfigError(f'Review the recovery journal manually: {journal}: {error}') from error
    if (not isinstance(data, dict) or type(data.get('fresh')) is not bool
            or not all(isinstance(data.get(key), str) and data[key] for key in ['target', 'stage', 'backup'])):
        raise ConfigError(f'Review the recovery journal manually: {journal}')
    stage, backup = Path(data['stage']), Path(data['backup'])
    if (data.get('target') != str(target) or stage.parent != target.parent or backup.parent != target.parent
            or not stage.name.startswith(target.name + '.stage-')
            or not backup.name.startswith(target.name + '.backup-')
            or any(path.is_symlink() or (path.exists() and not path.is_dir())
                   for path in [stage, backup, backup / 'tree'])):
        raise ConfigError(f'Review the recovery journal manually: {journal}')
    # With the journal present, a missing target means the second rename in
    # publish() has yet to take effect. Put the saved tree back before cleanup.
    if not target.exists() and (backup / 'tree').is_dir():
        os.replace(backup / 'tree', target)
        print(f'Recovered the previous config after an interrupted publication: {target}')
    if not target.exists() and not data.get('fresh'):
        raise ConfigError(f'Recovery needs manual attention: {backup}')
    remove(stage)
    if backup.exists() and not (backup / 'tree').exists():
        remove(backup)
    journal.unlink()


def publish(target: Path, stage: Path) -> Path | None:
    """Rollback on exceptions/signals; retain a private snapshot of the old tree.

    There is a short directory-name gap between the two renames. A recovery
    journal allows the next invocation to recover a process killed in that gap.
    This is not an atomic exchange or a power-loss durability guarantee.
    """
    previous = snapshots(target)
    created = max(time.time_ns(), previous[-1][0] + 1 if previous else 0)
    backup = private_tempdir(target.parent, target.name + '.backup-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-')
    journal = target.parent / ('.' + target.name + '.zj-journal.json')
    fresh = not target.exists()
    try:
        atomic_write(backup / 'snapshot.json', json_bytes({'format': 'zjconfig-backup-v1', 'created_ns': created, 'has_tree': not fresh}))
        atomic_write(journal, json_bytes({'target': str(target), 'stage': str(stage), 'backup': str(backup), 'fresh': fresh}))
        if not fresh:
            os.replace(target, backup / 'tree')
        os.replace(stage, target)
    except BaseException:
        if not target.exists() and (backup / 'tree').is_dir():
            os.replace(backup / 'tree', target)
        if target.exists() or fresh:
            journal.unlink(missing_ok=True)
            # A signal can arrive after the final rename has succeeded. The
            # new tree is then active; retain the old tree as a valid snapshot.
            if not (backup / 'tree').exists():
                remove(backup)
        raise
    try:
        journal.unlink()
    except OSError as error:
        print(f'Publication completed; journal cleanup will be retried next time: {error}')
    if fresh:
        try:
            remove(backup)
        except OSError as error:
            print(f'Publication completed; empty snapshot cleanup needs attention: {backup}: {error}')
        return None
    return backup


def default_binary_directory() -> Path:
    return (Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData/Local') / 'Programs/zellij-config/bin'
            if os.name == 'nt' else Path.home() / '.local/bin')


LAUNCHERS = ('zj', 'zj.cmd', 'zj-pwsh.ps1')
# All published launcher/zj.ps1 revisions. A header alone cannot distinguish
# an unmodified copy from a user's edited PowerShell script.
LEGACY_PS1_HASHES = {
    '2d9b24d6564a20b57582afa10456fd86a741234714a5bb064855127c907013f5',
    '2c012e1f0106e9f4a4eb5c2a9478f0ed94c007aabee70e72a5535eb62ab5b44a',
    '0f7253e067e5a647a486081fcd50fb102008ff7de875c45998945e4e7833d717',
    '41787fac656010e3877a7ac84e4ec31b2672915ef64e1ddc28e6f642340b6e9f',
}


def shipped_powershell_script(path: Path) -> bool:
    """Recognize old copies even when Git converted line endings on Windows."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 16384:
            return False
        content = path.read_bytes().replace(b'\r\n', b'\n')
    except OSError:
        return False
    return hashlib.sha256(content).hexdigest() in LEGACY_PS1_HASHES


def install_launcher(root: Path, binary_dir: Path, *, published_dir: Path | None = None) -> None:
    """Copy wrappers and their helper package, preserving unrelated launchers.

    The helper payload includes pins but not config/layout/plugin resources.
    A binary directory inside the config is populated in its staged tree.
    """
    published_dir = published_dir or binary_dir
    binary_dir.mkdir(parents=True, exist_ok=True)
    with FileLock(binary_dir / '.zj-helper.lock'):
        stage = private_tempdir(binary_dir, '.zj-helper-')
        helper = binary_dir / '.zellij-config'
        old = stage / 'old'
        retain_stage = False
        try:
            new = stage / 'new'
            new.mkdir()
            shutil.copy2(root / 'tools/manage.py', new / 'manage.py')
            shutil.copytree(root / 'tools/zjconfig', new / 'zjconfig', ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copy2(root / 'versions.json', new / 'versions.json')
            if helper.is_symlink():
                raise ConfigError(f'Refusing to replace helper symlink: {helper}')
            if helper.exists() and not all((helper / name).is_file() for name in
                                           ['manage.py', 'zjconfig/cli.py', 'versions.json']):
                raise ConfigError(f'Unrelated file or directory at the launcher helper path: {helper}')
            wrappers = []
            for name in LAUNCHERS:
                destination = binary_dir / name
                if destination.exists() or destination.is_symlink():
                    managed = False
                    if not destination.is_symlink() and destination.is_file():
                        try:
                            # Inspect only a wrapper's header. Existing binaries,
                            # unreadable files and directories remain untouched.
                            with destination.open('rb') as stream:
                                managed = b'zellij-config launcher' in stream.read(4096)
                        except OSError:
                            pass
                    if not managed:
                        print(f'Kept an existing unrelated launcher: {published_dir / name}')
                        continue
                    shutil.copy2(destination, stage / (name + '.previous'))
                atomic_write(stage / name, (root / 'launcher' / name).read_bytes(), 0o755)
                wrappers.append(destination)
            legacy = binary_dir / 'zj.ps1'
            retired = stage / 'zj.ps1'
            try:
                if helper.exists():
                    os.replace(helper, old)
                os.replace(new, helper)
                for destination in wrappers:
                    os.replace(stage / destination.name, destination)
                # PowerShell prefers zj.ps1 to zj.cmd. Retire it only once both
                # the default and the explicit PowerShell launcher are in place.
                if legacy.exists() or legacy.is_symlink():
                    if (binary_dir / 'zj.cmd' in wrappers and binary_dir / 'zj-pwsh.ps1' in wrappers
                            and shipped_powershell_script(legacy)):
                        os.replace(legacy, retired)
                    else:
                        print(f'Kept {published_dir / legacy.name}. It may shadow zj.cmd in PowerShell.')
            except BaseException:
                # A signal may arrive after a rename but before it returns.
                # Missing staged files identify completed replacements.
                try:
                    if retired.exists():
                        os.replace(retired, legacy)
                    for destination in reversed(wrappers):
                        if (stage / destination.name).exists():
                            continue
                        previous = stage / (destination.name + '.previous')
                        if previous.exists():
                            os.replace(previous, destination)
                        else:
                            destination.unlink(missing_ok=True)
                    if not new.exists():
                        os.replace(helper, new)
                    if old.exists():
                        os.replace(old, helper)
                except BaseException as error:
                    retain_stage = True
                    raise ConfigError(f'Launcher rollback needs manual recovery in {stage}: {error}') from error
                raise
        finally:
            if not retain_stage:
                remove(stage)
    if binary_dir == published_dir:
        print(f'Installed launcher helpers in {binary_dir}; add that directory to PATH if needed.')


def retire_plugins(stage: Path, target: Path, pins: dict) -> None:
    """Prune unchanged, ledger-owned files only in the private staging copy."""
    ledger = deployment_ledger(stage)
    directory = stage / 'plugins'
    if ledger is None or directory.is_symlink() or not directory.is_dir():
        return
    previous = validate_versions(read_json(ledger), deployment=True)
    retained = {pin['asset'].casefold() for pin in pins['plugins']}
    config = stage / 'config.kdl'
    if config.is_symlink() or not config.is_file():
        return
    try:
        aliases = ConfigDocument(config.read_text(encoding='utf-8')).locations
    except (ConfigError, UnicodeError):
        return  # No independent record of a managed path.
    for pin in previous['plugins']:
        asset = pin['asset']
        path = directory / asset
        if (asset.casefold() in retained or asset != pin['name'] + '.wasm'
                or 'file:' + (target / 'plugins' / asset).as_posix() not in aliases
                or path.is_symlink() or not path.is_file()):
            continue
        if sha256(path) == pin['sha256']:
            path.unlink()


def install(root: Path, *, target: Path | None = None, offline=False, restore=False,
            dry_run=False, bin_dir: Path | None = None, no_launcher=False) -> None:
    """Stage, validate and publish a separate config tree or restore a snapshot.

    Normal deployment preserves target-owned extras/preferences, replaces shipped
    names, and emits plugin paths for the physical destination. Launcher copies
    outside the config are installed separately before config publication.
    """
    source = root.resolve()
    requested = (target or default_directory()).expanduser()
    # resolve also normalizes trailing slashes and preserves a whole-directory
    # symlink by operating on its physical target, never on the link itself.
    target = requested.resolve()
    if target == Path(target.anchor) or target == source or target in source.parents or source in target.parents:
        raise ConfigError('The installation target must be outside the source tree and cannot be a filesystem root')
    quote(target.as_posix())  # reject unsupported control characters before mutation
    if target.exists() and not target.is_dir():
        raise ConfigError(f'Target is not a directory: {target}')
    if dry_run:
        print(f'Would {"restore the latest snapshot into" if restore else "stage, validate and install into"} {target}')
        print('No files, locks, backups or downloads created.')
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    handler = signal.getsignal(signal.SIGTERM)

    def interrupted(_signum, _frame):
        raise KeyboardInterrupt('Installation interrupted')

    signal.signal(signal.SIGTERM, interrupted)
    try:
        with configuration_lock(target):
            recover(target)
            zellij = zellij_executable(shutil.which)
            if not restore:
                pins = load_versions(root)
                document = ConfigDocument((source / 'config.kdl').read_text(encoding='utf-8'))
                if document.locations != sorted(plugin_url(pin) for pin in pins['plugins']):
                    raise ConfigError('Source config pins differ from versions.json; update the canonical inventory first')
                # Reject invalid target-owned preferences before acquiring any
                # plugins. The source checkout's machine settings are not copied.
                from .preferences import read_settings
                read_settings(target)
                notices = distribution_notices(root, pins)
            stage = private_tempdir(target.parent, target.name + '.stage-')
            try:
                if restore:
                    choices = snapshots(target)
                    logical = requested.absolute()
                    if logical != target:
                        choices.extend(snapshots(logical))
                        choices.sort(key=lambda item: (item[0], item[1], str(item[2])))
                    if not choices:
                        raise ConfigError(f'No snapshots found for {target}')
                    selected = choices[-1]
                    copy_private_tree(selected[3], stage)
                    ledger = deployment_ledger(stage)
                    if ledger is not None:
                        recorded = validate_versions(read_json(ledger), deployment=True)
                        for pin in recorded['plugins']:
                            path = stage / 'plugins' / pin['asset']
                            if path.parent.is_symlink() or path.is_symlink():
                                raise ConfigError(f'Unsafe snapshot plugin: {pin["asset"]}')
                            try:
                                verified_file(path, pin)
                            except (OSError, ConfigError) as error:
                                raise ConfigError(f'Snapshot plugin checksum mismatch: {pin["asset"]}') from error
                    print(f'Restoring snapshot: {selected[2]}')
                else:
                    if target.exists():
                        copy_private_tree(target, stage)
                        retire_plugins(stage, target, pins)
                    for directory in ['layouts', 'themes', 'plugins']:
                        materialize(stage / directory)
                    for directory in ['layouts', 'themes']:
                        for file in (source / directory).iterdir():
                            if file.is_file():
                                atomic_write(stage / directory / file.name, file.read_bytes())
                    # Files live in stage only until publication. Embed the final paths
                    # so Zellij can still open each plugin after the directory rename.
                    locations = {}
                    for plugin in pins['plugins']:
                        bundled = root / 'plugins' / plugin['asset']
                        output = stage / 'plugins' / plugin['asset']
                        data, origin = acquire(plugin, bundled, offline=offline)
                        atomic_write(output, data)
                        print(f'{plugin["name"]}: verified {origin}')
                        locations[plugin_url(plugin)] = 'file:' + (target / 'plugins' / plugin['asset']).as_posix()
                    # Deploy the same source text whose aliases were verified above.
                    text = document.replace_locations(locations)
                    atomic_write(stage / 'config.kdl', text.encode('utf-8'))
                    atomic_write(stage / '.zellij-config-versions.json', json_bytes(pins))
                    license_dir = stage / 'third-party-licenses'
                    materialize(license_dir)
                    for name, notice in notices.items():
                        atomic_write(license_dir / name, notice)
                validate(stage, zellij)
                if not restore and not no_launcher:
                    bin_dir = (bin_dir or default_binary_directory()).expanduser().resolve()
                    if bin_dir.is_relative_to(target):
                        install_launcher(root, stage / bin_dir.relative_to(target), published_dir=bin_dir)
                    else:
                        install_launcher(root, bin_dir)
                backup = publish(target, stage)
                if not restore and not no_launcher and bin_dir.is_relative_to(target):
                    print(f'Installed launcher helpers in {bin_dir}; add that directory to PATH if needed.')
                if backup:
                    print(f'Previous configuration saved privately in {backup / "tree"}')
                print(f'{"Restored" if restore else "Installed and verified"}: {requested}')
            finally:
                remove(stage)
    finally:
        signal.signal(signal.SIGTERM, handler)
