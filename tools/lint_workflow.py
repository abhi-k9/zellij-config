#!/usr/bin/env python3
"""Run the pinned Linux AMD64 actionlint artifact without archive path extraction.

CI invokes this on its Linux lint runner. The hash selects the executable; this
helper does not install system-wide tooling or choose artifacts for other OSes.
"""
import hashlib
import io
from pathlib import Path
import subprocess
import tarfile
import tempfile

from zjconfig.common import ConfigError, read_json
from zjconfig.network import fetch_bytes


def main():
    root = Path(__file__).resolve().parents[1]
    pin = read_json(root / 'ci-tools.json')['actionlint']
    archive = fetch_bytes(pin['url'], 32 * 1024 * 1024)
    if hashlib.sha256(archive).hexdigest() != pin['sha256']:
        raise ConfigError('actionlint archive checksum mismatch')
    with tempfile.TemporaryDirectory(prefix='zj-actionlint-') as directory:
        binary = Path(directory) / 'actionlint'
        # Copy the one expected member to our own path in the temporary directory.
        with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as bundle:
            member = bundle.getmember('actionlint')
            if not member.isfile() or member.size > 32 * 1024 * 1024:
                raise ConfigError('Invalid actionlint archive member')
            binary.write_bytes(bundle.extractfile(member).read())
        binary.chmod(0o700)
        return subprocess.call([str(binary)], cwd=root)


if __name__ == '__main__':
    raise SystemExit(main())
