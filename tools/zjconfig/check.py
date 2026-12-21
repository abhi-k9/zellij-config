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

from .common import ConfigError, load_versions, plugin_url, sha256, zellij_executable
from .install import LAUNCHERS, validate
from .kdl import parse, plugin_locations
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
    'tools/smoke_plugin_compatibility.py', 'plugin-sources/build_plugin.py',
    '.gitattributes', '.gitignore', '.markdownlint.jsonc', 'package.json', 'package-lock.json', 'pyproject.toml',
    'tests/test_regressions.py', 'tests/test_portability.py', 'tests/test_preferences.py', 'tests/test_entrypoints.py',
    'tests/test_robustness.py', 'tests/test_concurrency_and_arguments.py',
    'docs/GENERALIZATION.md', 'tests/test_configuration.py',
    'docs/QUICK_START.md', 'docs/QUIT_CONFIRMATION.md', 'docs/TROUBLESHOOTING.md',
    'tests/test_bundled_plugins.py', 'plugin-sources/confirm-quit/LICENSE',
    'plugin-sources/monocle/.cargo/config.toml',
    'plugin-sources/confirm-quit/notice-supplements/include-dir-LICENSE.txt',
    'plugin-sources/confirm-quit/notice-supplements/prost-LICENSE.txt',
    *['plugin-sources/' + plugin + '/' + name for plugin in ['confirm-quit', 'monocle']
      for name in ['Cargo.toml', 'Cargo.lock', 'rust-toolchain.toml', 'src/main.rs',
                   'THIRD_PARTY_LICENSES.txt', 'README.md', 'build.py', plugin + '.wasm',
                   'mpl-sources/README.md', 'mpl-sources/SHA256SUMS']],
    *['plugin-sources/monocle/' + name for name in
      ['LICENSE.md', 'UPSTREAM_CHANGES.patch', 'src/backend_workers.rs', 'src/search_results.rs',
       'src/ui/mod.rs', 'src/ui/controls_line.rs', 'src/ui/loading_animation.rs',
       'src/ui/selection_controls_area.rs']],
    *['layouts/' + name + suffix for name in ['minimal', 'default', 'dev', 'zjstatus']
      for suffix in ['.kdl', '.swap.kdl']],
    *['cheatsheets/' + name + '.html' for name in
      ['zellij-cheatsheet', 'zellij-plugins-cheatsheet', 'kdl-syntax-cheatsheet', 'verification-checklist']],
    *['tools/zjconfig/' + name + '.py' for name in
      ['__init__', 'arguments', 'cli', 'common', 'install', 'kdl', 'launcher', 'plugin_files', 'runtime', 'versions', 'check', 'preferences']],
]


class Tags(HTMLParser):
    """Collect cheat-sheet links and check nesting of the grid and table elements."""
    def __init__(self):
        super().__init__()
        self.stack = []
        self.links = []
        self.anchors = set()

    def handle_starttag(self, tag, attrs):
        self.links.extend(value for key, value in attrs if key in ['href', 'src'] and value)
        self.anchors.update(value for key, value in attrs if key == 'id' and value)
        if tag in ['div', 'table', 'tr', 'td']:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in ['div', 'table', 'tr', 'td']:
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
        if path.suffix != '.wasm':  # Stream the large artifacts through sha256 below.
            path.read_bytes()
    pins = load_versions(root)
    locations = plugin_locations((root / 'config.kdl').read_text(encoding='utf-8'))
    expected = sorted(plugin_url(pin) for pin in pins['plugins'])
    if locations != expected:
        raise ConfigError('Config plugin pins differ from versions.json')
    if (root / 'plugins.sha256').read_bytes() != checksums(pins):
        raise ConfigError('plugins.sha256 drifted; regenerate it from versions.json')
    if (root / 'VERSIONS.md').read_bytes() != documentation(pins):
        raise ConfigError('VERSIONS.md drifted; regenerate it from versions.json')
    expected_assets = {pin['asset'] for pin in pins['plugins']}
    actual_assets = {path.name for path in (root / 'plugins').glob('*.wasm')}
    if expected_assets != actual_assets:
        raise ConfigError('The bundled plugin inventory differs from versions.json')
    notices = distribution_notices(root, pins)
    for pin in pins['plugins']:
        if sha256(root / 'plugins' / pin['asset']) != pin['sha256']:
            raise ConfigError(f'Bundled plugin checksum mismatch: {pin["asset"]}')
        if pin.get('source') == 'bundled':
            if 'artifact_path' in pin and sha256(root / pin['artifact_path']) != pin['sha256']:
                raise ConfigError(f'Bundled source artifact checksum mismatch: {pin["artifact_path"]}')
            source_license = root / pin['license_path']
            expected_notice = source_license.read_bytes() + b'\n' + (source_license.parent / 'THIRD_PARTY_LICENSES.txt').read_bytes()
            for supplement in (source_license.parent / 'notice-supplements').glob('*.txt'):
                data = supplement.read_bytes()
                if not data or data not in expected_notice:
                    raise ConfigError(f'Missing bundled license supplement: {supplement.name}')
            if notices[pin['name'] + '.txt'] != expected_notice:
                raise ConfigError(f'Bundled build license notices drifted: {pin["name"]}')
    for path in [*(root / 'layouts').glob('*.kdl'), *(root / 'themes').glob('*.kdl')]:
        parse(path.read_text(encoding='utf-8'))
    layout_files = {path.name for path in (root / 'layouts').glob('*.kdl')}
    for name in sorted(layout_files):
        companion = name[:-9] + '.kdl' if name.endswith('.swap.kdl') else name[:-4] + '.swap.kdl'
        if companion not in layout_files:
            raise ConfigError(f'Layout/swap pair is incomplete: {name} needs {companion}')
    anchors = {}
    links = []
    for path in (root / 'cheatsheets').glob('*.html'):
        parser = Tags()
        parser.feed(path.read_text(encoding='utf-8'))
        parser.close()
        if parser.stack:
            raise ConfigError(f'Unclosed HTML tags in {path}')
        anchors[path.resolve()] = parser.anchors
        links.extend((path, destination) for destination in parser.links)
    for path in [*root.glob('*.md'), *root.glob('docs/*.md'), *root.glob('plugin-sources/*/*.md'),
                 *root.glob('plugin-sources/*/mpl-sources/*.md')]:
        # Inline links used in this repository; fenced examples are not links.
        text = re.sub(r'(?ms)^```.*?^```[^\n]*$', '', path.read_text(encoding='utf-8'))
        anchors[path.resolve()] = heading_anchors(text)
        for destination in re.findall(r'\[[^\]\n]*\]\(([^)\n]+)\)', text):
            links.append((path, destination.strip('<>')))
    for source, destination in links:
        local_link(root, source, destination, anchors)
    for pattern in ['tools/**/*.py', 'tests/**/*.py', 'plugin-sources/*.py', 'plugin-sources/*/build.py']:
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
