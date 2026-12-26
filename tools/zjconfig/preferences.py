"""Validated, optional local preferences for the checked-in portable config.

KDL does not interpolate arbitrary environment variables. Render only active
nodes, leaving documented examples and plugin pins untouched.
"""
from __future__ import annotations

import json
import stat
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .common import ConfigError
from .kdl import ConfigDocument, Edit, Node, apply_edits, parse, quote
from .layouts import LAYOUTS


LOCAL_FILE = '.zellij-config-local.json'
MAX_LOCAL_BYTES = 64 * 1024
PRESETS = {
    'portable': {
        'timezone': 'UTC', 'git_status': False, 'session_name': None,
        'attach_to_session': False, 'rust_backtrace': False, 'lock_key': 'F12',
        'layout': 'default', 'theme': 'catppuccin-mocha', 'pane_frames': True,
    },
    'classic': {
        'timezone': 'America/Denver', 'git_status': True, 'session_name': 'main',
        'attach_to_session': True, 'rust_backtrace': True, 'lock_key': 'F12',
        'layout': 'default', 'theme': 'catppuccin-mocha', 'pane_frames': True,
    },
}


def _string(value, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ConfigError(f'{name} must be a nonempty string without control characters')
    return value


def validate_settings(raw) -> dict:
    """Resolve a preset plus explicit overrides; reject unknown keys/coercions.

    Only a missing local file leaves source preferences untouched. Even a file
    containing just schema=1 actively selects all portable preset defaults.
    """
    if not isinstance(raw, dict):
        raise ConfigError('Local preferences must be a JSON object')
    # Ignore the retired schema-1 key on read. Only an explicit edit migrates the file.
    raw = raw.copy()
    raw.pop('quit_confirmation', None)
    allowed = {'schema', 'profile', *PRESETS['portable']}
    unknown = set(raw) - allowed
    if unknown:
        raise ConfigError('Unknown local preference: ' + ', '.join(sorted(map(str, unknown))))
    if type(raw.get('schema')) is not int or raw['schema'] != 1:
        raise ConfigError('Local preferences require "schema": 1')
    profile = raw.get('profile', 'portable')
    if not isinstance(profile, str) or profile not in PRESETS:
        raise ConfigError('profile must be portable or classic')
    result = {'schema': 1, 'profile': profile, **PRESETS[profile], **raw}
    for key in ['git_status', 'attach_to_session', 'rust_backtrace', 'pane_frames']:
        if type(result[key]) is not bool:
            raise ConfigError(f'{key} must be a boolean')
    if result['session_name'] is not None:
        _string(result['session_name'], 'session_name')
    if result['lock_key'] not in ['F12', 'Ctrl g']:
        raise ConfigError('lock_key must be F12 or Ctrl g')
    if not isinstance(result['layout'], str) or result['layout'] not in LAYOUTS:
        raise ConfigError('layout must be ' + ', '.join(LAYOUTS))
    _string(result['theme'], 'theme')
    timezone = _string(result['timezone'], 'timezone')
    # Both shipped presets are known IANA names. Native Windows may have no
    # zoneinfo database, so these must remain usable without a Python package.
    if timezone not in ['UTC', 'Etc/UTC', 'America/Denver']:
        try:
            ZoneInfo(timezone)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ConfigError(f'Unknown or unavailable IANA timezone {timezone!r}; '
                              'use UTC or install a system timezone database / Python tzdata') from error
    if 'pane_frames' not in raw and result['layout'] == 'zjstatus':
        result['pane_frames'] = False
    return result


def _unique_object(pairs):
    found = {}
    for name, value in pairs:
        if name in found:
            raise ConfigError(f'Duplicate local preference: {name}')
        found[name] = value
    return found


def read_settings(directory: Path) -> dict | None:
    """Read preferences beside config.kdl, returning None when not configured."""
    return settings_snapshot(directory)[0]


def settings_bytes(directory: Path) -> bytes | None:
    """Apply the same file and size checks on initial reads and pre-publication checks."""
    file = Path(directory) / LOCAL_FILE
    try:
        mode = file.lstat().st_mode
        if stat.S_ISLNK(mode):
            raise ConfigError(f'Refusing a local preferences symlink: {file}')
        if not stat.S_ISREG(mode):
            raise ConfigError(f'Local preferences must be a regular file: {file}')
        with file.open('rb') as stream:
            data = stream.read(MAX_LOCAL_BYTES + 1)
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError) as error:
        raise ConfigError(f'Cannot read local preferences {file}: {error}') from error
    if len(data) > MAX_LOCAL_BYTES:
        raise ConfigError('Local preferences exceed the 64 KiB limit')
    return data


def settings_snapshot(directory: Path) -> tuple[dict | None, bytes | None]:
    """Pair validated preferences with the exact bytes used to render them."""
    data = settings_bytes(directory)
    if data is None:
        return None, None
    try:
        raw = json.loads(data.decode('utf-8'), object_pairs_hook=_unique_object)
    except (ValueError, RecursionError) as error:
        raise ConfigError(f'Invalid local preferences JSON in {directory / LOCAL_FILE}: {error}') from error
    return validate_settings(raw), data


def _settings_edits(nodes: list[Node], mapping: dict[str, str | None]):
    edits = []
    missing = dict(mapping)
    for node in nodes:
        if node.name in mapping:
            # Replace the first active occurrence and remove later duplicates so
            # an old value cannot override the user's setting.
            value = missing.pop(node.name, None)
            edits.append((node.start, node.end, value or ''))
    return edits, [value for value in missing.values() if value is not None]


def set_root_nodes(text: str, mapping: dict[str, str | None]) -> str:
    """Set/remove active root nodes, preserving comments and slashdash nodes."""
    return _render_nodes(ConfigDocument(text), mapping, [])


def _render_nodes(document: ConfigDocument, mapping: dict[str, str | None], nested: list[Edit]) -> str:
    for name, value in mapping.items():
        if value is not None:
            nodes = parse(value)
            if len(nodes) != 1 or nodes[0].name != name:
                raise ConfigError(f'Expected exactly one replacement KDL node named {name}')
    edits, additions = _settings_edits(document.roots, mapping)
    result = apply_edits(document.text, edits + nested)
    if additions:
        result = result.rstrip() + '\n\n' + '\n'.join(additions) + '\n'
    return result


def _append_children(parent: Node, contents: str) -> tuple[int, int, str]:
    if parent.has_child_block:
        return parent.end - 1, parent.end - 1, contents
    return parent.end, parent.end, ' {' + contents + '}'


def _child_edits(parent: Node, mapping: dict[str, str | None], indent: str) -> list[Edit]:
    edits, additions = _settings_edits(parent.children, mapping)
    if additions:
        contents = '\n' + '\n'.join(indent + node for node in additions) + '\n' + indent[:-4]
        edits.append(_append_children(parent, contents))
    return edits


def _lock_edits(keybinds: Node, key: str) -> list[Edit]:
    edits = []
    additions = []
    contexts = [('locked', [], 'Normal'), ('shared_except', ['locked'], 'Locked')]
    for name, arguments, mode in contexts:
        context = next((node for node in keybinds.children
                        if node.name == name and node.arguments == arguments), None)
        contents = []
        if key == 'F12':
            contents.append('unbind "Ctrl g"')
        contents.append(f'bind {quote(key)} {{ SwitchToMode {quote(mode)}; }}')
        if context is None:
            header = name + ''.join(' ' + quote(value) for value in arguments)
            addition = '\n    ' + header + ' {\n' + '\n'.join('        ' + line for line in contents) + '\n    }\n'
            additions.append(addition)
        else:
            desired = [(parse(line)[0], line) for line in contents]
            for node in context.children:
                managed = {'F12', 'Ctrl g'}
                if node.name not in ['bind', 'unbind'] or not managed.intersection(node.arguments):
                    continue
                if any(argument not in managed for argument in node.arguments):
                    # A grouped binding shares one action body. Keep that body,
                    # unrelated keys, comments and inactive arguments intact;
                    # add the selected lock action as a separate binding below.
                    edits.extend((start, end, '')
                                 for argument, (start, end) in zip(node.arguments, node.argument_spans)
                                 if argument in managed)
                    continue
                match = next((index for index, (wanted, _) in enumerate(desired)
                              if node.name == wanted.name and wanted.arguments[0] in node.arguments), None)
                replacement = desired.pop(match)[1] if match is not None else ''
                edits.append((node.start, node.end, replacement))
            if desired:
                contents = '\n' + '\n'.join('        ' + line for _, line in desired) + '\n    '
                edits.append(_append_children(context, contents))
    if additions:
        edits.append(_append_children(keybinds, ''.join(additions)))
    return edits


def render_config(text: str, settings: dict) -> str:
    """Apply the complete resolved preset to managed active config nodes."""
    return render_document(ConfigDocument(text), settings)


def render_document(document: ConfigDocument, settings: dict, *, layout_dir: Path | None = None,
                    locations: dict[str, str] | None = None) -> str:
    """Collect independent edits against one parse of the original configuration."""
    settings = validate_settings(settings)
    values = {
        'theme': 'theme ' + quote(settings['theme']),
        'default_layout': 'default_layout ' + quote(settings['layout']),
        'session_name': ('session_name ' + quote(settings['session_name'])
                         if settings['session_name'] is not None else None),
        'attach_to_session': 'attach_to_session ' + str(settings['attach_to_session']).lower(),
        'pane_frames': 'pane_frames ' + str(settings['pane_frames']).lower(),
    }
    if layout_dir is not None:
        values['layout_dir'] = 'layout_dir ' + quote(layout_dir.as_posix())
    edits = document.location_edits(locations or {})
    env = next((node for node in document.roots if node.name == 'env'), None)
    if env:
        edits.extend(_child_edits(env, {
            'RUST_BACKTRACE': 'RUST_BACKTRACE "1"' if settings['rust_backtrace'] else None,
        }, '    '))
    elif settings['rust_backtrace']:
        values['env'] = 'env {\n    RUST_BACKTRACE "1"\n}'
    keybinds = next((node for node in document.roots if node.name == 'keybinds'), None)
    if keybinds:
        edits.extend(_lock_edits(keybinds, settings['lock_key']))
    else:
        empty = 'keybinds {\n}'
        values['keybinds'] = apply_edits(empty, _lock_edits(parse(empty)[0], settings['lock_key']))
    return _render_nodes(document, values, edits)


def status_plugin(text: str) -> Node:
    """Locate the optional widget once for rendering and repository checks."""
    plugin = next((child for root in parse(text) if root.name == 'layout'
                   for template in root.children if template.name == 'default_tab_template'
                   for pane in template.children if pane.name == 'pane'
                   for child in pane.children if child.name == 'plugin'
                   and child.properties.get('location') == 'zjstatus'), None)
    if plugin is None:
        raise ConfigError('Cannot render zjstatus preferences: expected the zjstatus plugin in its default tab template')
    return plugin


def render_layout(text: str, name: str, settings: dict) -> str:
    """Adjust the named zjstatus widget only; other layout content passes through."""
    if name.removesuffix('.kdl') != 'zjstatus':
        return text
    settings = validate_settings(settings)
    plugin = status_plugin(text)
    options = {node.name: node.arguments[0] for node in plugin.children if node.arguments}
    values = {'datetime_timezone': settings['timezone']}
    # Change just our hint, preserving styles and unrelated custom mode text.
    locked = options.get('mode_locked', '')
    shortcut = settings['lock_key'].replace(' ', '+')
    for key in ('F12', 'Ctrl+g'):
        if f' {key} unlock' in locked:
            values['mode_locked'] = locked.replace(f' {key} unlock', f' {shortcut} unlock', 1)
            break

    right = options.get('format_right', '{swap_layout}{datetime}').replace('{command_git_branch}', '')
    if settings['git_status']:
        marker = '{swap_layout}'
        right = (right.replace(marker, marker + '{command_git_branch}', 1)
                 if marker in right else '{command_git_branch}' + right)
    values['format_right'] = right
    # v0.25.0 can miss focused-directory updates. Keep Git tied to startup.
    git = {
        'command': 'git symbolic-ref --quiet --short HEAD',
        'format': '#[fg=$green,bg=$bg] start:{stdout} ',
        'interval': '60',
        'rendermode': 'static',
        'hideonemptystdout': 'true',
    }
    edits = {key: key + ' ' + quote(value) for key, value in values.items()}
    # Respect an existing custom working directory. Remove it when disabling Git.
    if not settings['git_status']:
        edits['command_git_branch_cwd'] = None
    for suffix, value in git.items():
        key = 'command_git_branch_' + suffix
        edits[key] = key + ' ' + quote(value) if settings['git_status'] else None
    return apply_edits(text, _child_edits(plugin, edits, '                '))


def render_directory(directory: Path, settings: dict | None = None) -> None:
    """Render staged managed config/layouts; never create a local settings file."""
    directory = Path(directory)
    settings = read_settings(directory) if settings is None else validate_settings(settings)
    if settings is None:
        return
    config = directory / 'config.kdl'
    rendered = {config: render_config(config.read_text(encoding='utf-8'), settings)}
    for name in LAYOUTS:
        file = directory / 'layouts' / (name + '.kdl')
        if file.is_file():
            rendered[file] = render_layout(file.read_text(encoding='utf-8'), name, settings)
    # Compute every result before writing any, so render/schema failures leave
    # the tree untouched. Writes are not a transaction: callers use disposable
    # validation trees, which can be discarded if filesystem I/O fails midway.
    for file, text in rendered.items():
        file.write_text(text, encoding='utf-8')
