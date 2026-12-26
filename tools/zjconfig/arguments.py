"""Identify root options in the pinned Zellij CLI without parsing subcommands.

Attach owns its own -c/--create flag. Stop at the first command or --, and
consume option values as single arguments. Review this table on Zellij upgrades.
"""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
import os
from pathlib import Path
import re

from .common import ConfigError, default_directory


VALUE_OPTIONS = {'--config', '-c', '--config-dir', '--session', '-s', '--layout', '-l',
                 '--new-session-with-layout', '-n', '--data-dir', '--max-panes', '--layout-string'}


def config_file(arguments: list[str]) -> Path:
    """Select config text independently from the layouts/themes resource directory."""
    selected, directory = None, None
    for option in global_options(arguments):
        if option.name == '--config-dir':
            directory = option.value
        elif option.name in ['--config', '-c']:
            selected = option.value
    # --config is a file selector; config-dir supplies layouts/themes, rather
    # than overriding an explicit file supplied through the environment.
    selected = selected or os.environ.get('ZELLIJ_CONFIG_FILE')
    return (Path(selected).expanduser() if selected else
            Path(directory).expanduser() / 'config.kdl' if directory else
            default_directory() / 'config.kdl').resolve()


@dataclass(frozen=True)
class GlobalOption:
    """One root option and its half-open [start, stop) slice of the original argv."""
    name: str
    value: str | None
    start: int
    stop: int
    # Flags preceding a config selector in a short cluster, e.g. -dcFILE.
    retained: str = ''


def global_options(arguments: list[str]) -> Iterator[GlobalOption]:
    index = 0
    while index < len(arguments):
        item = arguments[index]
        if item in ['--', '-'] or not item.startswith('-'):
            return
        start = index
        index += 1
        if item.startswith('--'):
            name, separator, value = item.partition('=')
            if name in VALUE_OPTIONS:
                if not separator:
                    if index >= len(arguments):
                        raise ConfigError(f'Missing value for {name}')
                    value = arguments[index]
                    index += 1
                yield GlobalOption(name, value, start, index)
            else:
                yield GlobalOption(item, None, start, index)
            continue
        # A short option with a value consumes the rest of its cluster (e.g. -dcFILE).
        # The offsets still cover the whole argv element so the launcher can rebuild it.
        for position, flag in enumerate(item[1:], 1):
            name = '-' + flag
            if name in VALUE_OPTIONS:
                value = item[position + 1:]
                if value:
                    value = value.removeprefix('=')
                else:
                    if index >= len(arguments):
                        raise ConfigError(f'Missing value for {name}')
                    value = arguments[index]
                    index += 1
                retained = item[:position] if position > 1 else ''
                yield GlobalOption(name, value, start, index, retained)
                break
            if flag not in 'dhV':
                # Let Zellij diagnose unknown options; never guess their arity.
                yield GlobalOption(item, None, start, index)
                break
            yield GlobalOption(name, None, start, index)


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
