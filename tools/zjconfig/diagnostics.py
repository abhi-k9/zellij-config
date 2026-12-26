"""Read-only launcher inspection. Never acquire plugins or publish runtime state."""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from difflib import get_close_matches
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from .arguments import config_file
from .common import ConfigError, default_directory, state_directory, zellij_executable
from .kdl import ConfigDocument, parse
from .plugin_files import verified_file
from .preferences import read_settings, render_document
from .runtime import (
    compact_layout, existing_snapshot, layout_generation, layout_source, managed_plugins, plugin_manifest,
    resource_directory, runtime_directory, selected_layout, verified_cache,
)
from .updates import automatic_updates


DESCRIPTIONS = {
    'default': 'Two tabs (main and shell), compact bar',
    'minimal': 'One shell, compact bar',
    'dev': 'Code, Git and logs tabs, compact bar',
    'zjstatus': 'Two tabs with the optional numbered status bar',
}


@dataclass
class Report:
    """Keep JSON and terminal output on the same decision path."""
    checks: list[dict[str, str]] = field(default_factory=list)

    def add(self, name, value, level='info'):
        self.checks.append(dict(name=name, value=str(value), level=level))

    def finish(self, as_json):
        ok = all(check['level'] != 'fail' for check in self.checks)
        if as_json:
            print(json.dumps(dict(ok=ok, checks=self.checks)))
        else:
            for check in self.checks:
                # Paths and errors can include control characters on Unix.
                line = f'[{check["level"].upper()}] {check["name"]}: {check["value"]}'
                print(''.join(c if c.isprintable() else '?' for c in line))
        return int(not ok)


def other_executables(selected: Path):
    """Look in PATH without running any alternative or counting symlink aliases."""
    seen = {selected.resolve()}
    name = 'zellij.exe' if os.name == 'nt' else 'zellij'
    for directory in os.get_exec_path():
        path = Path(directory) / name
        if path.is_file() and os.access(path, os.X_OK) and path.resolve() not in seen:
            seen.add(path.resolve())
            yield str(path.absolute())


def check_binary(report: Report) -> Path | None:
    try:
        binary = Path(zellij_executable()).absolute()
        result = subprocess.run([str(binary), '--version'], capture_output=True, encoding='utf-8',
                                errors='replace', timeout=5, check=True)
        version = result.stdout.strip()
        match = re.fullmatch(r'zellij (\d+)\.(\d+)\.(\d+)(?:[-+][\w.+-]+)?', version)
        if not match:
            raise ConfigError(f'{binary} did not report a Zellij version')
        report.add('Zellij executable', binary, 'ok')
        report.add('Version', version)
        if tuple(map(int, match.groups())) < (0, 46, 0):
            report.add('Compatibility', 'Upgrade to Zellij 0.46 or newer for native quit confirmation.', 'warn')
        for path in other_executables(binary):
            report.add('Other Zellij on PATH', path, 'warn')
        return binary
    except (ConfigError, OSError, subprocess.SubprocessError) as error:
        locate = 'where.exe zellij' if os.name == 'nt' else 'command -v zellij'
        report.add('Zellij executable', f'{error}. Check {locate} and ZJ_ZELLIJ_BIN.', 'fail')
        return None


def local_layouts(source: Path) -> list[str]:
    return sorted(p.stem for p in source.glob('*.kdl') if not p.name.endswith('.swap.kdl') and p.is_file())


def check_layout(binary: Path, file: Path, resources: Path, source: Path, name: str):
    """Delegate built-in names, explicit paths and swap parsing to Zellij itself."""
    if '://' in name:
        raise ConfigError('Doctor checks local layouts only. Supply a local name or file.')
    result = subprocess.run([str(binary), '--config', str(file), '--config-dir', str(resources),
                             '-n', name, 'setup', '--check'], capture_output=True, timeout=15)
    if result.returncode:
        similar = get_close_matches(name, local_layouts(source), n=1)
        hint = f' Did you mean {similar[0]}?' if similar and similar[0] != name else ''
        # Native diagnostics can contain KDL source lines, ANSI codes and private settings.
        raise ConfigError(f'Zellij rejected the source config or layout {name}.{hint} '
                          'Check zj layouts or run zellij setup --check for details.')


def helper_details(report: Report, file: Path, cache: Path, verbose: bool):
    helper = Path(__file__).resolve().parents[1]
    checkout = file.parent / 'tools'
    wrapper = helper.parent if helper.name == '.zellij-config' else helper.parent / 'launcher'
    if os.name == 'nt' and (wrapper / 'zj.ps1').is_file():
        report.add('PowerShell', 'An older zj.ps1 can shadow zj.cmd. Check Get-Command zj -All.', 'warn')
    if helper.name == '.zellij-config' and (checkout / 'manage.py').is_file():
        # A copied helper can lag behind a Git update without any change to the pins.
        for src in [checkout / 'manage.py', *(checkout / 'zjconfig').glob('*.py')]:
            installed = helper / src.relative_to(checkout)
            if not installed.is_file() or installed.read_bytes() != src.read_bytes():
                report.add('Launcher', 'Copied helper differs from checkout. Refresh it or run the checkout launcher directly.', 'warn')
                break
    if verbose:
        report.add('Launcher helper', helper / 'manage.py')
        report.add('Python executable', sys.executable)
        if cache.is_dir() and not cache.is_symlink():
            # Old snapshots may still be referenced by live or resurrectable sessions.
            for label, pattern in [('Config snapshots', '*.kdl'), ('Layout sets', 'layouts-*'),
                                   ('Plugin files', '*.wasm'), ('Legacy retry records', '*.retry.json')]:
                report.add(label, sum(1 for _ in cache.glob(pattern)))


def check_plugins(report, selected, file, cache, offline):
    for pin, _ in selected:
        try:
            if verified_cache(cache, pin):
                origin = 'cache'
            else:
                verified_file(file.parent / 'plugins' / pin['asset'], pin)
                origin = 'bundle'
            report.add(pin['name'], f'verified {origin}', 'ok')
        except (OSError, ConfigError) as error:
            if offline or 'source' in pin:
                raise ConfigError(f'Restore {pin["asset"]} for offline use: {error}') from error
            report.add('Restore ' + pin['asset'], 'Online recovery needed on next launch.', 'warn')


def configuration(report, document, settings, name, source):
    """Show only useful startup settings. Never print raw KDL, env or plugin commands."""
    nodes = parse(render_document(document, settings)) if settings else document.roots
    report.add('Profile', settings['profile'] if settings else 'source KDL')
    report.add('Selected layout', name)
    report.add('Layout source directory', source)
    for node in nodes:
        if node.name in {'theme', 'pane_frames', 'default_mode', 'on_quit', 'attach_to_session',
                         'session_serialization', 'simplified_ui'} and node.arguments:
            report.add(node.name, node.arguments[0])
    # Read the effective KDL rather than assuming either lock preset.
    for root in nodes:
        if root.name != 'keybinds':
            continue
        for group in root.children:
            if group.name == 'locked':
                for binding in group.children:
                    if binding.name == 'bind' and any(action.name == 'SwitchToMode' and action.arguments == ['Normal']
                                                      for action in binding.children):
                        report.add('Unlock key', ' or '.join(k.replace(' ', '+') for k in binding.arguments))
    if settings:
        report.add('Bar timezone', settings['timezone'])
        report.add('Git widget requested', settings['git_status'])


def inspect(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='zj ' + command, allow_abbrev=False,
                                     description='Inspect startup settings without launching a session.')
    parser.add_argument('-c', '--config')
    parser.add_argument('--config-dir')
    parser.add_argument('--json', action='store_true', help='Print a machine-readable report')
    if command == 'doctor':
        parser.add_argument('-n', '--new-session-with-layout', metavar='LAYOUT',
                            help='Check a one-off layout without changing the default')
        parser.add_argument('--verbose', action='store_true', help='Include helper paths and cache counts')
    options = parser.parse_args(arguments)
    report = Report()
    offline = bool(os.environ.get('ZJ_OFFLINE'))
    if command == 'doctor':
        report.add('Python', sys.version.split()[0], 'ok')
        binary = check_binary(report)
        report.add('Offline', 'on' if offline else 'off')
        report.add('Automatic plugin checks', 'enabled when applicable' if automatic_updates() else 'off')
    try:
        file = config_file(arguments)
        report.add('Source config', file)
        document = ConfigDocument(file.read_text(encoding='utf-8'))
        settings = read_settings(file.parent)
        name = selected_layout(document.roots, arguments, settings)
        resource_file = file
        native = compact_layout(document, arguments, file, settings)
        selected = []
        if not native:
            _, selected = managed_plugins(file, document, plugin_manifest(file))
            if not selected and not settings:
                # Unmanaged passthrough leaves resource discovery to Zellij.
                resource_file = default_directory().resolve() / 'config.kdl'
        source = layout_source(document.roots, arguments, resource_file)
        if command == 'layouts':
            report.add('Layout source directory', source)
            report.add('Selected layout', name)
            for layout in local_layouts(source):
                report.add(layout, DESCRIPTIONS.get(layout, 'Local layout'))
        elif command == 'config':
            configuration(report, document, settings, name, source)
        else:
            state = state_directory()
            cache = runtime_directory(file, state)
            report.add('Layout source directory', source)
            report.add('Selected layout', name)
            report.add('Launcher plugin cache', cache)
            if binary:
                check_layout(binary, file, resource_directory(arguments, resource_file), source, name)
                report.add('Native parser', 'Source config and selected layout accepted', 'ok')
            if settings or selected:
                for path in (state, cache):
                    if path.is_symlink() or (path.exists() and not path.is_dir()):
                        raise ConfigError(f'Unsafe runtime path {path}. Check ZJ_STATE_DIR.')
            helper_details(report, file, cache, options.verbose)
            if native:
                report.add('Status bar', 'Built-in compact bar. No external plugin needed.', 'ok')
            elif name in ('default', 'minimal', 'dev') and selected:
                report.add('Layout', 'Expected compact layout or swap changed or missing. Check the layout pair.', 'warn')
            check_plugins(report, selected, file, cache, offline)
            layouts = source
            if settings:
                if settings['git_status'] and not shutil.which('git'):
                    report.add('Git', 'Missing from PATH. Optional branch display disabled.', 'warn')
                    settings = {**settings, 'git_status': False}
                layouts, rendered = layout_generation(source, cache, settings)
                if existing_snapshot(layouts, rendered):
                    report.add('Layout snapshot', 'Matches the rendered files', 'ok')
                render_document(document, settings, layout_dir=layouts)
            report.add('Effective layout directory', layouts)
    except (ConfigError, OSError, ValueError, subprocess.SubprocessError) as error:
        report.add('Configuration', error, 'fail')
    return report.finish(options.json)
