"""Fail-closed repository inventory, pin, license and real-parser checks."""
from __future__ import annotations

import ast
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import unquote, urlsplit

from . import shortcuts
from .common import ConfigError, load_versions, plugin_url, sha256, zellij_executable
from .install import LAUNCHERS, validate
from .kdl import ConfigDocument, parse
from .layouts import LAYOUTS
from .plugin_files import distribution_notices
from .versions import checksums, documentation


REQUIRED = [
    'README.md', 'VERSIONS.md', 'docs/CONFIGURATION.md', 'config.kdl',
    'docs/INSTALL.md', 'docs/INSTALLATION_OPTIONS.md', 'docs/MIGRATE.md', 'docs/CONTRIBUTING.md',
    'themes/example-custom.kdl.example', 'versions.json', 'plugins.sha256',
    'setup.sh', 'setup.ps1', 'check.sh', 'tools/manage.py',
    *['launcher/' + name for name in LAUNCHERS],
    'hooks/pre-commit', '.github/workflows/check.yml', 'THIRD_PARTY_NOTICES.md',
    'ci-tools.json', 'tools/lint_workflow.py', 'requirements-dev.txt',
    'tools/benchmark_startup.py', 'tools/smoke_terminal.py', 'tools/smoke_browser.py', 'tests/browser.js', 'tests/shortcut_cases.json',
    '.gitattributes', '.gitignore', 'pyproject.toml',
    'tests/test_regressions.py', 'tests/test_portability.py', 'tests/test_preferences.py', 'tests/test_entrypoints.py',
    'tests/test_robustness.py', 'tests/test_concurrency_and_arguments.py',
    'tests/test_shortcuts.py', 'tests/test_diagnostics.py', 'docs/ZJSTATUS.md', 'docs/GENERALIZATION.md', 'tests/test_configuration.py',
    'docs/QUICK_START.md', 'docs/TROUBLESHOOTING.md',
    *['layouts/' + name + suffix for name in LAYOUTS
      for suffix in ['.kdl', '.swap.kdl']],
    'cheatsheets/reference.css', 'cheatsheets/keys.js',
    *['cheatsheets/' + name + '.html' for name in
      ['zellij-cheatsheet', 'zellij-plugins-cheatsheet', 'kdl-syntax-cheatsheet', 'verification-checklist']],
    *['tools/zjconfig/' + name + '.py' for name in
      ['__init__', 'arguments', 'cli', 'common', 'diagnostics', 'install', 'kdl', 'launcher', 'layouts', 'network', 'plugin_files', 'runtime', 'shortcuts', 'updates', 'versions', 'check', 'preferences']],
]


class Tags(HTMLParser):
    """Collect cheat-sheet links and check nesting of the grid and table elements."""
    def __init__(self):
        super().__init__()
        self.stack = []
        self.links = []
        self.anchors = set()
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag == 'script':
            self.scripts.append(dict(attrs).get('src'))
        if tag == 'link' and dict(attrs).get('href') != 'reference.css':
            raise ConfigError('Keep cheat-sheet styles local in reference.css')
        self.links.extend(value for key, value in attrs if key in ['href', 'src'] and value)
        for key, value in attrs:
            if key == 'id' and value:
                if value in self.anchors:
                    raise ConfigError(f'Duplicate HTML id: {value}')
                self.anchors.add(value)
            if key == 'for' and tag == 'label' and value:
                self.links.append('#' + value)
        if tag in ['main', 'div', 'table', 'tr', 'td']:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in ['main', 'div', 'table', 'tr', 'td']:
            if not self.stack or self.stack.pop() != tag:
                raise ConfigError(f'Mismatched HTML tag: {tag}')


def heading_anchors(text: str) -> set[str]:
    """GitHub-style fragments for the simple ATX headings used in these guides."""
    anchors = set()
    for heading in re.findall(r'^#{1,6}[ \t]+(.+)$', text, re.MULTILINE):
        base = re.sub(r'[^\w -]', '', heading.strip().lower()).replace(' ', '-')
        anchor = base
        suffix = 0
        while anchor in anchors:
            suffix += 1
            anchor = f'{base}-{suffix}'
        anchors.add(anchor)
    return anchors


def local_link(root: Path, source: Path, destination: str, anchors: dict[Path, set[str]]) -> None:
    """Check local files and fragments in the indexed guides and cheat sheets."""
    parsed = urlsplit(destination)
    if parsed.scheme or parsed.netloc:
        return
    path = unquote(parsed.path)
    target = source
    if path:
        target = root / path.lstrip('/') if path.startswith('/') else source.parent / path
    if not target.exists():
        raise ConfigError(f'Broken local link in {source.relative_to(root)}: {destination}')
    if parsed.fragment:
        available = anchors.get(target.resolve())
        if available is not None and unquote(parsed.fragment) not in available:
            raise ConfigError(f'Broken local fragment in {source.relative_to(root)}: {destination}')


def check(root: Path, static=False) -> None:
    """Check repository contracts, adding real-parser validation unless static.

    Static mode still reads/hashes bundled assets and parses active KDL with the
    helper reader. Neither mode runs the regression suite or interactive tests.
    """
    for name in REQUIRED:
        path = root / name
        if not path.is_file():
            raise ConfigError(f'Required file missing: {name}')
    pins = load_versions(root)
    document = ConfigDocument((root / 'config.kdl').read_text(encoding='utf-8'))
    expected = sorted(plugin_url(pin) for pin in pins['plugins'])
    aliases = [node.name for root_node in document.roots if root_node.name == 'plugins' for node in root_node.children]
    if aliases != [pin['name'] for pin in pins['plugins']] or document.locations != expected:
        raise ConfigError('Config plugin pins differ from versions.json')
    if (root / 'plugins.sha256').read_bytes() != checksums(pins):
        raise ConfigError('plugins.sha256 drifted; regenerate it from versions.json')
    if (root / 'VERSIONS.md').read_bytes() != documentation(pins):
        raise ConfigError('VERSIONS.md drifted; regenerate it from versions.json')
    expected_assets = {pin['asset'] for pin in pins['plugins']}
    actual_assets = {path.name for path in (root / 'plugins').glob('*.wasm')}
    if expected_assets != actual_assets:
        raise ConfigError('The bundled plugin inventory differs from versions.json')
    if [(pin['name'], pin['repository'], pin['asset']) for pin in pins['plugins']] != [
            ('zjstatus', 'dj95/zjstatus', 'zjstatus.wasm')]:
        raise ConfigError('Expected only the upstream zjstatus release')
    distribution_notices(root, pins)
    for pin in pins['plugins']:
        if sha256(root / 'plugins' / pin['asset']) != pin['sha256']:
            raise ConfigError(f'Bundled plugin checksum mismatch: {pin["asset"]}')
    for path in [*(root / 'layouts').glob('*.kdl'), *(root / 'themes').glob('*.kdl')]:
        parse(path.read_text(encoding='utf-8'))
    layout_files = {path.name for path in (root / 'layouts').glob('*.kdl')}
    for name in sorted(layout_files):
        companion = name[:-9] + '.kdl' if name.endswith('.swap.kdl') else name[:-4] + '.swap.kdl'
        if companion not in layout_files:
            raise ConfigError(f'Layout/swap pair is incomplete: {name} needs {companion}')
    shortcuts.guides(root)
    shortcuts.check_hints(root)
    shortcuts.check_bindings(document.roots)
    anchors = {}
    links = []
    for path in (root / 'cheatsheets').glob('*.html'):
        parser = Tags()
        parser.feed(path.read_text(encoding='utf-8'))
        parser.close()
        expected_scripts = ['keys.js'] if path.name == 'zellij-cheatsheet.html' else []
        if parser.scripts != expected_scripts:
            raise ConfigError(f'Check offline script references in {path.name}')
        if parser.stack:
            raise ConfigError(f'Unclosed HTML tags in {path}')
        anchors[path.resolve()] = parser.anchors
        links.extend((path, destination) for destination in parser.links)
    for path in [*root.glob('*.md'), *root.glob('docs/*.md')]:
        # Inline links used in this repository; fenced examples are not links.
        text = re.sub(r'(?ms)^```.*?^```[^\n]*$', '', path.read_text(encoding='utf-8'))
        anchors[path.resolve()] = heading_anchors(text)
        for destination in re.findall(r'\[[^\]\n]*\]\(([^)\n]+)\)', text):
            links.append((path, destination.strip('<>')))
    for source, destination in links:
        local_link(root, source, destination, anchors)
    for pattern in ['tools/**/*.py', 'tests/**/*.py']:
        for path in root.glob(pattern):
            ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    print('Inventory, active KDL pins, checksums, licenses, generated docs, local links, HTML and Python syntax passed.')
    if static:
        print('Static checks only; Zellij config/layout/theme validation was explicitly omitted.')
        return
    try:
        zellij = zellij_executable(shutil.which)
    except ConfigError as error:
        raise ConfigError(f'{error}; use --static explicitly for static checks only') from error
    shortcuts.check_bindings(document.roots, zellij)
    validate(root, zellij)
    from .preferences import PRESETS, render_directory, validate_settings
    with tempfile.TemporaryDirectory(prefix='zellij-profiles-') as directory:
        staged = Path(directory)
        shutil.copytree(root / 'themes', staged / 'themes')
        for profile in PRESETS:
            # Begin from the source on each pass so one profile cannot mask
            # another profile's missing/invalid transformations.
            shutil.copy2(root / 'config.kdl', staged / 'config.kdl')
            shutil.copytree(root / 'layouts', staged / 'layouts', dirs_exist_ok=True)
            render_directory(staged, validate_settings({'schema': 1, 'profile': profile}))
            validate(staged, zellij)
    with tempfile.TemporaryDirectory(prefix='zellij-theme-') as directory:
        file = Path(directory) / 'theme.kdl'
        file.write_text('theme "my-custom"\n' + (root / 'themes/example-custom.kdl.example').read_text(encoding='utf-8'), encoding='utf-8')
        result = subprocess.run([zellij, '--config', str(file), 'setup', '--check'],
                                capture_output=True, timeout=30)
        if result.returncode:
            raise ConfigError('The example custom theme failed to parse')
    print('Real Zellij config, portable/classic profiles, every layout/swap pair and example theme validation passed.')
