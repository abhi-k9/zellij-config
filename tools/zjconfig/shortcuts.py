"""Shared, offline shortcut reference. Zellij remains the authority for live remaps."""
from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
import re
import subprocess

from .common import ConfigError, atomic_write
from .kdl import parse


# Each group starts in Normal. Search actions require entering a query first.
PREFIX = {
    'normal': '', 'pane': 'Ctrl+p', 'tab': 'Ctrl+t', 'session': 'Ctrl+o',
    'resize': 'Ctrl+n', 'move': 'Ctrl+h', 'scroll': 'Ctrl+s',
    'search': 'Ctrl+s then s then query then Enter', 'tmux': 'Ctrl+b',
}
COLORS = dict(normal='blue', pane='green', tab='mauve', session='flamingo',
              resize='peach', move='teal', scroll='lavender', search='yellow', tmux='sky')


@dataclass(frozen=True)
class Shortcut:
    # A space separates alternatives. A plus joins simultaneous keys.
    keys: str
    action: str
    task: str
    aliases: str = ''
    quick: bool = False
    custom: bool = False
    hint: str = ''  # Short label used in the optional bar and its previews.


GROUPS = {
    'normal': [
        Shortcut('Alt+/', 'LaunchOrFocusPlugin configuration', 'Search key bindings', 'help shortcuts', quick=True, custom=True),
        Shortcut('F12', 'SwitchToMode Locked', 'Lock or unlock input', 'passthrough editor', quick=True, custom=True),
        Shortcut('Ctrl+q', 'Unbound', 'Unbound to prevent accidental quits. Use Ctrl+o then q for the quit dialog or Ctrl+o then d to detach.', custom=True),
        Shortcut('Ctrl+g', 'Unbound', 'Passed to the application. Use F12 to lock or unlock.', custom=True),
        Shortcut('Alt+n', 'NewPane', 'Create a pane in available space', 'new split'),
        Shortcut('Alt+f', 'ToggleFloatingPanes', 'Show or hide floating panes'),
        Shortcut('Alt+i', 'MoveTab Left', 'Move tab left'),
        Shortcut('Alt+o', 'MoveTab Right', 'Move tab right'),
        Shortcut('Alt+=', 'Resize Increase', 'Grow focused pane'),
        Shortcut('Alt+-', 'Resize Decrease', 'Shrink focused pane'),
        Shortcut('Alt+p', 'TogglePaneInGroup', 'Mark pane for group actions'),
        Shortcut('Alt+Shift+p', 'ToggleGroupMarking', 'Toggle group marking'),
        Shortcut('Alt+h Alt+Left', 'MoveFocusOrTab Left', 'Focus left or previous tab at edge', 'navigate'),
        Shortcut('Alt+l Alt+Right', 'MoveFocusOrTab Right', 'Focus right or next tab at edge', 'navigate', quick=True),
        Shortcut('Alt+j Alt+Down', 'MoveFocus Down', 'Focus down', 'navigate'),
        Shortcut('Alt+k Alt+Up', 'MoveFocus Up', 'Focus up', 'navigate'),
        Shortcut('Alt+[', 'PreviousSwapLayout', 'Previous pane arrangement', 'layout'),
        Shortcut('Alt+]', 'NextSwapLayout', 'Next pane arrangement', 'layout', quick=True),
    ],
    'pane': [
        Shortcut('r', 'NewPane Right', 'Split right', 'vertical new pane', quick=True, hint='Right'),
        Shortcut('d', 'NewPane Down', 'Split below', 'horizontal new pane', quick=True, hint='Down'),
        Shortcut('n', 'NewPane', 'New pane in available space'),
        Shortcut('a', 'NewFloatingPane', 'New floating pane'),
        Shortcut('s', 'NewPane stacked', 'New stacked pane'),
        Shortcut('x', 'CloseFocus', 'Close focused pane', 'kill exit remove delete current', quick=True, hint='Close'),
        Shortcut('f', 'ToggleFocusFullscreen', 'Toggle fullscreen', 'zoom maximize restore', quick=True),
        Shortcut('Shift+f', 'ToggleFocusNoUiFullscreen', 'Fullscreen without bars', 'zoom maximize'),
        Shortcut('z', 'TogglePaneFrames', 'Toggle pane frames', 'borders'),
        Shortcut('Shift+z', 'ToggleBars', 'Show or hide bars across tabs', 'status zjstatus', quick=True),
        Shortcut('w', 'ToggleFloatingPanes', 'Show or hide floating panes'),
        Shortcut('e', 'TogglePaneEmbedOrFloating', 'Embed or float pane'),
        Shortcut('i', 'TogglePanePinned', 'Pin floating pane on top'),
        Shortcut('c', 'SwitchToMode RenamePane', 'Rename pane'),
        Shortcut('p', 'SwitchFocus', 'Cycle focus'),
        Shortcut(';', 'FocusLastPane', 'Focus last pane'),
        Shortcut('h Left', 'MoveFocus Left', 'Focus left'),
        Shortcut('j Down', 'MoveFocus Down', 'Focus down'),
        Shortcut('k Up', 'MoveFocus Up', 'Focus up'),
        Shortcut('l Right', 'MoveFocus Right', 'Focus right'),
    ],
    'tab': [
        Shortcut('n', 'NewTab', 'Create a new tab', 'open', quick=True, hint='New'),
        Shortcut('x', 'CloseTab', 'Close tab and all its contents', 'kill exit remove delete current', quick=True, hint='Close'),
        Shortcut('r', 'SwitchToMode RenameTab', 'Rename tab', quick=True, hint='Rename'),
        Shortcut('s', 'ToggleActiveSyncTab', 'Toggle synchronized input to all panes', 'broadcast sync', quick=True),
        *(Shortcut(str(i), f'GoToTab {i}', f'Select tab {i}', 'go jump number switch', quick=i == 1)
          for i in range(1, 10)),
        Shortcut('h Left', 'GoToPreviousTab', 'Previous tab'),
        Shortcut('l Right', 'GoToNextTab', 'Next tab'),
        Shortcut('Tab', 'ToggleTab', 'Return to last-used tab'),
        Shortcut('b', 'BreakPane', 'Move focused pane to a new tab'),
        Shortcut(']', 'BreakPaneRight', 'Move pane to next tab'),
        Shortcut('[', 'BreakPaneLeft', 'Move pane to previous tab'),
    ],
    'session': [
        Shortcut('h', 'LaunchOrFocusPlugin configuration', 'Open Key bindings', 'keys help shortcuts', quick=True, custom=True, hint='Keys'),
        Shortcut('d', 'Detach', 'Detach and leave programs running', 'exit disconnect', quick=True, hint='Detach'),
        Shortcut('w', 'LaunchOrFocusPlugin session-manager', 'Switch or resurrect a session', 'list manager attach', quick=True),
        Shortcut('r', 'SwitchToMode RenameSession', 'Rename session'),
        Shortcut('q', 'Quit', 'Open quit dialog for everyone (Esc cancels)', 'close exit kill', quick=True, custom=True, hint='Quit'),
        Shortcut('c', 'LaunchOrFocusPlugin configuration', 'Open Settings', 'configure'),
        Shortcut('l', 'LaunchOrFocusPlugin zellij:layout-manager', 'Open layout manager'),
        Shortcut('p', 'LaunchOrFocusPlugin plugin-manager', 'Open plugin manager'),
        Shortcut('a', 'LaunchOrFocusPlugin zellij:about', 'About Zellij'),
        Shortcut('s', 'LaunchOrFocusPlugin zellij:share', 'Web sharing'),
        Shortcut('i', 'ToggleSessionCard', 'Toggle session card'),
        Shortcut('Tab', 'ToggleSession', 'Toggle session'),
        Shortcut('Left', 'GoToPreviousSession', 'Previous session'),
        Shortcut('Right', 'GoToNextSession', 'Next session'),
        Shortcut('f', 'ToggleHostFullscreen', 'Toggle host fullscreen'),
        Shortcut(']', 'FocusHostSession', 'Focus host session'),
        Shortcut('[', 'FocusGuestSession', 'Focus guest session'),
    ],
    'resize': [
        Shortcut('h Left', 'Resize Increase Left', 'Expand left'),
        Shortcut('j Down', 'Resize Increase Down', 'Expand down'),
        Shortcut('k Up', 'Resize Increase Up', 'Expand up'),
        Shortcut('l Right', 'Resize Increase Right', 'Expand right'),
        Shortcut('H J K L', 'Resize', 'Shrink left, down, up or right (uppercase)'),
        Shortcut('=', 'Resize Increase', 'Grow pane'),
        Shortcut('-', 'Resize Decrease', 'Shrink pane'),
    ],
    'move': [
        Shortcut('h Left', 'MovePane Left', 'Move pane left'),
        Shortcut('j Down', 'MovePane Down', 'Move pane down'),
        Shortcut('k Up', 'MovePane Up', 'Move pane up'),
        Shortcut('l Right', 'MovePane Right', 'Move pane right'),
        Shortcut('n Tab', 'MovePane', 'Cycle to next position'),
    ],
    'scroll': [
        Shortcut('s', 'SwitchToMode EnterSearch', 'Search scrollback (type query, press Enter)', 'find', quick=True),
        Shortcut('j Down', 'ScrollDown', 'Scroll down a line'),
        Shortcut('k Up', 'ScrollUp', 'Scroll up a line'),
        Shortcut('d', 'HalfPageScrollDown', 'Half page down'),
        Shortcut('u', 'HalfPageScrollUp', 'Half page up'),
        Shortcut('PageDown', 'PageScrollDown', 'Full page down'),
        Shortcut('PageUp', 'PageScrollUp', 'Full page up'),
        Shortcut('Ctrl+c', 'ScrollToBottom', 'Return to live output'),
        Shortcut('e', 'EditScrollback', 'Open scrollback in your editor'),
        Shortcut('c', 'CopyLastCommandOutput', 'Copy last command output'),
    ],
    'search': [
        Shortcut('n', 'Search down', 'Next match'),
        Shortcut('p', 'Search up', 'Previous match'),
        Shortcut('c', 'SearchToggleOption CaseSensitivity', 'Toggle case sensitivity'),
        Shortcut('w', 'SearchToggleOption Wrap', 'Toggle wrap-around'),
        Shortcut('o', 'SearchToggleOption WholeWord', 'Toggle whole-word matching'),
    ],
    'tmux': [
        Shortcut('%', 'NewPane Right', 'Split right'),
        Shortcut('"', 'NewPane Down', 'Split below'),
        Shortcut('h j k l', 'MoveFocus', 'Focus left, down, up or right'),
        Shortcut('n', 'GoToNextTab', 'Next tab'),
        Shortcut('p', 'GoToPreviousTab', 'Previous tab'),
        Shortcut('c', 'NewTab', 'New tab'),
        Shortcut('x', 'CloseFocus', 'Close focused pane'),
        Shortcut('z', 'ToggleFocusFullscreen', 'Toggle fullscreen', 'zoom maximize'),
        Shortcut('d', 'Detach', 'Detach session'),
        Shortcut('Space', 'NextSwapLayout', 'Next swap layout'),
        Shortcut('[', 'SwitchToMode Scroll', 'Enter Scroll mode'),
    ],
}


def query_words(query: str) -> list[str]:
    """Normalize common shortcut spellings. Mirror the input grammar in keys.js."""
    text = re.sub(r'\s*\+\s*', '+', query.replace(',', ' ').rstrip(' ?'))
    text = re.sub(r'\b(ctrl|shift|alt)\s+', r'\1+', text, flags=re.I)
    # A final uppercase key in a sequence means Shift, e.g. Ctrl+n H shrinks.
    if '+' in text:
        text = re.sub(r'\s([A-Z])$', r' shift+\1', text)
    parts = re.sub(r'\b(tab|pane|session|layout|shortcut)s\b', r'\1', text.lower()).split()
    if len(parts) == 1:
        return parts
    ignored = {'the', 'to', 'then', 'how', 'do'}
    if '+' not in text:
        ignored.update(('a', 'i'))
    return [word for word in parts if word not in ignored]


def key_prefix(mode: str) -> str:
    return PREFIX[mode].lower().replace(' then ', ' ')


def search_index(mode: str, row: Shortcut, keys: str) -> tuple[list[str], str]:
    """Generate the same literal key tokens and descriptive text for the CLI and HTML."""
    tokens = [('shift+' if len(k) == 1 and k.isupper() else '') + k.lower() for k in keys.split()]
    text = ' '.join((mode, row.action, row.task, row.aliases, 'custom' if row.custom else 'native'))
    return tokens, text.lower().strip()


def matches(words, prefix, tokens, text):
    # A bare letter, number or chord must name a key. In particular, "x" in
    # "next" must never make a next-tab command match a close-tab sequence.
    if len(words) > 1 and '+' in words[0]:
        return ' '.join(words[:-1]) == prefix and words[-1] in tokens
    return all(word == prefix or word in tokens or
               (word in text and len(word) > 1 and '+' not in word and not re.fullmatch(r'f?\d+', word))
               for word in words)


def reference(query: list[str], lock_key='F12') -> int:
    """Search plain text without invoking a shell, network service or terminal UI."""
    print('Shared shortcuts from Normal. Use Alt+/ for live bindings.')
    words = query_words(' '.join(query))
    count = 0
    for mode, rows in GROUPS.items():
        for row in rows:
            if row.keys == 'Ctrl+g' and lock_key == 'Ctrl+g':
                continue
            keys = lock_key if row.keys == 'F12' else row.keys
            include = matches(words, key_prefix(mode), *search_index(mode, row, keys)) if words else row.quick
            if include:
                sequence = ' then '.join(filter(None, (PREFIX[mode], ' or '.join(keys.split()))))
                print(f'{sequence:<22} {row.task}')
                count += 1
    if not count:
        print('No match. Try zj keys close tab, zj keys split or zj keys session. Alt+/ shows live bindings.')
        return 1
    return 0


def shortcut_cards() -> str:
    """Keep complete key sequences visible in filtered results and on paper."""
    cards = []
    for mode, rows in GROUPS.items():
        prefix = PREFIX[mode]
        heading = mode.title() + (' mode' if mode != 'search' else ' results')
        cards.append(f'<section class="card" data-mode="{mode}" data-prefix="{escape(key_prefix(mode))}">')
        cards.append(f'  <div class="card-header"><h2 id="{mode}">{heading}</h2>'
                     f'<span class="mode-badge">{prefix or "Start here"}</span></div>')
        cards.append('  <table>')
        for row in rows:
            keys = ' or '.join(f'<kbd class="{COLORS[mode]}">{escape(k)}</kbd>' for k in row.keys.split())
            badge = ' <span class="badge active">Custom</span>' if row.custom else ''
            tokens, terms = search_index(mode, row, row.keys)
            key_data = escape(' '.join(tokens))
            cards.append(f'    <tr data-keys="{key_data}" data-terms="{escape(terms)}">'
                         f'<td>{keys}</td><td>{escape(row.task)}{badge}</td></tr>')
        cards.extend(['  </table>', '</section>'])
    return '\n'.join(cards)


def check_hints(root: Path) -> None:
    """Match the principal mode hints to the same keys as the quick reference."""
    from .preferences import status_plugin
    plugin = status_plugin((root / 'layouts/zjstatus.kdl').read_text(encoding='utf-8'))
    options = {node.name: node.arguments[0] for node in plugin.children if node.arguments}
    examples = [(root / name).read_text(encoding='utf-8') for name in
                ('docs/ZJSTATUS.md', 'cheatsheets/zellij-plugins-cheatsheet.html')]
    for mode, rows in GROUPS.items():
        hint = ' '.join(f'{row.keys}:{row.hint}' for row in rows if row.hint)
        if hint and any(hint not in text for text in [options.get('mode_' + mode, ''), *examples]):
            raise ConfigError(f'Check the zjstatus layout and previews for {mode}: expected {hint}')


def guides(root: Path, *, write=False) -> None:
    table = ['| Task | Keys from Normal |', '| --- | --- |']
    for mode, rows in GROUPS.items():
        for row in rows:
            if row.quick:
                sequence = [PREFIX[mode], row.keys.split()[0]]
                table.append(f'| {row.task} | ' + ', then '.join(f'**{k}**' for k in sequence if k) + ' |')
    for name, body in [('docs/QUICK_START.md', '\n'.join(table)),
                       ('cheatsheets/zellij-cheatsheet.html', shortcut_cards())]:
        path = root / name
        text = path.read_text(encoding='utf-8')
        start, end = '<!-- shortcuts:start -->', '<!-- shortcuts:end -->'
        if text.count(start) != 1 or text.count(end) != 1 or text.index(end) < text.index(start):
            raise ConfigError(f'Missing or ambiguous shortcut markers in {name}')
        updated = text.split(start)[0] + start + '\n\n' + body + '\n\n' + end + text.split(end)[1]
        if updated != text:
            if not write:
                raise ConfigError(f'Stale shortcuts in {name}. Run python3 tools/manage.py shortcuts')
            atomic_write(path, updated.encode('utf-8'), mode=0o644)


def bindings(nodes, *, preset=False):
    """Index only the KDL contexts used by this config and the upstream Default preset."""
    result = {}
    for root in nodes:
        if root.name != 'keybinds':
            continue
        for group in root.children:
            if group.name == 'unbind':
                continue
            modes = (set(GROUPS) - set(group.arguments) if group.name == 'shared_except' else [group.name])
            for node in group.children:
                if node.name != 'bind':
                    continue
                for key in node.arguments:
                    key = key.replace('{primary}', 'Ctrl').replace('{secondary}', 'Alt').replace(' ', '+')
                    for mode in modes:
                        # The upstream preset repeats shared keys in more specific
                        # modes (for example Ctrl+s in Search). Prefer the latter.
                        if preset and group.name == 'shared_except' and (mode, key) in result:
                            continue
                        if (mode, key) in result:
                            raise ConfigError(f'Conflicting binding in {mode}: {key}')
                        result[mode, key] = [' '.join([a.name, *a.arguments]) for a in node.children]
    return result


def check_bindings(nodes, zellij: str | None = None) -> None:
    """Static checks cover our additions. The full check also reads native bindings."""
    custom = bindings(nodes)
    # Unbinding is just as significant as adding a shortcut. Flag changes
    # explicitly instead of silently documenting a disabled upstream key.
    removed = set()
    for root in nodes:
        if root.name != 'keybinds':
            continue
        for group in root.children:
            if group.name == 'unbind':
                removed.update(('global', key) for key in group.arguments)
            for child in group.children:
                if child.name == 'unbind':
                    removed.update((group.name, key) for key in child.arguments)
    if removed != {('global', 'Ctrl q'), ('locked', 'Ctrl g'), ('shared_except', 'Ctrl g')}:
        raise ConfigError('Review changes to unbound keys in config.kdl and the shortcut reference')
    documented = {(mode, key) for mode, rows in GROUPS.items() for row in rows
                  if row.custom for key in row.keys.split()}
    # F12 is documented once. Its two directions cover every mode.
    if any((mode, 'F12') not in custom for mode in [*GROUPS, 'locked']):
        raise ConfigError('Missing F12 lock or unlock binding')
    for pair, actions in custom.items():
        mode, key = pair
        if key == 'F12':
            expected = 'Normal' if mode == 'locked' else 'Locked'
            if actions != ['SwitchToMode ' + expected]:
                raise ConfigError(f'Unexpected lock action in {mode}')
        elif pair not in documented:
            raise ConfigError(f'Undocumented binding in {mode}: {key}')
    native = {}
    if zellij:
        result = subprocess.run([zellij, 'setup', '--dump-keybinds', 'default'],
                                capture_output=True, timeout=30, encoding='utf-8', errors='replace')
        if result.returncode:
            raise ConfigError('Cannot inspect the Zellij default keybindings')
        native = bindings(parse(result.stdout), preset=True)
        for mode, prefix in PREFIX.items():
            if mode not in ('normal', 'search') and 'SwitchToMode ' + mode.title() not in native.get(('normal', prefix), []):
                raise ConfigError(f'Unexpected native prefix for {mode}: {prefix}')
        overlap = native.keys() & custom.keys()
        if overlap:
            raise ConfigError(f'Custom bindings shadow upstream keys: {sorted(overlap)}')
    seen = set()
    for mode, rows in GROUPS.items():
        for row in rows:
            for key in row.keys.split():
                pair = mode, key
                if pair in seen or not key.isascii():
                    raise ConfigError(f'Duplicate or nonportable shortcut: {pair}')
                seen.add(pair)
                if row.action == 'Unbound':
                    if pair in custom or key.replace('+', ' ') not in {k for _, k in removed}:
                        raise ConfigError(f'Expected an unbound key: {key}')
                    continue
                if zellij or row.custom:
                    actions = (custom if row.custom else native).get(pair, [])
                    if not any(a == row.action or a.startswith(row.action + ' ') for a in actions):
                        raise ConfigError(f'Check {mode} {key}: expected {row.action}, found {actions}')
