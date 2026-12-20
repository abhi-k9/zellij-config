#!/usr/bin/env python3
"""Build the locked WASM with source/cache paths normalized before hashing."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess


def check_sources(root: Path) -> None:
    # Only the package blocks/quoted scalar fields needed for archive identity;
    # keep the helper usable with Python 3.10 (which has no tomllib).
    checksums = {}
    for block in re.split(r'(?m)^\[\[package\]\]$', (root / 'Cargo.lock').read_text()):
        fields = dict(re.findall(r'(?m)^(name|version|checksum) = "([^"\n]+)"$', block))
        if all(name in fields for name in ('name', 'version', 'checksum')):
            checksums[fields['name'] + '-' + fields['version'] + '.crate'] = fields['checksum']
    # Each redistributed source archive must match both the shipping list and Cargo's resolved copy.
    manifest = root / 'mpl-sources/SHA256SUMS'
    expected = {}
    for line in manifest.read_text(encoding='utf-8').splitlines():
        digest, name = line.split()
        if name in expected:
            raise SystemExit(f'Duplicate MPL archive entry: {name}')
        expected[name] = digest
    archives = {path.name: path for path in (root / 'mpl-sources').glob('*.crate')}
    if not expected or set(archives) != set(expected):
        raise SystemExit('MPL source archive inventory differs from SHA256SUMS')
    for name, path in archives.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != expected[name] or digest != checksums.get(name):
            raise SystemExit(f'MPL source archive does not match Cargo.lock: {name}')


def check_inventory(root: Path) -> None:
    """Compare distributed notices with the locked WASM build, including build dependencies."""
    sysroot = subprocess.check_output(['rustc', '--print', 'sysroot'], cwd=root, text=True).strip()
    standard_library = Path(sysroot) / 'share/doc/rust/COPYRIGHT-library.html'
    notice = root.parents[1] / 'licenses/rust-std.COPYRIGHT.txt'
    if standard_library.read_bytes() != notice.read_bytes():
        raise SystemExit('Update the Rust standard library notices from the pinned compiler')
    tree = subprocess.check_output(
        ['cargo', 'tree', '--offline', '--locked', '--target', 'wasm32-wasip1',
         '--prefix', 'none', '--edges', 'normal,build'],
        cwd=root, encoding='utf-8',
    )
    # The first line is the plugin itself, covered by its own license.
    packages = {line.split(' (', 1)[0].replace(' v', ' ', 1) for line in tree.splitlines()[1:]}
    notices = (root / 'THIRD_PARTY_LICENSES.txt').read_text(encoding='utf-8')
    inventory = set(re.findall(r'(?m)^([\w-]+ \S+)\n  Declared license:', notices))
    if packages != inventory:
        raise SystemExit(f'Dependency notices differ from the WASM build: {sorted(packages ^ inventory)}')


def build(root: Path, name: str) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true',
                        help='Require rebuilt bytes to match existing bundled copies')
    options = parser.parse_args()
    if options.check:
        check_sources(root)
    cargo_home = Path(os.environ.get('CARGO_HOME', Path.home() / '.cargo')).resolve()
    environment = os.environ.copy()
    # The encoded form preserves paths containing spaces without shell parsing.
    environment['CARGO_ENCODED_RUSTFLAGS'] = '\x1f'.join([
        f'--remap-path-prefix={root}=/src',
        f'--remap-path-prefix={cargo_home}=/cargo',
    ])
    subprocess.run(['cargo', 'build', '--locked', '--release', '--target', 'wasm32-wasip1',
                    '--target-dir', str(root / 'target')],
                   cwd=root, env=environment, check=True)
    filename = name + '.wasm'
    artifact = root / 'target/wasm32-wasip1/release' / filename
    data = artifact.read_bytes()
    print(hashlib.sha256(data).hexdigest() + '  ' + str(artifact))
    if options.check:
        check_inventory(root)
        for copy in (root / filename, root.parents[1] / 'plugins' / filename):
            if not copy.is_file() or copy.read_bytes() != data:
                raise SystemExit(f'Missing or different WASM at {copy}. Review the source and pins.')
            print(f'Rebuild matches {copy}')
