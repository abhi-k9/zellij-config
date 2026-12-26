#!/usr/bin/env python3
"""Run offline keyboard and search checks in the Linux runner's existing Chrome."""
from html import escape
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def fixture(directory: Path, interactive: bool) -> Path:
    """Instrument only the disposable page. The shipped JS and CSS run unchanged."""
    sheets = ROOT / 'cheatsheets'
    for name in ('keys.js', 'reference.css'):
        shutil.copyfile(sheets / name, directory / name)
    shutil.copyfile(ROOT / 'tests/browser.js', directory / 'browser.js')
    html = (sheets / 'zellij-cheatsheet.html').read_text(encoding='utf-8')
    if not interactive:
        html = html.replace('<script src="keys.js" defer></script>', '')
    mode = 'interactive' if interactive else 'static'
    # Embed the CLI fixtures only in the throwaway page. Local files cannot
    # rely on fetch() for a sibling JSON file under browser origin rules.
    cases = json.loads((ROOT / 'tests/shortcut_cases.json').read_text(encoding='utf-8'))
    probe = f'<script src="browser.js" data-test="{mode}" data-cases="{escape(json.dumps(cases))}" defer></script>'
    page = directory / 'index.html'
    page.write_text(html.replace('</head>', probe + '</head>'), encoding='utf-8')
    return page


def main():
    chrome = shutil.which('google-chrome') or shutil.which('chromium')
    if not chrome:
        raise SystemExit('Install Chrome or Chromium to run the browser checks.')
    for width, dark, interactive in [(375, False, True), (1280, True, True), (375, False, False)]:
        with tempfile.TemporaryDirectory(prefix='zj-browser-') as temp:
            directory = Path(temp)
            page = fixture(directory, interactive)
            # dump-dom waits for deferred scripts. No server, driver or timing sleeps.
            args = [chrome, '--headless', '--dump-dom', '--disable-background-networking',
                    '--no-first-run', f'--user-data-dir={directory / "profile"}', f'--window-size={width},900']
            if dark:
                args.append('--force-dark-mode')
            result = subprocess.run([*args, page.as_uri()], capture_output=True, timeout=45,
                                    encoding='utf-8', errors='replace')
            if result.returncode or 'data-browser-test="passed"' not in result.stdout:
                title = result.stdout.partition('<title>')[2].partition('</title>')[0]
                raise SystemExit(f'Browser check failed at {width}px: {title}\n{result.stderr[-1000:]}')
            print(f'Browser checks passed at {width}px (dark={dark}, interactive={interactive})')


if __name__ == '__main__':
    main()
