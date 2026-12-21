# Install the Zellij config

**Recommended** — Use your package manager for `zellij` and a single Git
checkout for the config, plugins and launcher. Skip `install-zellij`,
`setup.sh` and `setup.ps1`. Already installed a binary or copied a launcher?
[Switch to this setup without losing your files](MIGRATE.md).

[Update](#update-the-checkout) · [Roll back an update](#roll-back-a-checkout-update) ·
[Undo installation](#undo-a-direct-installation) · [Other installation options](INSTALLATION_OPTIONS.md)

## 1. Before you clone

Use a terminal outside Zellij. For **WSL**, do everything inside the Linux
distribution, including installing the Linux tools. For **native Windows**,
use PowerShell or Command Prompt in Windows Terminal.

Check `git --version` and `python3 --version` (Windows `py -3 --version` or
`python --version`). Install [Git](https://git-scm.com/downloads) and
[Python 3.10+](https://www.python.org/downloads/) if missing.

Use the **install** column once if you need Zellij. Keep using the same
manager for updates. If your distribution doesn’t offer a suitable version,
see [other installation options](INSTALLATION_OPTIONS.md#use-a-pinned-zellij-executable).

| Platform | Install Zellij | Update later | Check the package |
| --- | --- | --- | --- |
| Arch Linux | `sudo pacman -Syu zellij` | `sudo pacman -Syu` | `pacman -Q zellij` |
| Debian or Ubuntu, including WSL, if available | `sudo apt update` then `sudo apt install zellij` | `sudo apt update` then `sudo apt install --only-upgrade zellij` | `apt policy zellij` |
| macOS with Homebrew | `brew install zellij` | `brew upgrade zellij` | `brew list --versions zellij` |
| Windows with WinGet | `winget install --id Zellij.Zellij -e` | `winget upgrade --id Zellij.Zellij -e` | `winget list --id Zellij.Zellij -e` |

On Arch, `-Syu` upgrades the whole system. On Debian or Ubuntu, check for
an installation candidate with `apt policy zellij` first. Reopen your
terminal and run `zellij --version`. Compare it with the
[release tested in CI](../VERSIONS.md). Package versions can differ.

## 2. Protect your existing config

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

## 3. Clone and add the launcher to PATH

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
fish_add_path --path --move "$HOME/.config/zellij/launcher"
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

## 4. Verify and start

On Windows, typing `zj` runs the `zj.cmd` batch file through `cmd.exe`.
You can stay in PowerShell. No alias or execution policy change is needed.
Check with `Get-Command zj` in PowerShell. Expect `Application` and a path
ending in `launcher\zj.cmd`.

Run the first two commands below. Check that **Zellij executable** points to
the package-managed binary and **Source config** points to `config.kdl` inside
the clone. Then change to your project directory and start a new session.
Use a different name if `project` already exists.

| Action | Command in any supported shell |
| --- | --- |
| Check paths | `zj doctor` |
| Check the selected version | `zj --version` |
| Start a new session | `zj -s project -n default` |
| Return after detaching | `zj attach project` |

If Zellij shows release notes, press **Esc** to dismiss them. Look for
two tabs, `main` and `shell`. Press **Ctrl+o**, release, then **d** to
detach. Use the last row to reattach. Continue with
[everyday workflows](QUICK_START.md#work-on-a-project).

### Keep the commands available in new terminals

Save the launcher PATH change from step 3.

- **Bash or zsh** — Put the `export PATH` line in `~/.bashrc` or `~/.zshrc`,
  respectively.
- **fish** — Put the `fish_add_path --path --move` line in
  `~/.config/fish/config.fish`.
- **Windows** — In **Environment Variables → User variables → Path**, add
  `%APPDATA%\Zellij\config\launcher` ahead of any copied launcher.

Reopen your terminal and run `zj doctor` again.
If the paths look wrong or Zellij reports an unrecognized `doctor` subcommand,
[check for older copies and overrides](MIGRATE.md#1-find-the-active-commands).

### Windows PowerShell says scripts are disabled

If the error names `zj.ps1`, PowerShell found an older script. Use
`zj.cmd doctor` for now. Run `Get-Command zj -All` to find the script.

- **Git checkout** — [Update the checkout](#update-the-checkout). Git
  renames the old script to `zj-pwsh.ps1`.
- **Copied launcher** — [Refresh the helpers](INSTALLATION_OPTIONS.md#standalone-launcher-helpers)
  in the same bin directory. Setup keeps modified or unrelated scripts.

Open a new PowerShell window and check `Get-Command zj` again. If an old
copy still comes first, [check PATH](MIGRATE.md#4-make-the-checkout-launcher-the-default).

## Update the checkout

Use `zj doctor` to find **Source config**.

- **Direct clone** — The folder contains `.git` and `tools/manage.py`. Go
  there using the `cd` or `Set-Location` line in [step 3](#3-clone-and-add-the-launcher-to-path)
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
and start a **fresh** session, e.g. `zj -s update-test -n default`.
Reattaching keeps the running session’s startup settings. Update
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

Use the **Update later** column in [step 1](#1-before-you-clone).
For a rollback, use the same manager’s supported recovery process if the
previous version is available. To test a specific release independently,
use [an isolated pinned executable](INSTALLATION_OPTIONS.md#use-a-pinned-zellij-executable).

Verify the result with `zj --version`.

## Undo a direct installation

To keep the Git checkout, skip this section and
[uninstall only the old manual copies](MIGRATE.md#6-uninstall-old-manual-copies).

From outside the checkout, move it aside to keep your work. If you backed up
a previous config in step 2, put it back **only after** the first move succeeds.
Use unused destination names. If you had no previous config, skip the last column.

| Shell | Move the clone aside | Restore your original folder |
| --- | --- | --- |
| Bash, zsh or fish | `mv "$HOME/.config/zellij" "$HOME/.config/zellij.saved"` | `mv "$HOME/.config/zellij.before-zj" "$HOME/.config/zellij"` |
| PowerShell | `Rename-Item -LiteralPath "$env:APPDATA\Zellij\config" -NewName config.saved` | `Rename-Item -LiteralPath "$env:APPDATA\Zellij\config.before-zj" -NewName config` |
| Command Prompt | `ren "%APPDATA%\Zellij\config" config.saved` | `ren "%APPDATA%\Zellij\config.before-zj" config` |

Remove the launcher PATH entry you added, restore any previous config
overrides and reopen your terminal. You can keep using the packaged Zellij.
