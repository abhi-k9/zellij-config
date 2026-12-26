#!/usr/bin/env python3
"""Measure the Unix launcher through handoff, without creating Zellij sessions."""
from pathlib import Path
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = (['--help'], ['keys', 'close', 'pane'], [], ['-n', 'zjstatus'])


def main():
    # The real wrapper and plugin verification run. Only Zellij is replaced,
    # so native rendering, plugin permissions and shell startup are excluded.
    stub = shutil.which('true')
    if os.name != 'posix' or not stub:
        raise SystemExit('Run on Unix with the true executable on PATH.')
    with tempfile.TemporaryDirectory(prefix='zj-bench-') as temp:
        config = Path(temp) / 'config'
        config.mkdir()
        for name in ('config.kdl', 'versions.json'):
            shutil.copyfile(ROOT / name, config / name)
        for name in ('layouts', 'plugins'):
            shutil.copytree(ROOT / name, config / name)
        env = dict(os.environ, ZELLIJ_CONFIG_DIR=str(config), ZELLIJ_CONFIG_FILE=str(config / 'config.kdl'),
                   ZJ_PYTHON=sys.executable, ZJ_ZELLIJ_BIN=stub, ZJ_OFFLINE='1', ZJ_STATE_DIR=str(Path(temp) / 'state'),
                   PYTHONPYCACHEPREFIX=str(Path(temp) / 'bytecode'))
        env.pop('PYTHONDONTWRITEBYTECODE', None)
        print('Offline launcher median in ms, 15 fresh processes after one warm-up per command')
        for args in COMMANDS:
            samples = []
            for _ in range(16):
                start = perf_counter()
                subprocess.run([ROOT / 'launcher/zj', *args], env=env, cwd=ROOT,
                               stdout=subprocess.DEVNULL, timeout=30, check=True)
                samples.append(1000 * (perf_counter() - start))
            print(f"{statistics.median(samples[1:]):7.1f}  zj {' '.join(args)}".rstrip())


if __name__ == '__main__':
    main()
