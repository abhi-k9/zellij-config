# Install the Zellij config

Clone this repository into Zellij’s config folder. The clone is your live
config and includes the plugins and launcher. **Skip `setup.sh` and
`setup.ps1`** for this installation. If you already use Zellij, you can
keep your executable.

[Update](#update-the-checkout) · [Roll back an update](#roll-back-a-checkout-update) ·
[Undo installation](#undo-a-direct-installation) · [Other installation options](INSTALLATION_OPTIONS.md)

## 1. Before you clone

Use a terminal outside Zellij. For **WSL**, do everything inside the Linux
distribution, including installing the Linux tools. For **native Windows**,
use PowerShell or Command Prompt in Windows Terminal.

| Tool | Linux, WSL or macOS | Windows |
| --- | --- | --- |
| [Git](https://git-scm.com/downloads) to download and update the files | `git --version` | `git --version` |
| [Python 3.10+](https://www.python.org/downloads/) for the launcher and installer | `python3 --version` | `py -3 --version` or `python --version` |
| [Zellij](https://zellij.dev/documentation/installation) to run sessions | `zellij --version` | `zellij --version` |

Install missing Git or Python first and reopen your terminal. If Windows has
`python` but no `py`, replace `py -3` with `python` throughout. If Zellij is
missing, continue to the clone step. Compare an existing version with
[the release tested here](../VERSIONS.md).

Check the destination below. If you already cloned this repo there, go to
[update](#update-the-checkout). If you see a different config, either
[try this one separately](INSTALLATION_OPTIONS.md#start-from-a-separate-checkout)
or rename the **whole folder** first. Run the backup command only if the folder
exists and the backup name is unused. Verify the rename succeeded before cloning.

| Shell | Config folder | Back up an existing folder |
| --- | --- | --- |
| Bash, zsh or fish | `~/.config/zellij` | `mv "$HOME/.config/zellij" "$HOME/.config/zellij.before-zj"` |
| PowerShell | `$env:APPDATA\Zellij\config` | `Rename-Item -LiteralPath "$env:APPDATA\Zellij\config" -NewName config.before-zj` |
| Command Prompt | `%APPDATA%\Zellij\config` | `ren "%APPDATA%\Zellij\config" config.before-zj` |

These examples assume the standard paths. If you set `ZELLIJ_CONFIG_FILE` or
`ZELLIJ_CONFIG_DIR`, or use an XDG or legacy macOS location, check
[which config wins](CONFIGURATION.md#config-directory-selection) first.

## 2. Clone and add the launcher to PATH

Choose **one** block. Stop if the clone fails. Each block opens the new
checkout and makes the launcher available in this terminal. Keep the whole
folder together, including `tools/` and `plugins/`.

### Linux, WSL or macOS with Bash or zsh

```sh
git clone https://github.com/abhi-k9/zellij-config.git "$HOME/.config/zellij"
cd "$HOME/.config/zellij"
export PATH="$HOME/.config/zellij/launcher:$PATH"
```

### Linux, WSL or macOS with fish

```fish
git clone https://github.com/abhi-k9/zellij-config.git "$HOME/.config/zellij"
cd "$HOME/.config/zellij"
fish_add_path --path "$HOME/.config/zellij/launcher"
```

### Windows PowerShell

```powershell
git clone https://github.com/abhi-k9/zellij-config.git "$env:APPDATA\Zellij\config"
Set-Location "$env:APPDATA\Zellij\config"
$env:Path = "$env:APPDATA\Zellij\config\launcher;$env:Path"
```

### Windows Command Prompt

```bat
git clone https://github.com/abhi-k9/zellij-config.git "%APPDATA%\Zellij\config"
cd /d "%APPDATA%\Zellij\config"
set "PATH=%APPDATA%\Zellij\config\launcher;%PATH%"
```

## 3. Install Zellij if needed

**Already have the Zellij version you want? [Go to step 4](#4-verify-and-start).**

Otherwise, run one block below from the checkout. `install-zellij` downloads
the release in [`versions.json`](../versions.json) and checks its SHA-256.
**Use an empty bin directory** because the command replaces any existing
`zellij` or `zellij.exe` there. It leaves the config and launchers alone.

These downloads cover Linux and macOS on x86-64 and ARM64, and native Windows
on x86-64. See [upstream installation options](https://zellij.dev/documentation/installation)
for other systems.

**Bash or zsh**

```sh
python3 tools/manage.py install-zellij --bin-dir "$HOME/.local/opt/zellij/bin"
export PATH="$HOME/.local/opt/zellij/bin:$PATH"
```

**fish**

```fish
python3 tools/manage.py install-zellij --bin-dir "$HOME/.local/opt/zellij/bin"
fish_add_path --path "$HOME/.local/opt/zellij/bin"
```

**PowerShell**

```powershell
py -3 tools/manage.py install-zellij --bin-dir "$env:LOCALAPPDATA\Programs\Zellij\bin"
$env:Path = "$env:LOCALAPPDATA\Programs\Zellij\bin;$env:Path"
```

**Command Prompt**

```bat
py -3 tools/manage.py install-zellij --bin-dir "%LOCALAPPDATA%\Programs\Zellij\bin"
set "PATH=%LOCALAPPDATA%\Programs\Zellij\bin;%PATH%"
```

## 4. Verify and start

Run the first two commands below. Check that **Zellij executable** points to
the binary you chose and **Source config** points to `config.kdl` inside
the clone. Then change to your project directory and start a new session.
Use a different name if `project` already exists.

| Action | Bash, zsh or fish | PowerShell or Command Prompt |
| --- | --- | --- |
| Check paths | `zj doctor` | `zj.cmd doctor` |
| Check the selected version | `zj --version` | `zj.cmd --version` |
| Start a new session | `zj -s project -n default` | `zj.cmd -s project -n default` |
| Return after detaching | `zj attach project` | `zj.cmd attach project` |

If Zellij shows release notes, press **Esc** to dismiss them. Look for
two tabs, `main` and `shell`. Press **Ctrl+o**, release, then **d** to
detach. Use the last row to reattach. Continue with
[everyday workflows](QUICK_START.md#work-on-a-project).

### Keep the commands available in new terminals

Save only the PATH changes you used.

- **Bash or zsh** — Put the `export PATH` lines in `~/.bashrc` or `~/.zshrc`,
  respectively.
- **fish** — Put the `fish_add_path --path` lines in `~/.config/fish/config.fish`.
- **Windows** — In **Environment Variables → User variables → Path**, add
  `%APPDATA%\Zellij\config\launcher` and, if you used step 3,
  `%LOCALAPPDATA%\Programs\Zellij\bin` as separate entries.

Reopen the terminal and run `zj doctor` (Windows `zj.cmd doctor`) again.
If the launcher is missing or outdated, check `command -v zj` or
`where.exe zj.cmd` on Windows. For a direct clone the path should point
inside its `launcher/` folder. If the wrong Zellij version starts, check PATH order and
[`ZJ_ZELLIJ_BIN`](GENERALIZATION.md#executables-and-paths). This override
selects one executable for the launcher and setup. Plain `zellij` uses PATH.

### Windows PowerShell says scripts are disabled

Use **`zj.cmd`** explicitly. This runs the same helper as `zj.ps1` without
changing execution policy. For a temporary shortcut in PowerShell, run
`Set-Alias -Name zj -Value zj.cmd`.

## Update the checkout

Use `zj doctor` (`zj.cmd doctor` on Windows) to find **Source config**.

- **Direct clone** — The folder contains `.git` and `tools/manage.py`. Go
  there using the `cd` or `Set-Location` line in [step 2](#2-clone-and-add-the-launcher-to-path)
  or your custom checkout path.
- **Deployed copy** — The folder contains `.zellij-config-versions.json`.
  Go to the original Git clone to update.

In any shell, check the branch and current commit.

```sh
git status --short --branch
git rev-parse HEAD
```

**Save the branch name and commit ID** for rollback. Commit or stash local
edits first. Back up ignored files such as `.zellij-config-local.json`
separately. On your usual branch, pull only if Git can fast-forward.

```sh
git pull --ff-only
```

| What you use | What to do after the pull |
| --- | --- |
| Direct or custom checkout | The config, plugins and included launcher are current. Skip setup. |
| Copied launcher | [Refresh the helpers](INSTALLATION_OPTIONS.md#standalone-launcher-helpers) in the same bin directory. |
| Separate deployment | [Rerun setup](INSTALLATION_OPTIONS.md#deploy-a-separate-copy) with the original target and options. |

Check [the executable separately](#update-or-revert-zellij). Run `zj doctor`
and start a **fresh** session, e.g. `zj -s update-test -n default` (Windows
`zj.cmd`). Reattaching keeps the running session’s startup settings. Update
notices only report differences. The `versions update` commands in
[VERSIONS.md](../VERSIONS.md) edit the repository’s pins for maintainers.

## Roll back a checkout update

For a direct clone, use Git. Setup’s `--restore` only works on
[deployment snapshots](INSTALLATION_OPTIONS.md#restore-a-deployment).
From a clean checkout, replace `SAVED_COMMIT` with the ID recorded before
the pull. Git 2.23+ can switch all tracked files back together.

```sh
git switch --detach SAVED_COMMIT
```

This temporarily checks out the old revision. Git leaves ignored preferences
in place. Restore your saved JSON if needed. If you copied the launcher,
[reinstall the old helpers](INSTALLATION_OPTIONS.md#standalone-launcher-helpers)
while on that revision. Verify in a new session. Run `git switch main` (or
your saved branch) when you want to resume updates.

## Update or revert Zellij

Save work and close sessions using the binary before replacing it, especially
on Windows. Git and setup leave Zellij itself unchanged.

- **Package manager** — Use the same manager to upgrade or reinstall the
  previous version if it’s available.
- **`install-zellij`** — Save the current executable outside the bin directory
  before replacing it. After updating the checkout, repeat the `install-zellij`
  command in [step 3](#3-install-zellij-if-needed) with the same `--bin-dir`.
  To revert, put the saved executable back, or repeat that command from the
  [previous checkout revision](#roll-back-a-checkout-update) to get its pin.

Verify the result with `zj --version` or `zj.cmd --version`.

## Undo a direct installation

From outside the checkout, move it aside to keep your work. If you backed up
a previous config in step 1, put it back **only after** the first move succeeds.
Use unused destination names. If you had no previous config, skip the last column.

| Shell | Move the clone aside | Restore your original folder |
| --- | --- | --- |
| Bash, zsh or fish | `mv "$HOME/.config/zellij" "$HOME/.config/zellij.saved"` | `mv "$HOME/.config/zellij.before-zj" "$HOME/.config/zellij"` |
| PowerShell | `Rename-Item -LiteralPath "$env:APPDATA\Zellij\config" -NewName config.saved` | `Rename-Item -LiteralPath "$env:APPDATA\Zellij\config.before-zj" -NewName config` |
| Command Prompt | `ren "%APPDATA%\Zellij\config" config.saved` | `ren "%APPDATA%\Zellij\config.before-zj" config` |

Remove only the launcher PATH entry you added, restore any previous config
overrides and reopen your terminal. If you also want to stop using the binary
from step 3, remove its PATH entry or [restore the old executable](#update-or-revert-zellij).
