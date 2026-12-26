# Contributing to the Zellij config

[Home](../README.md) · [Local checks](#run-the-checks-from-a-fresh-checkout) ·
[Code and tests](#find-the-code-and-tests-for-a-change) · [CI](#which-checks-run-on-github) ·
[Release checklist](#release-checklist)

## Run the checks from a fresh checkout

Clone into a development directory. The Python helpers use the standard library
and run on Python 3.10 or newer. On Windows, use `python` for `python3` in the
examples below.

```sh
git clone https://github.com/abhi-k9/zellij-config.git
cd zellij-config
python3 tools/manage.py check --static
```

- [ ] Expect a success line covering inventory, KDL pins, checksums, licenses,
  generated docs, links, HTML and Python syntax. `Static checks only` means
  Zellij parsing still needs the full check below.
- [ ] For docs, [run Markdown lint](#run-the-linters). Follow changed links
  to the intended heading. For HTML sheets, check that the changed content
  fits in a browser and in print preview.

For full validation, put the [tested Zellij](../VERSIONS.md) on PATH or
[select an isolated binary](INSTALLATION_OPTIONS.md#use-a-pinned-zellij-executable).

```sh
python3 tools/manage.py check
python3 -m unittest discover -s tests -v
```

- [ ] The first command should also report successful Zellij validation
  of the config, both presets, layout and swap pairs and the example theme.
  It checks any local preferences too. `./check.sh` runs the same check on Unix.
- [ ] The test summary should say `OK`. Review any `skipped` entries.
  Confirm tests for other shells or platforms run in [native CI](#which-checks-run-on-github).

For a quick KDL check, run `zellij --config-dir . setup --check` or
`zellij --config-dir . --layout dev setup --check`. Unknown options can pass
parsing. Compare names with `zellij setup --dump-config` and test behavior in
a new session. A `configure --dry-run` validates the proposed preference
changes with the Python KDL reader. An `install --dry-run` only previews
the installation plan. Neither invokes Zellij.

The optional [pre-commit hook](../hooks/pre-commit) runs the full repository
check against an export of staged files. Enable it with
`git config core.hooksPath hooks` if you want this check on each commit.

## Run the linters

Use a Python virtual environment for Ruff and rumdl. Install
ShellCheck and HTML Tidy on PATH.

```sh
python3 -m pip install --only-binary=:all: --require-hashes -r requirements-dev.txt
rumdl check README.md VERSIONS.md THIRD_PARTY_NOTICES.md docs/*.md
python3 -m ruff check tools tests
shellcheck -s sh setup.sh check.sh hooks/pre-commit launcher/zj
python3 tools/lint_workflow.py
```

The pinned actionlint downloader requires Linux AMD64 and network access.
On other platforms, install actionlint separately and run it against
[the workflow](../.github/workflows/check.yml). Run `tidy -q -e` on each HTML
sheet.

- [ ] Markdown lint, Ruff, ShellCheck and actionlint exit successfully.
  Some print nothing when there are no findings.
- [ ] Review Tidy warnings. CI accepts status 0 or 1. Status 2 means errors.

## Measure launcher startup

On Linux or macOS, run `python3 tools/benchmark_startup.py` from a checkout.
The [benchmark](../tools/benchmark_startup.py) uses the Unix wrapper, a
private copy of the shipped config and a temporary cache. It runs offline
and substitutes the `true` executable at the point where Zellij would start.

- [ ] Expect four median times in milliseconds for help, pane search,
  the default layout and the optional bar. Each uses 15 new processes
  after one warm-up. The bar measurement includes local verification.
- [ ] Compare revisions on the same machine with the same Python version.
  These timings exclude native startup, rendering and permission prompts.
  Use the [terminal checks](../tools/smoke_terminal.py) to exercise actual sessions.
- [ ] Review the Linux CI timings as a trend. They have no speed threshold.
  The [startup tests](../tests/test_configuration.py) check for unnecessary
  imports in a fresh interpreter on each platform.

## Update a shortcut

The [shortcut catalogue](../tools/zjconfig/shortcuts.py) feeds `zj keys`, the
quick-start table and the searchable HTML sheet. Each entry names its mode,
key alternatives, expected Zellij action and optional search terms.
Use `quick=True` for the short list and `custom=True` for a repository binding.

- [ ] Check the intended mode in `zellij setup --dump-keybinds default`.
  For custom bindings, edit [config.kdl](../config.kdl). Update the catalogue
  and any affected hints in [zjstatus](../layouts/zjstatus.kdl).
- [ ] Run `python3 tools/manage.py shortcuts`. Review the generated sections
  between the shortcut markers. Leave the markers in place.
- [ ] Run `python3 tools/manage.py check`. Static checks compare both guides
  and custom bindings, including short bar hints and their previews. Full checks also compare the listed actions and mode
  prefixes with the selected executable’s preset. Personal remaps are outside
  this comparison.
- [ ] Compare `zj keys close pane` and `zj keys close tab`. Try the [browser checklist](../cheatsheets/verification-checklist.html#item-16)
  and the live search in a new session. Verify each gives the intended sequence.

## Test the offline shortcut sheet

Run `python3 tools/smoke_browser.py` on Linux with Chrome or Chromium
installed. CI uses the runner’s existing Chrome. The test makes a disposable
copy of the local files and loads [browser assertions](../tests/browser.js)
after the page scripts. It needs no Node installation or web server.

- [ ] Expect three passes covering narrow and wide windows, dark mode,
  exact keys, numbered tabs, aliases, filtering and keyboard controls.
  The third pass checks the fallback table with the search script omitted.
- [ ] Keep query normalization in [keys.js](../cheatsheets/keys.js) and
  [shortcuts.py](../tools/zjconfig/shortcuts.py) aligned. Add queries, ordered
  key sequences and expected action text to [the shared test cases](../tests/shortcut_cases.json).
  The [CLI tests](../tests/test_shortcuts.py) and temporary browser page use
  the same examples. The published sheet works offline without the test file.
- [ ] Check print preview and scripting-disabled behavior using the
  [display checklist](../cheatsheets/verification-checklist.html#item-16).

## Try a layout change

For a new shipped layout, register the name and description in the
[layout catalogue](../tools/zjconfig/layouts.py). Include both the layout
and swap files. The [inventory test](../tests/test_configuration.py)
independently checks the expected names and plugin choices. Personal layout
files need no catalogue entry. An edit that adds a plugin to a compact
layout still triggers verification of managed pins.

Open [layouts/default.kdl](../layouts/default.kdl) and change the second tab's
name from `shell` to `scratch`. Run the full check again. From a terminal outside
Zellij, start a fresh session in the checkout using an unused session name.

```sh
./launcher/zj --config ./config.kdl --config-dir . -s layout-review -n default
```

On Windows, run `.\launcher\zj.cmd --config .\config.kdl --config-dir . -s layout-review -n default`.
The explicit file and directory keep the example pointed at this checkout even
if your terminal already selects another config.

- [ ] The second tab should now read `scratch`. Start a new session for each
  revision because a running session uses its startup snapshot.
- [ ] If you changed the bar or pane arrangements, cycle the companion
  [swap layouts](../layouts/default.swap.kdl) with **Alt+[** and **Alt+]**.
  Check that the intended bar and panes remain visible.
- [ ] If this was only a test, rename `scratch` back to `shell`. Check
  `git diff -- layouts/default.kdl` to confirm the example edit is gone.

## Follow a launch through the code

1. The platform wrapper in `launcher/` locates the Python helper and forwards
   the argument list. Both the checkout and installed launchers reach
   `zjconfig.cli.main` through `manage.py`. Shell wrappers pass native arguments
   after `launch --`, so the helper can skip the management parser. The optional
   PowerShell script uses a small parser for its encoded argument list. [Unix wrapper](../launcher/zj) · [CLI dispatch](../tools/zjconfig/cli.py)
2. `launcher.launch` routes local commands to [diagnostics](../tools/zjconfig/diagnostics.py),
   [shortcuts](../tools/zjconfig/shortcuts.py) and [release notices](../tools/zjconfig/updates.py).
   The session list is a direct alias for Zellij’s `list-sessions`. For native
   commands it asks `arguments.starts_session` whether the invocation might start a
   session. The root option reader stops at a subcommand so, for example,
   `attach -c` retains its native meaning. [Launcher](../tools/zjconfig/launcher.py) · [Argument reader](../tools/zjconfig/arguments.py)
3. Launch and inspection share `runtime.resolve_launch`. It selects settings,
   resources, layout and plugin pins without writing files. Only `runtime.prepare`
   publishes snapshots and acquires verified plugins. The [HTTPS client](../tools/zjconfig/network.py)
   loads for downloads or release checks. The compact layouts need neither. [Runtime](../tools/zjconfig/runtime.py) · [Plugin acquisition](../tools/zjconfig/plugin_files.py)
4. To see which files your launch would select, run
   `./launcher/zj doctor --config ./config.kdl --config-dir .`. On Windows use
   `.\launcher\zj.cmd doctor --config .\config.kdl --config-dir .`. This reports
   the executable, source config, layout paths and plugin cache.

## Find the code and tests for a change

| Change | Start here | Check your change |
| --- | --- | --- |
| Shared keys, theme or tabs | [config.kdl](../config.kdl), [themes](../themes/) and [layouts](../layouts/) | Run the full check and try the binding or layout in a fresh session. |
| Local preference | [CLI flags](../tools/zjconfig/cli.py), [presets and rendering](../tools/zjconfig/preferences.py) and [KDL source spans](../tools/zjconfig/kdl.py) | [Preference tests](../tests/test_preferences.py) cover rendered values. [Configuration tests](../tests/test_configuration.py) exercise them through the CLI. |
| Platform or argument handling | [Wrappers](../launcher/) and [root option reader](../tools/zjconfig/arguments.py) | [Wrapper tests](../tests/test_entrypoints.py), [path precedence](../tests/test_portability.py) and [subcommand arguments](../tests/test_concurrency_and_arguments.py) |
| Install, restore or copy launchers | [Installer](../tools/zjconfig/install.py) stages the tree, validates it and publishes it under the target lock. [Filesystem primitives](../tools/zjconfig/common.py) implement the locks and file replacement. | [Regression fixtures](../tests/test_regressions.py) exercise recovery, and [concurrency tests](../tests/test_concurrency_and_arguments.py) run competing writers. |
| Change a plugin or Zellij pin | [versions.json](../versions.json) supplies the pins. The [updater](../tools/zjconfig/versions.py) generates `VERSIONS.md` and `plugins.sha256`. | Follow the [upgrade guide](../VERSIONS.md) and run the full check. |

To iterate on one area, use unittest discovery with a filename pattern, for
example `python3 -m unittest discover -s tests -p "test_preferences.py" -v`.

## Which checks run on GitHub

Every run checks the repository inventory, hashes, generated references,
links and syntax with `check --static`, alongside the lint job and [browser checks](#test-the-offline-shortcut-sheet).

| Changes | Additional checks |
| --- | --- |
| Only `README.md`, `docs/*.md` or the HTML and CSS in `cheatsheets/` | None |
| Any other change | Real Zellij and regression tests on Linux, macOS and Windows with Python 3.10 and 3.15, including launcher measurements and the terminal smoke test on Linux 3.15 |

The [workflow](../.github/workflows/check.yml) checks the whole feature branch
against its common ancestor with the default branch. For a pull request it
compares the tested merge with the base. For the default branch it checks
the whole push. Renames count on both paths. An unknown or empty comparison,
a tag or **Run workflow** selects all checks. The live network test still
requires the manual `network_smoke` option.

macOS tests use Intel for Python 3.10 and Apple Silicon for Python 3.15.
This exercises both pinned Mac binaries and spreads jobs across runner pools.

The Linux 3.15 job supplies Fish and zsh so the suite can run bare `zj`
and the setup wrapper in both shells and Bash. Other Unix runners skip
individual shell tests if the shell is missing. Windows runners check
bare `zj` in Windows PowerShell, PowerShell 7 and Command Prompt.

The [Linux terminal smoke test](../tools/smoke_terminal.py)
runs in disposable offline sessions. It covers native quit and cancellation,
both detach paths, reattachment to the same shell, locking, keybinding
search, panes, tabs and the optional bar’s permission prompt, mode hints,
resizing, duplicate and Unicode names, swaps and combined state indicators.
Use the [terminal checklist](../cheatsheets/verification-checklist.html)
for host-specific input, clipboard, fonts and recovery.

## Release checklist

- [ ] Review `git ls-files` and `git diff --check`. Exclude local settings,
  backups, credentials, build directories and machine-specific paths.
- [ ] Run `python3 tools/manage.py versions check`. Compare host and plugin
  releases, checksums, supported platforms and permissions. Review the pinned wheel hashes in
  [requirements-dev.txt](../requirements-dev.txt) against PyPI before changing tools.
- [ ] Compare the [zjstatus notice](../licenses/zjstatus.txt) with the tagged
  upstream license. Review changed terms before distributing new bytes.
- [ ] For a new plugin release, review its tagged dependency list, licenses
  and source availability. Refresh the [dependency notices](../licenses/zjstatus-dependencies.txt),
  including the release tag and binary hash. Record the notice file’s SHA-256
  as `dependency_notice_sha256` in `versions.json`. Checks and setup reject
  stale or incomplete notices.
- [ ] Compare active settings and keys to `zellij setup --dump-config` and
  `zellij setup --dump-keybinds default`. Check each layout with its swap file.
  Update the guides, cheat sheets and [terminal checklist](../cheatsheets/verification-checklist.html).
- [ ] Run the repository check, regression suite and linters above. On Linux,
  run `python3 tools/smoke_terminal.py` with the selected Zellij.
  Inspect the native CI results and record any untested terminal behavior.
