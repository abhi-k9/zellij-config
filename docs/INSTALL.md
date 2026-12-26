# Install the Zellij config

**Recommended** — Use your package manager for `zellij` and a single Git
checkout for the config, plugins and launcher. Follow steps 1–4 once. Use
only the commands for your shell and check each result before moving on.
Skip `install-zellij`, `setup.sh` and `setup.ps1` for this setup.

Already installed a binary manually or copied a launcher?
[Switch to this setup without losing your files](MIGRATE.md).

[Update](#update-the-checkout) · [Roll back an update](#roll-back-a-checkout-update) ·
[Undo installation](#undo-a-direct-installation) · [Other installation options](INSTALLATION_OPTIONS.md)

## 1. Before you clone

Use a terminal outside Zellij. For **WSL**, do everything inside the Linux
distribution, including installing the Linux tools. For **native Windows**,
use PowerShell or Command Prompt in Windows Terminal.

- [ ] Run `git --version`. Expect `git version` followed by a number.
  [Install Git](https://git-scm.com/downloads) if the command is missing.
- [ ] Run `python3 --version` (Windows `py -3 --version` or `python --version`).
  Expect `Python 3.10` or newer. [Install Python](https://www.python.org/downloads/)
  if needed.

Use **Zellij 0.46 or newer** for native quit confirmation. Older versions
can quit immediately. Check the [tested release](../VERSIONS.md).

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
an installation candidate with `apt policy zellij` first.

- [ ] Run the **Check the package** command for your platform. Look for an
  installed version. With apt, `Installed: (none)` means you still need to install it.
- [ ] Reopen the terminal. `zellij --version` should print `zellij` and the
  upstream version number. Package listings can add a build suffix.
  Save the number for step 4. It can differ from the
  [release tested in CI](../VERSIONS.md).

## 2. Protect your existing config

Use the **Inspect** column below before running any backup command. If you set
`ZELLIJ_CONFIG_FILE` or `ZELLIJ_CONFIG_DIR`, or use an XDG or legacy macOS
location, [find your active config](CONFIGURATION.md#config-directory-selection) first.

- **Already cloned here?** [Update the checkout](#update-the-checkout).
- **Folder missing?** A “path not found” message is expected. Go straight to [step 3](#3-clone-and-add-the-launcher-to-path).
- **Different config?** [Try this one separately](INSTALLATION_OPTIONS.md#start-from-a-separate-checkout)
  or move the whole folder aside. Choose an unused backup name.

| Shell | Inspect the config folder | Back up an existing folder |
| --- | --- | --- |
| Bash, zsh or fish | `ls -la "$HOME/.config/zellij"` | `mv "$HOME/.config/zellij" "$HOME/.config/zellij.before-zj"` |
| PowerShell | `Get-ChildItem -LiteralPath "$env:APPDATA\Zellij\config" -Force` | `Rename-Item -LiteralPath "$env:APPDATA\Zellij\config" -NewName config.before-zj` |
| Command Prompt | `dir /a "%APPDATA%\Zellij\config"` | `ren "%APPDATA%\Zellij\config" config.before-zj` |

- [ ] If you moved a folder, open its parent in your file manager. The
  folder ending in `.before-zj` should contain your old files and the original path
  should be free. Stop if both folders exist or any files are missing.

## 3. Clone and add the launcher to PATH

Choose **one** block. Run it line by line and stop if the clone fails.
The last line adds the launcher folder to PATH, the list of places your
shell searches for commands. It applies to this terminal. Keep the whole
checkout together, including `tools/` and `plugins/`.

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

### Check the clone and launcher

- [ ] In the folder you just entered, run `git rev-parse --show-toplevel`.
  It should print the config folder from step 2. `git status --short`
  should print nothing in a fresh clone.
- [ ] Check which launcher your shell will run. If it points elsewhere,
  [check for older copies](MIGRATE.md#1-find-the-active-commands) before starting a session.

| Shell | Run | Expected launcher |
| --- | --- | --- |
| Bash, zsh or fish | `type -a zj` | First match ends in `/zellij/launcher/zj` |
| PowerShell | `(Get-Command zj).Path` | Path ends in `\Zellij\config\launcher\zj.cmd` |
| Command Prompt | `where.exe zj.cmd` | First match ends in `\Zellij\config\launcher\zj.cmd` |

On Windows, `zj` runs the `zj.cmd` batch file through `cmd.exe`. Stay in
PowerShell if you prefer. No alias or execution policy change is needed.

## 4. Verify and start

In the same terminal, run `zj doctor`. This reports paths without starting a
session or downloading plugins. For a direct clone, check these lines.

- [ ] **Zellij executable** points to the package you installed in step 1.
  Run `zj --version`. It should match `zellij --version`. If another binary
  appears on PATH, [compare paths](MIGRATE.md#1-find-the-active-commands)
  before removing anything.
- [ ] **Native parser** says the source and layout were accepted.
  Run `zj layouts` to check the available local names if you see an error.
- [ ] **Source config** is the clone’s `config.kdl`. **Layout source directory**
  is its `layouts` folder. A different **Effective layout directory** is
  expected with [local preferences](GENERALIZATION.md).
- [ ] **Launcher plugin cache** shows a `runtime-…` path. The directory can
  be created on first launch. If you see `[FAIL]`, `[WARN]`
  or an unexpected config, [check file selection](CONFIGURATION.md#config-directory-selection)
  before continuing.

**Try a session.** Change to your project directory. If `project` already
appears in `zj list-sessions`, use a different name in both commands below.
An empty session list is normal on first use.

- [ ] Run `zj --help`, then `zj keys close pane`. Look for `Ctrl+p then x`.
- [ ] Run `zj -s project -n default`.
  Look for the `main` and `shell` tabs and a compact bar at the bottom.
  No external plugin permission prompt is expected.
- [ ] Press **Ctrl+o**, then **q**. Expect the native dialog. Press **Esc**
  to return. **Confirming Quit ends the session for everyone.**
- [ ] Press **Ctrl+o**, release, then **d**. Your original shell prompt
  returns. `zj list-sessions` still shows `project` as a running session.
- [ ] Run `zj attach project`. The same workspace reopens. Detach again
  before checking a new terminal.

### Keep the commands available in new terminals

Save the launcher PATH change from step 3.

- **Bash or zsh** — Put the `export PATH` line in `~/.bashrc` or `~/.zshrc`,
  respectively. If Bash starts as a login shell, check that `~/.bash_profile`
  loads `~/.bashrc` or put the line in your login startup file.
- **fish** — Put the `fish_add_path --path --move` line in
  `~/.config/fish/config.fish`.
- **Windows** — In **Environment Variables → User variables → Path**, add
  `%APPDATA%\Zellij\config\launcher` ahead of any copied launcher.
- [ ] Open a **new terminal** outside Zellij. Run `zj doctor` without
  repeating step 3. The executable and config should match the first run.
  If they differ or `doctor` is unrecognized, [check PATH and overrides](MIGRATE.md#1-find-the-active-commands).

You’re ready to [choose a layout and learn the shortcuts](QUICK_START.md#work-on-a-project).
For optional checks of your keyboard, clipboard and plugins, open the
[terminal checklist](../cheatsheets/verification-checklist.html#first-session)
from the checkout in a browser.

### Windows PowerShell says scripts are disabled

If the error names `zj.ps1`, PowerShell found an older script. Use
`zj.cmd doctor` for now. Run `Get-Command zj -All` to find the script.

- **Git checkout** — [Update the checkout](#update-the-checkout). Git
  renames the old script to `zj-pwsh.ps1`.
- **Copied launcher** — [Refresh the helpers](INSTALLATION_OPTIONS.md#standalone-launcher-helpers)
  in the same bin directory. Setup keeps modified or unrelated scripts.
- [ ] In a new PowerShell window, `Get-Command zj` shows `zj.cmd` as an
  application and `zj doctor` prints paths without a signing error. If an
  old script still comes first, [check PATH](MIGRATE.md#4-make-the-checkout-launcher-the-default).

## Update the checkout

**Upgrading an existing installation?** Update older hosts first with your
[package manager](#update-or-revert-zellij). A current Zellij needs no
reinstall. [Check the new Quit behavior and saved preferences](MIGRATE.md#upgrade-an-existing-checkout).

Use `zj doctor` to find **Source config**. If an older PowerShell script is
blocked, use `zj.cmd doctor`.

- **Direct clone** — The folder contains `.git` and `tools/manage.py`. Go
  there using the `cd` or `Set-Location` line in [step 3](#3-clone-and-add-the-launcher-to-path)
  or your custom checkout path.
- **Deployed copy** — The folder contains `.zellij-config-versions.json`.
  Go to the original Git clone to update.

**In the Git checkout**

- [ ] Run `git status --short --branch`. Look for your usual branch,
  typically `## main...origin/main`, with no changed files below it. Save or
  stash edits first. Back up ignored files such as `.zellij-config-local.json` separately.
- [ ] Record the branch name and the full commit ID from `git rev-parse HEAD`
  so you can [go back](#roll-back-a-checkout-update).
- [ ] Run `git pull --ff-only`. Expect a fast-forward or `Already up to date`.
  If Git reports a conflict or divergent history, stop and review
  `git status` before changing any installed copies.

| What you use | What to do after the pull |
| --- | --- |
| Direct or custom checkout | The config, plugins and included launcher are current. Skip setup. |
| Copied launcher | [Refresh the helpers](INSTALLATION_OPTIONS.md#standalone-launcher-helpers) in the same bin directory. |
| Separate deployment | [Rerun setup](INSTALLATION_OPTIONS.md#deploy-a-separate-copy) with the original target and options. |

- [ ] Run `zj doctor` and check the active config path. Start a **new**
  session with `zj -s update-test -n default` using an unused name. Look
  for `main` and `shell`. Reattaching keeps the running session’s settings.

[Update the executable separately](#update-or-revert-zellij). Update notices
only report differences. The `versions update` commands in [VERSIONS.md](../VERSIONS.md)
edit the repository’s pins for maintainers.

## Roll back a checkout update

For a direct clone, use Git. Setup’s `--restore` only works on
[deployment snapshots](INSTALLATION_OPTIONS.md#restore-a-deployment).
From a clean checkout, replace `SAVED_COMMIT` with the ID recorded before
the pull. Git 2.23+ can switch all tracked files back together.

```sh
git switch --detach SAVED_COMMIT
```

- [ ] Run `git rev-parse HEAD`. It should match the saved ID. Git’s
  `detached HEAD` message is expected. Ignored preferences stay in place.
- [ ] Restore your saved JSON if needed. If you copied the launcher,
  [reinstall the old helpers](INSTALLATION_OPTIONS.md#standalone-launcher-helpers).
  Start a new session and check that the previous behavior is back.
  Older Windows revisions may require `zj.cmd`.
- [ ] When ready to resume updates, run `git switch main` (or your saved
  branch). `git status --short --branch` should name that branch again.

## Update or revert Zellij

Save work and close sessions using the binary before replacing it, especially
on Windows. Git and setup leave Zellij itself unchanged.

Use the **Update later** column in [step 1](#1-before-you-clone).
For a rollback, use the same manager’s supported recovery process if the
previous version is available. To test a specific release independently,
use [an isolated pinned executable](INSTALLATION_OPTIONS.md#use-a-pinned-zellij-executable).

- [ ] In a new terminal, compare the installed package version with
  `zellij --version` and `zj --version`. The upstream numbers should agree. If they
  differ, [check which executable wins](MIGRATE.md#1-find-the-active-commands).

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

- [ ] The folder ending in `.saved` contains your checkout. If you restored a backup,
  the original config folder contains your previous files.
- [ ] Remove the PATH entry you added and restore any previous config
  overrides. In a new terminal, the [launcher lookup in step 3](#check-the-clone-and-launcher)
  should no longer select this checkout. No match is fine if it was your only launcher.
- [ ] `zellij --version` still prints the package version. You can keep
  using Zellij independently of this config.
