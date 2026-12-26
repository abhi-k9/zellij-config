# Installation options

For most users, [install Zellij with a package manager and use the Git checkout](INSTALL.md).
To retire old manual copies, follow the [migration and cleanup guide](MIGRATE.md).
The options below are independent. Pick the one that matches your goal.

| I want to… | Use | What changes |
| --- | --- | --- |
| Keep my current config and try this one | [Custom directory](#custom-config-directory) | Only the new checkout and launcher state |
| Keep a source checkout and install a validated copy elsewhere | [Deploy a separate copy](#deploy-a-separate-copy) | Target config and, by default, copied launchers |
| Put `zj` on PATH without changing my config | [Standalone launcher](#standalone-launcher-helpers) | Wrappers and their Python helpers only |
| Test the exact Zellij version used by CI | [Pinned executable](#use-a-pinned-zellij-executable) | A binary in a separate directory and a temporary override |

## Start from a separate checkout

Check [Git and Python](INSTALL.md#1-before-you-clone) first. If you already have
a source checkout, use it. Otherwise, from a directory **outside** your active
config, run these commands in Bash, zsh, fish, PowerShell or Command Prompt.

```sh
git clone https://github.com/abhi-k9/zellij-config.git zellij-config
cd zellij-config
```

Run the examples from this folder. To launch, deploy or restore, you also need
[Zellij](INSTALL.md#1-before-you-clone). On Windows, substitute `python`
for `py -3` if needed. Use the full checkout for management commands, even
after installing copies.

- [ ] Run `git rev-parse --show-toplevel`. It prints the source checkout.
  You should see `tools/manage.py` and `config.kdl` there. For a deployment,
  keep this folder separate from the destination.

## Custom config directory

From the [separate checkout](#start-from-a-separate-checkout), try this config
without adding a launcher to PATH or changing your default config.
Specifying both paths overrides existing config environment variables for
this launch. The launcher’s own location never selects the config.
Run one line at a time, stopping after `doctor` to check the paths.

**Bash, zsh or fish**

```sh
./launcher/zj doctor --config ./config.kdl --config-dir .
./launcher/zj --config ./config.kdl --config-dir . -s config-test -n default
```

**PowerShell or Command Prompt**

```bat
.\launcher\zj.cmd doctor --config .\config.kdl --config-dir .
.\launcher\zj.cmd --config .\config.kdl --config-dir . -s config-test -n default
```

- [ ] The first command shows **Source config** and **Layout source directory**
  inside the trial checkout. If either points elsewhere, check your working
  directory and [KDL overrides](CONFIGURATION.md#file-and-directory-overrides).
- [ ] The second command opens `config-test` with `main` and `shell` tabs.
  Press **Ctrl+o**, then **d** to return to the original prompt.

To launch from other projects, add this checkout’s `launcher/` to PATH and
set `ZELLIJ_CONFIG_DIR` to the checkout’s absolute path, or pass that path
with `--config-dir` on each launch. A preexisting `ZELLIJ_CONFIG_FILE`
[still takes precedence](CONFIGURATION.md#config-directory-selection) unless
you pass `--config` too.

[Update](INSTALL.md#update-the-checkout) or [roll back](INSTALL.md#roll-back-a-checkout-update)
with Git. To end the trial, launch without the selectors. Undo any PATH
or environment changes you chose to persist.

## Deploy a separate copy

Run setup from the [source checkout](#start-from-a-separate-checkout) to install
a copy that stays unchanged when you pull. The checkout and target directory
must be separate. Neither can contain the other. By default setup uses
`ZELLIJ_CONFIG_DIR` or the [platform config folder](CONFIGURATION.md#config-directory-selection).
`ZELLIJ_CONFIG_FILE` does not change the installation target.

| Action | Bash, zsh or fish | PowerShell or Command Prompt |
| --- | --- | --- |
| Preview the target without writing | `./setup.sh --dry-run` | `py -3 tools/manage.py install --dry-run` |
| Install or update | `./setup.sh` | `py -3 tools/manage.py install` |
| Require local plugin files (no online recovery) | `./setup.sh --offline` | `py -3 tools/manage.py install --offline` |

For a custom target, append `--config-dir "../zellij-live"` to **both**
preview and install. This puts `zellij-live` next to the checkout.

Setup verifies the bundled bar first. It contacts the release host only
if that copy is missing or damaged. Use `--offline` to forbid recovery
downloads during installation. `ZJ_OFFLINE` controls launcher commands.

- [ ] Run **Preview** first. The `Would stage, validate and install into`
  line names the intended target. The preview creates no files. Stop if it
  points to a config you want to keep untouched.
- [ ] Choose **one** install row. Expect `zjstatus: verified`
  and `Installed and verified` with the same target. If replacing an existing
  folder, save the printed backup path for [restore](#restore-a-deployment).

Setup installs a verified local copy of the optional bar and checks the staged
config and layouts with Zellij. It replaces shipped files, preserves
unrelated files and keeps the **target’s** local preferences.

By default setup also copies the launcher. Use `--bin-dir` to choose a
different launcher folder, or `--no-launcher` to install only the config.
[Add the launcher folder to PATH](#use-the-copied-launcher) and
[verify the active paths](INSTALL.md#4-verify-and-start). With `--no-launcher`,
use an existing launcher or plain `zellij` if you don’t need JSON preferences.

- [ ] If using `zj`, run `zj doctor`. For the custom example, run
  `zj doctor --config-dir "../zellij-live"` from the source checkout.
  **Source config** should be the installed `config.kdl`. If a file
  override wins, add `--config "../zellij-live/config.kdl"` to both commands.
- [ ] Launch with the same selectors, for example
  `zj --config-dir "../zellij-live" -s deploy-test -n default`.
  Look for the two default tabs. From another directory use an absolute path.

**Update** the [source checkout](INSTALL.md#update-the-checkout), then repeat
the setup command with your original options. Save
[local preferences](GENERALIZATION.md#save-choices-outside-shared-kdl)
in the target to keep them across updates.

### Deployment cleanup

Setup removes an obsolete WASM file from the staged copy only when the
previous ledger, local config path and checksum agree. It keeps modified,
unrecognized and linked files. Check the saved backup before manually moving
any leftovers. Older licenses lack recorded hashes, so keep them with any
corresponding binaries. Leave recovery caches and backups in place.

### Restore a deployment

Restoring works offline without `--offline`. Setup checks the saved plugin
inventory against its own hashes, including releases with additional plugins.
A modified, missing or linked recorded binary can block restore. Inspect the
backup before repairing it from a trusted matching revision.

Restore validates the newest snapshot and replaces the **entire target**,
including its local preferences.
Running it twice can bring back the version you just replaced. A first
install into a missing folder has no earlier snapshot. In that case, move
the new directory aside to undo the install.

- [ ] Before restoring, save any changes you want to keep. Inspect the
  [newest snapshot](CONFIGURATION.md#deployment-snapshots-and-locks) beside
  the target. For recent backups, look inside `tree/`. Identify a file or setting that should come back.

From the source checkout, add the **same** `--config-dir` path you used
for installation. Omit `--offline` because restore uses local files.

| Bash, zsh or fish | PowerShell or Command Prompt |
| --- | --- |
| `./setup.sh --restore` | `py -3 tools/manage.py install --restore` |

- [ ] Check that `Restoring snapshot` names the expected backup and
  `Restored` names your target. Save the new backup path for the outgoing copy.
- [ ] Check the file or setting you identified above in the restored folder.
  Start a fresh session through that config to confirm the change took effect.

Restore leaves the [source checkout](INSTALL.md#roll-back-a-checkout-update),
[external launchers](#standalone-launcher-helpers) and
[Zellij executable](INSTALL.md#update-or-revert-zellij) alone. Helpers installed
inside the target follow its snapshot. See [backup and recovery details](CONFIGURATION.md#recovery-and-backups)
if validation fails or setup was interrupted.

## Standalone launcher helpers

Run setup with `--launcher-only` from the [source checkout](#start-from-a-separate-checkout)
to copy `zj`, `zj.cmd` and `zj-pwsh.ps1` and create the adjacent `.zellij-config/`
helper directory. Only Python 3.10+ is required to copy them. Running sessions
still requires Zellij. The copies use [normal config selection](CONFIGURATION.md#config-directory-selection)
and leave your config untouched.

| Shell | Install or refresh |
| --- | --- |
| Bash, zsh or fish | `./setup.sh --launcher-only` |
| PowerShell or Command Prompt | `py -3 tools/manage.py install --launcher-only` |

- [ ] Append `--dry-run` to preview the launcher folder. To choose a sibling
  directory, use `--bin-dir "../zj-bin"` for both preview and installation.
- [ ] Run without `--dry-run`. Look for `Installed launcher helpers` and
  check for `.zellij-config/manage.py` under the printed directory. If setup
  reports an unrelated launcher, choose another bin directory before
  [adding it to PATH](#use-the-copied-launcher).

A refresh removes a previous `zj.ps1` only if it matches a shipped version
and both Windows launchers install successfully. If setup keeps a custom
script, use `zj.cmd` explicitly or put a clean bin directory first on PATH.

[Update](INSTALL.md#update-the-checkout) or [roll back](INSTALL.md#roll-back-a-checkout-update)
the checkout, then repeat `--launcher-only` with the same bin directory.
Config restore leaves external helpers in place. To remove them,
[identify and uninstall the copied launcher files](MIGRATE.md#6-uninstall-old-manual-copies).

### Use the copied launcher

If setup copied launchers, add the directory it printed to PATH.
For the defaults, use the line for your shell below. Substitute your own
directory if you passed `--bin-dir`.

| Shell | Make the copy available now |
| --- | --- |
| Bash or zsh | `export PATH="$HOME/.local/bin:$PATH"` |
| fish | `fish_add_path --path "$HOME/.local/bin"` |
| PowerShell | `$env:Path = "$env:LOCALAPPDATA\Programs\zellij-config\bin;$env:Path"` |
| Command Prompt | `set "PATH=%LOCALAPPDATA%\Programs\zellij-config\bin;%PATH%"` |

For [future terminals](INSTALL.md#keep-the-commands-available-in-new-terminals),
save this bin directory in place of the checkout’s `launcher/` entry.

- [ ] Repeat the [launcher lookup](INSTALL.md#check-the-clone-and-launcher)
  in a new terminal. The first match should be in the copied bin directory.
- [ ] If you have Zellij and a config installed, `zj doctor` should still
  show your chosen executable and config. The helper copy leaves these choices alone.

## PowerShell script equivalents

Use `zj` for everyday commands, including `zj --check-updates`. On Windows
it runs `zj.cmd` with the usual Command Prompt quoting rules. If your existing
policy permits scripts, the optional `zj-pwsh.ps1` preserves empty strings
and embedded quotes. It also accepts the older `-CheckUpdates` switch.

If scripts are allowed, `.\setup.ps1` calls the same installer as
`py -3 tools/manage.py install`. Its switches are `-DryRun`, `-Offline`,
`-Restore`, `-ConfigDir`, `-BinDir`, `-NoLauncher` and `-LauncherOnly`.
For example, use `.\setup.ps1 -LauncherOnly -DryRun` to preview a helper copy.
The Python commands above and [`zj.cmd`](INSTALL.md#windows-powershell-says-scripts-are-disabled)
work with scripts disabled.

## Use a pinned Zellij executable

Prefer [the platform package](INSTALL.md#1-before-you-clone). If unavailable,
see [upstream options](https://zellij.dev/documentation/installation).
For the exact release in [`versions.json`](../versions.json), run the matching
commands from the checkout. The downloader verifies SHA-256 and **replaces**
any existing `zellij` or `zellij.exe` in the selected directory. Use a new
private directory outside PATH. Downloads cover Linux and macOS on x86-64
and ARM64, and native Windows on x86-64.

| Shell | Download | Select for this terminal |
| --- | --- | --- |
| Bash or zsh | `python3 tools/manage.py install-zellij --bin-dir "$HOME/.local/opt/zellij-test/bin"` | `export ZJ_ZELLIJ_BIN="$HOME/.local/opt/zellij-test/bin/zellij"` |
| fish | Same download as Bash | `set -gx ZJ_ZELLIJ_BIN "$HOME/.local/opt/zellij-test/bin/zellij"` |
| PowerShell | `py -3 tools/manage.py install-zellij --bin-dir "$env:LOCALAPPDATA\Programs\Zellij-test\bin"` | `$env:ZJ_ZELLIJ_BIN = "$env:LOCALAPPDATA\Programs\Zellij-test\bin\zellij.exe"` |
| Command Prompt | `py -3 tools/manage.py install-zellij --bin-dir "%LOCALAPPDATA%\Programs\Zellij-test\bin"` | `set "ZJ_ZELLIJ_BIN=%LOCALAPPDATA%\Programs\Zellij-test\bin\zellij.exe"` |

The override applies to the launcher, setup and validation. From the checkout
you can substitute `./launcher/zj` or `.\launcher\zj.cmd` for `zj`.

- [ ] After the download, check for `zellij` or `zellij.exe` in the new
  test folder. Then run the **Select** command in that same terminal.
- [ ] `zj doctor` should show the test executable. `zj --version` should
  match [the repository version](../VERSIONS.md). Plain `zellij` still uses PATH.
- [ ] Open a fresh terminal without the override. If you had a packaged
  Zellij, `zj doctor` should select it again.

To update this binary, save a copy, then
repeat the download from the updated checkout. To revert, restore the copy
or download from the [previous revision](INSTALL.md#roll-back-a-checkout-update).
When you finish testing, [remove the manual copy](MIGRATE.md#6-uninstall-old-manual-copies)
from the test directory.
