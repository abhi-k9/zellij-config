# Contributing to the Zellij config

[Home](../README.md) · [Local checks](#run-the-checks-from-a-fresh-checkout) ·
[Code and tests](#find-the-code-and-tests-for-a-change) · [CI](#which-checks-run-on-github) ·
[Plugin builds](#rebuild-and-publish-a-bundled-plugin) · [Release checklist](#release-checklist)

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

For Markdown, install the locked Node dependencies and run the first block
from the checkout. CI uses Node.js 24.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run lint:markdown
```

For the remaining checks, use a Python virtual environment and install
ShellCheck and HTML Tidy on PATH.

```sh
python3 -m pip install --only-binary=:all: --require-hashes -r requirements-dev.txt
python3 -m ruff check tools tests plugin-sources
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

## Try a layout change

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
   `zjconfig.cli.main` through `manage.py`. [Unix wrapper](../launcher/zj) · [CLI dispatch](../tools/zjconfig/cli.py)
2. `launcher.launch` handles `doctor` and update checks itself. For native
   commands it asks `runtime.needs_plugins` whether the invocation might start a
   session. The root option reader stops at a subcommand so, for example,
   `attach -c` retains its native meaning. [Launcher](../tools/zjconfig/launcher.py) · [Argument reader](../tools/zjconfig/arguments.py)
3. On session startup, `runtime.prepare` matches active plugin aliases to the
   adjacent version manifest and reads local preferences. When either needs
   processing, it prepares a private snapshot and passes its path to Zellij.
   Each managed plugin is verified against its pin. [Runtime](../tools/zjconfig/runtime.py) · [Plugin acquisition](../tools/zjconfig/plugin_files.py)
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
| Bundled plugin source | [Quit dialog](../plugin-sources/confirm-quit/README.md) · [Monocle](../plugin-sources/monocle/README.md) | [Rebuild and compare both copies](#rebuild-and-publish-a-bundled-plugin), then run the plugin’s manual checks. |

To iterate on one area, use unittest discovery with a filename pattern, for
example `python3 -m unittest discover -s tests -p "test_preferences.py" -v`.

## Which checks run on GitHub

Every run checks the repository inventory, hashes, generated references,
links and syntax with `check --static`, alongside the lint job.

| Changes | Additional checks |
| --- | --- |
| Only `README.md`, `docs/*.md` or `cheatsheets/*.html` | None |
| Config, layouts, themes, launchers, setup, hooks, tools or tests | Real Zellij and regression tests on Linux, macOS and Windows with Python 3.10 and 3.14, including the terminal smoke test on Linux 3.14 |
| Other paths, including plugin sources, artifacts, version pins and CI | All of the above plus independent, parallel rebuilds of both bundled plugins |

The [workflow](../.github/workflows/check.yml) checks the whole feature branch
against its common ancestor with the default branch. For a pull request it
compares the tested merge with the base. For the default branch it checks
the whole push. Renames count on both paths. An unknown or empty comparison,
a tag or **Run workflow** selects all checks. The live network test still
requires the manual `network_smoke` option.

The [Linux terminal smoke test](../tools/smoke_plugin_compatibility.py)
runs in a disposable offline environment. It exercises Monocle search and
mouse input, a Multitask pipeline, zjstatus, first-use approval, cancellation
and affirmative Quit for both plugin styles, and native dialog cancellation.
Use the [terminal checklist](../cheatsheets/verification-checklist.html)
for host-specific input, clipboard, fonts and recovery.

## Rebuild and publish a bundled plugin

The [quit dialog](../plugin-sources/confirm-quit/README.md) and
[Monocle](../plugin-sources/monocle/README.md) share a [build helper](../plugin-sources/build_plugin.py).
Changing the Zellij pin leaves their SDK and dependency locks unchanged.
Review both when upgrading. The [release updater](../VERSIONS.md) skips
these source builds.

Install Python 3.10+ and Rust via rustup. Each plugin’s `rust-toolchain.toml`
selects Rust 1.100.1 and `wasm32-wasip1`. From the repository root,
run the check for the plugin you changed.

```sh
python3 plugin-sources/confirm-quit/build.py --check
python3 plugin-sources/monocle/build.py --check
```

The builder uses a locked release build, normalizes source and Cargo cache
paths and prints the SHA-256 of the WASM under the plugin’s
`target/wasm32-wasip1/release/` directory. Check mode compares it with
**both** committed copies. It also checks MPL archives against `Cargo.lock`
and `SHA256SUMS`, the dependency notices against the WASM dependency tree
including build dependencies, and the Rust notices against the pinned compiler.

For a deliberate change, publish in two commits so the config can name an
immutable artifact without referring to its own commit ID.

- [ ] Build without `--check`. Review the source, lockfile, toolchain, licenses,
  [notices and source archives](../THIRD_PARTY_NOTICES.md). Copy the rebuilt
  WASM beside the plugin’s `build.py` and commit those inputs and that copy.
- [ ] Copy the same bytes to `plugins/`. Point `versions.json` and the alias in
  `config.kdl` at the first commit and artifact path. Record the new digest,
  refresh deployment notices and regenerate `VERSIONS.md` and `plugins.sha256`
  using the [generator functions](../tools/zjconfig/versions.py).
- [ ] Run `build.py --check` for the changed plugin. Expect the SHA-256
  and artifact path with no mismatch. Run the full repository checks and
  [test the plugin](../cheatsheets/verification-checklist.html) on the selected host.
  Review the diff, commit the integration changes and push both commits together.

## Release checklist

- [ ] Review `git ls-files` and `git diff --check`. Exclude local settings,
  backups, credentials, build directories and machine-specific paths.
- [ ] Run `python3 tools/manage.py versions check`. Compare host and plugin
  releases, checksums, supported platforms and permissions. Check both Rust
  lockfiles against RustSec for the WASM target and run `npm audit`.
- [ ] Rebuild both plugins with `build.py --check`. Check the vendored patch
  against its upstream commit and review changed license terms and notices.
- [ ] Compare active settings and keys to `zellij setup --dump-config` and
  `zellij setup --dump-keybinds default`. Check each layout with its swap file.
  Update the guides, cheat sheets and [terminal checklist](../cheatsheets/verification-checklist.html).
- [ ] Run the repository check, regression suite and linters above. On Linux,
  run `python3 tools/smoke_plugin_compatibility.py` with the selected Zellij.
  Inspect the native CI results and record any untested terminal behavior.
