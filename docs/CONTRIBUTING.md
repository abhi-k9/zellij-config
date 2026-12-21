# Contributing to the Zellij config

## Run the checks from a fresh checkout

Clone into a development directory. The Python helpers use the standard library
and run on Python 3.10 or newer. On Windows, use `python` for `python3` in the
examples below.

```sh
git clone https://github.com/abhi-k9/zellij-config.git
cd zellij-config
python3 tools/manage.py check --static
```

The static check verifies the plugin hashes, KDL, generated references and local
documentation links. For the full check, put the Zellij version listed in
[VERSIONS.md](../VERSIONS.md) on your PATH. Then run both commands below.
The first parses the config, layouts, preference presets and theme with Zellij.
The second exercises the Python helpers and platform wrappers. The test runner
prints the reason for each platform-specific skip.

```sh
python3 tools/manage.py check
python3 -m unittest discover -s tests -v
```

## Try a layout change

Open [layouts/default.kdl](../layouts/default.kdl) and change the second tab's
name from `shell` to `scratch`. Run the full check again. From a terminal outside
Zellij, start a fresh session in the checkout using an unused session name.

```sh
./launcher/zj --config ./config.kdl --config-dir . -s layout-review -n default
```

On Windows, run `.\launcher\zj.cmd --config .\config.kdl --config-dir . -s layout-review -n default`.
The explicit file and directory keep the example pointed at this checkout even
if your terminal already selects another config. The second tab should now read
`scratch`. Start a new session for each revision because a running session uses
its startup snapshot. If you change the bar or pane arrangements, check the
companion [default.swap.kdl](../layouts/default.swap.kdl) with **Alt+[** and **Alt+]**.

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
| Change a bundled Rust plugin | Both build scripts use the [shared builder](../plugin-sources/build_plugin.py) and each plugin’s locked dependencies. [Quit dialog](../plugin-sources/confirm-quit/README.md) · [Monocle](../plugin-sources/monocle/README.md) | Run the plugin's `build.py --check` to compare a rebuild to the shipped bytes. For host behavior, see the [Linux terminal smoke test](../tools/smoke_plugin_compatibility.py) and the plugin's manual checks. |

To iterate on one area, use unittest discovery with a filename pattern, for
example `python3 -m unittest discover -s tests -p "test_preferences.py" -v`.
For the lint commands and native CI matrix, see
[validation and debugging](CONFIGURATION.md#validation-and-debugging).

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
