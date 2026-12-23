# Upgrade or switch installations

## Upgrade an existing checkout

- [ ] Check `zellij --version` for 0.46 or newer, then [update the checkout](INSTALL.md#update-the-checkout).
  Keep your existing PATH. Refresh [standalone helpers](INSTALLATION_OPTIONS.md#standalone-launcher-helpers)
  or [separate deployments](INSTALLATION_OPTIONS.md#deploy-a-separate-copy) only if you use them.
- [ ] Keep `.zellij-config-local.json`. The launcher ignores any old
  `quit_confirmation` value. Reading, launching and previewing leave the
  file alone. The next saved preference change drops that key and keeps
  your other choices.
- [ ] Start a fresh `zj -s upgrade-check -n default`. Expect a compact bar.
  **Ctrl+o**, then **q** should open the native dialog without asking
  permission. Press **Esc**. **Quit now ends the whole session for everyone,
  even when other clients are attached.** Use **Ctrl+o**, then **d** to
  disconnect only yourself and keep programs running.

Git removes obsolete tracked files on a clean update. Keep backups, runtime
snapshots and old plugin caches for sessions you may still recover. For
deployed copies, see [safe cleanup](INSTALLATION_OPTIONS.md#deployment-cleanup).

## Switch from a manual installation

Keep one package-managed `zellij` and use the `zj` launcher inside your Git
checkout. You can switch either part independently. Already switched?
[Verify the new setup](#5-verify-in-a-new-terminal) or
[uninstall old manual copies](#6-uninstall-old-manual-copies).

Save work and close sessions using the old executable before moving it.
Work outside Zellij. In WSL, run the Linux steps inside the distribution.
Use the paths you actually installed to if they differ from the examples.

## 1. Find the active commands

| Shell | Locate all candidates | Check the executable override |
| --- | --- | --- |
| Bash, zsh or fish | `type -a zellij` and `type -a zj` | `printenv ZJ_ZELLIJ_BIN` |
| PowerShell | `Get-Command zellij,zj,zj.cmd -All` | `$env:ZJ_ZELLIJ_BIN` |
| Command Prompt | `where.exe zellij` and `where.exe zj` | `set ZJ_ZELLIJ_BIN` |

An unset override is normal. Run `zj doctor`. If PowerShell blocks
an older `zj.ps1`, use `zj.cmd doctor` while you switch launchers.
If Zellij reports **unrecognized subcommand 'doctor'**, an older launcher
may have passed the command to Zellij. Bypass PATH to check the Git copy.

| Shell | Run the checkout’s launcher directly |
| --- | --- |
| Bash, zsh or fish | `"$HOME/.config/zellij/launcher/zj" doctor` |
| PowerShell | `& "$env:APPDATA\Zellij\config\launcher\zj.cmd" doctor` |
| Command Prompt | `"%APPDATA%\Zellij\config\launcher\zj.cmd" doctor` |

- [ ] Record the first `zellij` and `zj` matches, any override and the
  **Source config** path. If only the direct command works, switch
  launchers. If the checkout is missing, set it up in step 2.

## 2. Confirm the replacements first

- [ ] **Executable** — [Check or install the package](INSTALL.md#1-before-you-clone).
  Confirm it works even if the old binary comes first on PATH. On Arch,
  `pacman -Qo /usr/bin/zellij` checks ownership and `/usr/bin/zellij --version`
  runs the package. On macOS, use `brew list zellij` to locate the binary.
  On Debian or Ubuntu, check `dpkg-query -S /usr/bin/zellij`. On Windows,
  compare the WinGet listing with `where.exe zellij`. Matching versions
  alone cannot tell you who installed a file. Leave it in place if unsure.
- [ ] **Config and launcher** — If the config folder already contains this
  repository’s `.git` and `tools/manage.py`, [update the checkout](INSTALL.md#update-the-checkout).
  Keep your local changes. If the folder is missing, [clone the repo](INSTALL.md#3-clone-and-add-the-launcher-to-path).
  If it’s a separate deployment with
  `.zellij-config-versions.json`, [back up the entire folder](INSTALL.md#2-protect-your-existing-config)
  before cloning into its place. Copy back your own `.zellij-config-local.json`
  and review custom layouts separately. Keep the new checkout’s `config.kdl`
  and plugin files together. Deployed KDL can contain absolute paths.
  Run the [direct command](#1-find-the-active-commands) again. **Source
  config** should now point to the new checkout’s `config.kdl`.

## 3. Move confirmed manual copies aside

**Skip any file you did not install manually.** Never move a package-owned
binary or shim. On many Linux systems `/bin` links to `/usr/bin`. Leave both
alone. Check symlinks and aliases before moving anything. If another manager
such as Scoop owns a copy, use that manager to remove it.

Before renaming a wrapper, [check its header](#6-uninstall-old-manual-copies)
for `zellij-config launcher`. Setup can skip unrelated files with the same
names. Run only the applicable lines below. Use a different backup name
if any destination already exists. Keep the backups and the adjacent
`.zellij-config/` helper folder together until verification succeeds.

### Linux, WSL and macOS

These examples cover the common shared bin directory. If you used the old
dedicated directory, substitute `$HOME/.local/opt/zellij/bin/zellij` for
the binary and append `.manual-backup` to that path for its destination.

```sh
mv -i "$HOME/.local/bin/zellij" "$HOME/.local/bin/zellij.manual-backup"
mv -i "$HOME/.local/bin/zj" "$HOME/.local/bin/zj.manual-backup"
```

### Windows PowerShell

```powershell
Rename-Item -LiteralPath "$env:LOCALAPPDATA\Programs\Zellij\bin\zellij.exe" -NewName zellij.exe.manual-backup
Rename-Item -LiteralPath "$env:LOCALAPPDATA\Programs\zellij-config\bin\zj.cmd" -NewName zj.cmd.manual-backup
Rename-Item -LiteralPath "$env:LOCALAPPDATA\Programs\zellij-config\bin\zj-pwsh.ps1" -NewName zj-pwsh.ps1.manual-backup
Rename-Item -LiteralPath "$env:LOCALAPPDATA\Programs\zellij-config\bin\zj.ps1" -NewName zj.ps1.manual-backup
```

### Windows Command Prompt

```bat
ren "%LOCALAPPDATA%\Programs\Zellij\bin\zellij.exe" zellij.exe.manual-backup
ren "%LOCALAPPDATA%\Programs\zellij-config\bin\zj.cmd" zj.cmd.manual-backup
ren "%LOCALAPPDATA%\Programs\zellij-config\bin\zj-pwsh.ps1" zj-pwsh.ps1.manual-backup
ren "%LOCALAPPDATA%\Programs\zellij-config\bin\zj.ps1" zj.ps1.manual-backup
```

- [ ] Check the old bin folder. Each file you moved should have its new
  backup name. The package, checkout and any unrelated files should still
  be in place. Keep the backups until the replacement works.

## 4. Make the checkout launcher the default

Keep shared directories such as `~/.local/bin` on PATH. Remove entries
added solely for retired copies. Clear obsolete aliases, functions and
`ZJ_ZELLIJ_BIN` settings from your shell startup files or Windows user
environment. To clear an obsolete override in the current shell too, use
`unset ZJ_ZELLIJ_BIN` in Bash or zsh, `set -e ZJ_ZELLIJ_BIN` in fish,
`Remove-Item Env:ZJ_ZELLIJ_BIN` in PowerShell or `set "ZJ_ZELLIJ_BIN="` in
Command Prompt. Keep intentional custom config selectors.

| Shell | Where to save the change | Put the checkout first |
| --- | --- | --- |
| Bash or zsh | `~/.bashrc` or `~/.zshrc` | `export PATH="$HOME/.config/zellij/launcher:$PATH"` |
| fish | `~/.config/fish/config.fish` | `fish_add_path --path --move "$HOME/.config/zellij/launcher"` |
| PowerShell or Command Prompt | Environment Variables → User variables → Path | Add or move `%APPDATA%\Zellij\config\launcher` ahead of old launcher entries. |

In fish, check `set --show fish_user_paths` first. If the checkout’s launcher
already comes first, skip the startup edit. If `set --show ZJ_ZELLIJ_BIN`
shows an obsolete universal override, use `set --erase --universal ZJ_ZELLIJ_BIN`.

## 5. Verify in a new terminal

Open a new terminal outside Zellij and the checkout. Complete these checks
before removing any files.

- [ ] Repeat the [path checks](#1-find-the-active-commands). The package
  supplies `zellij` and the checkout’s `launcher/` supplies `zj`. In PowerShell,
  `Get-Command zj` shows `zj.cmd` as an application.
- [ ] Run `zj doctor`. **Zellij executable** matches the package from step 2.
  **Source config** and **Layout source directory** point to the checkout’s
  `config.kdl` and `layouts/`. `zj --version` matches `zellij --version`.
- [ ] Run `zj -s migration-test -n default` with an unused name. Look for
  `main` and `shell`. Press **Ctrl+o**, then **d** to return to the prompt.

If anything is wrong, undo the PATH and override changes and rename the
backups to their original names, checking for collisions first. If you
replaced a deployed config, [restore the old folder](INSTALL.md#undo-a-direct-installation).

## 6. Uninstall old manual copies

Even when `zj doctor` works, an old bin directory can still contain wrappers
and hidden files. These steps remove copies left by `install-zellij` or setup
while keeping the packaged Zellij and Git checkout.

- [Linux, WSL and macOS](#uninstall-on-linux-wsl-and-macos)
- [Windows](#uninstall-on-windows)
- [Verify after cleanup](#verify-after-cleanup)

**Before deleting anything**

- [ ] [Verify the replacements](#5-verify-in-a-new-terminal). Close sessions
  that still use the old binary and wait for installers to finish.
- [ ] Match each candidate to the table below. Keep anything you still need
  for rollback. Leave shared bin folders, package files, links, the checkout,
  config backups and local preferences alone.

| What you find in an old bin directory | How to decide what to remove |
| --- | --- |
| `zellij` or `zellij.exe` | [Check ownership](#2-confirm-the-replacements-first). [Move a confirmed manual binary aside](#3-move-confirmed-manual-copies-aside) and verify again before deleting its backup. |
| `zj`, `zj.cmd`, `zj-pwsh.ps1` or older `zj.ps1` | Setup can copy Windows wrappers on **any OS**. Look for `zellij-config launcher` in the first three lines. Skip unfamiliar files. |
| `.zellij-config/` | Expect `manage.py`, `versions.json` and `zjconfig/` with Python modules and possibly `__pycache__/`. Keep the folder if anything looks unfamiliar or a wrapper still uses it. |
| `.zj-helper.lock` and `.zj-binary.lock` | These can remain after a successful install. Only remove them if you retired the corresponding installer in this folder and **no installer is running**. |
| Names ending in `.manual-backup` | Delete only backups you made and no longer need. |

### Uninstall on Linux, WSL and macOS

**Find candidates.** In Bash, zsh or fish, check the old bin directory,
including hidden files. Repeat for `~/.local/opt/zellij/bin`,
`~/.local/opt/zellij-test/bin` or a custom `--bin-dir` if you used one.
In WSL, work inside the Linux distribution.

```sh
find "$HOME/.local/bin" -maxdepth 1 \
  \( -name 'zj*' -o -name 'zellij*' -o -name '.zj-*' -o -name '.zellij-config*' \) -ls
```

**Check persistent settings.** In fish, check both universal variables and
startup files. Keep `~/.config/zellij/launcher` and `~/.local/bin` in
`fish_user_paths` if they already appear in that order. An empty search of
the startup files is normal when fish saved the path as a universal variable.

```fish
set --show fish_user_paths ZJ_ZELLIJ_BIN ZJ_PYTHON ZELLIJ_CONFIG_DIR ZELLIJ_CONFIG_FILE
grep -rnE 'zellij|ZJ_|fish_add_path' ~/.config/fish/config.fish ~/.config/fish/conf.d/ 2>/dev/null
```

In Bash or zsh, check the environment and your shell’s startup files.

```sh
env | grep -E '^(ZJ_ZELLIJ_BIN|ZJ_PYTHON|ZELLIJ_CONFIG_DIR|ZELLIJ_CONFIG_FILE)='
grep -nE 'zellij|ZJ_' ~/.profile ~/.bash_profile ~/.bashrc ~/.zprofile ~/.zshrc 2>/dev/null
```

Unset overrides are normal. [Correct only obsolete settings](#4-make-the-checkout-launcher-the-default).

**Inspect the matches.** Use only the paths you found. Substitute the actual
names throughout, including `.manual-backup` for renamed files or folders.

```sh
head -n 3 "$HOME/.local/bin/zj"
head -n 3 "$HOME/.local/bin/zj.cmd" "$HOME/.local/bin/zj-pwsh.ps1"
head -n 3 "$HOME/.local/bin/zj.ps1"
ls -laR "$HOME/.local/bin/.zellij-config"
```

**Remove confirmed leftovers only.** Run one applicable line at a time.
Skip the locks if you still use either installer in this folder.
The last command prompts for each item. On Linux with GNU `rm`, use
`rm -rIv` in place of `rm -ri` for one prompt after reviewing the entire folder.

```sh
rm -i "$HOME/.local/bin/zellij.manual-backup"
rm -i "$HOME/.local/bin/zj.manual-backup"
rm -i "$HOME/.local/bin/zj.cmd"
rm -i "$HOME/.local/bin/zj-pwsh.ps1"
rm -i "$HOME/.local/bin/zj.ps1"
rm -i "$HOME/.local/bin/.zj-helper.lock"
rm -i "$HOME/.local/bin/.zj-binary.lock"
rm -ri "$HOME/.local/bin/.zellij-config"
```

### Uninstall on Windows

**Find candidates.** Use PowerShell for the inspection and confirmation
prompts. From Command Prompt, enter `powershell.exe -NoProfile` first and
`exit` when done. Adjust the paths for any custom `--bin-dir`.

```powershell
$launcherBin = "$env:LOCALAPPDATA\Programs\zellij-config\bin"
$binaryBin = "$env:LOCALAPPDATA\Programs\Zellij\bin"
$testBin = "$env:LOCALAPPDATA\Programs\Zellij-test\bin"
foreach ($dir in $launcherBin, $binaryBin, $testBin) {
    if (Test-Path -LiteralPath $dir -PathType Container) {
        Get-ChildItem -LiteralPath $dir -Force
    }
}
```

**Check persistent settings.** Review **Environment Variables → User variables**
for old Path entries or overrides. Check the current shell too.

```powershell
[Environment]::GetEnvironmentVariable('Path', 'User') -split ';'
Get-ChildItem Env: | Where-Object Name -In 'ZJ_ZELLIJ_BIN','ZJ_PYTHON','ZELLIJ_CONFIG_DIR','ZELLIJ_CONFIG_FILE'
```

**Inspect the matches.** Use the same PowerShell window and only the paths
you found. Include `.manual-backup` for any renamed files or folders.
Leave links and junctions alone.

```powershell
Get-Content -LiteralPath "$launcherBin\zj" -TotalCount 3
Get-Content -LiteralPath "$launcherBin\zj.cmd" -TotalCount 3
Get-Content -LiteralPath "$launcherBin\zj-pwsh.ps1" -TotalCount 3
Get-Content -LiteralPath "$launcherBin\zj.ps1" -TotalCount 3
Get-ChildItem -LiteralPath "$launcherBin\.zellij-config" -Force -Recurse
```

**Remove confirmed leftovers only.** Run one applicable line at a time.
Use `$testBin` in place of `$binaryBin` for a retired test installation.
Skip locks for installers you still use. The last three commands use
`-Force` for hidden items and still ask for confirmation. Skip the folder
if it contains anything you want to keep.

```powershell
Remove-Item -LiteralPath "$binaryBin\zellij.exe.manual-backup" -Confirm
Remove-Item -LiteralPath "$launcherBin\zj.cmd.manual-backup" -Confirm
Remove-Item -LiteralPath "$launcherBin\zj-pwsh.ps1.manual-backup" -Confirm
Remove-Item -LiteralPath "$launcherBin\zj.ps1.manual-backup" -Confirm
Remove-Item -LiteralPath "$launcherBin\zj" -Confirm
Remove-Item -LiteralPath "$launcherBin\.zj-helper.lock" -Force -Confirm
Remove-Item -LiteralPath "$binaryBin\.zj-binary.lock" -Force -Confirm
Remove-Item -LiteralPath "$launcherBin\.zellij-config" -Recurse -Force -Confirm
```

### Verify after cleanup

Open a new terminal outside the checkout and run the checks for your shell.

| Shell | Check command paths | Check the launcher |
| --- | --- | --- |
| Bash, zsh or fish | `command -v zellij` and `command -v zj` | `zj doctor` |
| PowerShell | `Get-Command zellij,zj -All` | `zj doctor` |
| Command Prompt | `where.exe zellij` and `where.exe zj` | `zj doctor` |

- [ ] Repeat the directory scan. Only the files you chose to remove are gone.
- [ ] The first `zellij` should come from [your package manager](#2-confirm-the-replacements-first).
  On Arch, `pacman -Qo /usr/bin/zellij` should report the `zellij` package
  and `pacman -Qkk zellij` should report no altered files. Seeing both
  `/bin/zellij` and `/usr/bin/zellij` is normal when `/bin` links to `/usr/bin`.
- [ ] The first `zj` or `zj.cmd` should be in the checkout’s `launcher/` directory.
  In `doctor`, **Zellij executable** should resolve to the same package.
  **Source config** and **Layout source directory** should point to the
  checkout’s `config.kdl` and `layouts/`.
- [ ] Keep the **Launcher plugin cache**. A `runtime-…` path under
  [launcher state](GENERALIZATION.md#executables-and-paths) is expected.
  With local preferences, **Effective layout directory** can point to a
  generated snapshot there.

If a command still points to the old location, [check all matches and overrides](#1-find-the-active-commands)
before removing anything else.
