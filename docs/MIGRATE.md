# Switch from a manual installation

Keep one package-managed `zellij` and use the `zj` launcher inside your Git
checkout. You can switch either part independently. If both already resolve
correctly, go straight to [verification](#5-verify-in-a-new-terminal).

Save work and close sessions using the old executable before moving it.
Work outside Zellij. In WSL, run the Linux steps inside the distribution.
Use the paths you actually installed to if they differ from the examples.

## 1. Find the active commands

| Shell | Locate all candidates | Check the executable override |
| --- | --- | --- |
| Bash, zsh or fish | `type -a zellij` and `type -a zj` | `printenv ZJ_ZELLIJ_BIN` |
| PowerShell | `Get-Command zellij,zj,zj.cmd -All` | `$env:ZJ_ZELLIJ_BIN` |
| Command Prompt | `where.exe zellij` and `where.exe zj.cmd` | `set ZJ_ZELLIJ_BIN` |

An unset override is normal. Run `zj doctor` (Windows `zj.cmd doctor`).
If Zellij reports **unrecognized subcommand 'doctor'**, an older launcher
may have passed the command to Zellij. Bypass PATH to check the Git copy.

| Shell | Run the checkout’s launcher directly |
| --- | --- |
| Bash, zsh or fish | `"$HOME/.config/zellij/launcher/zj" doctor` |
| PowerShell | `& "$env:APPDATA\Zellij\config\launcher\zj.cmd" doctor` |
| Command Prompt | `"%APPDATA%\Zellij\config\launcher\zj.cmd" doctor` |

If only the direct command works, switch launchers. Reinstalling Zellij
won’t fix that conflict. If the direct command is missing, check step 2.

## 2. Confirm the replacements first

- **Executable** — [Check or install the package](INSTALL.md#1-before-you-clone).
  Confirm it works even if the old binary comes first on PATH. On Arch,
  `pacman -Qo /usr/bin/zellij` checks ownership and `/usr/bin/zellij --version`
  runs the package. On macOS, use `brew list zellij` to locate the binary.
  On Debian or Ubuntu, check `dpkg-query -S /usr/bin/zellij`. On Windows,
  compare the WinGet listing with `where.exe zellij`.
- **Config and launcher** — If the config folder already contains this
  repository’s `.git` and `tools/manage.py`, [update the checkout](INSTALL.md#update-the-checkout).
  Keep your local changes. If the folder is missing, [clone the repo](INSTALL.md#3-clone-and-add-the-launcher-to-path).
  If it’s a separate deployment with
  `.zellij-config-versions.json`, [back up the entire folder](INSTALL.md#2-protect-your-existing-config)
  before cloning into its place. Copy back your own `.zellij-config-local.json`
  and review custom layouts separately. Keep the new checkout’s `config.kdl`
  and plugin files together. Deployed KDL can contain absolute paths.

## 3. Move confirmed manual copies aside

**Skip any file you did not install manually.** Never move a package-owned
binary or shim. On many Linux systems `/bin` links to `/usr/bin`. Leave both
alone. Check symlinks and aliases before moving anything. If another manager
such as Cargo or Scoop owns a copy, use that manager to remove it.

Before renaming a wrapper, check its header for `zellij-config launcher`.
Setup can skip unrelated files with the same names. Run only the applicable
lines below. Use a different backup name if any destination already exists.
Keep the backups until verification succeeds.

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
Rename-Item -LiteralPath "$env:LOCALAPPDATA\Programs\zellij-config\bin\zj.ps1" -NewName zj.ps1.manual-backup
```

### Windows Command Prompt

```bat
ren "%LOCALAPPDATA%\Programs\Zellij\bin\zellij.exe" zellij.exe.manual-backup
ren "%LOCALAPPDATA%\Programs\zellij-config\bin\zj.cmd" zj.cmd.manual-backup
ren "%LOCALAPPDATA%\Programs\zellij-config\bin\zj.ps1" zj.ps1.manual-backup
```

### Other files from setup

Setup can copy **all three** wrappers (`zj`, `zj.cmd`, `zj.ps1`) on any OS.
Rename any remaining confirmed copies the same way.

When no remaining wrapper uses it, rename the old bin directory’s
`.zellij-config` subfolder to `.zellij-config.manual-backup`. First check
that it contains the copied `manage.py`, `zjconfig/` and `versions.json`.
Leave unfamiliar contents or links alone. Never move the Git checkout’s
`launcher/` or `tools/` directories.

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

In fish, inspect `set --show ZJ_ZELLIJ_BIN` and `set --show fish_user_paths`
for persistent changes. If the override was saved as a universal variable,
remove it with `set --erase --universal ZJ_ZELLIJ_BIN`. Keep unrelated PATH entries.

## 5. Verify in a new terminal

Repeat [the path checks](#1-find-the-active-commands). Confirm the first
`zellij` is the package and the first `zj` or `zj.cmd` is in the checkout’s
`launcher/`. Then check the actual launch from outside the checkout.

| Linux, WSL or macOS | PowerShell or Command Prompt |
| --- | --- |
| `zj doctor` | `zj.cmd doctor` |
| `zj --version` | `zj.cmd --version` |
| `zj -s migration-test -n default` | `zj.cmd -s migration-test -n default` |

Check **Zellij executable**, **Source config** and **Layout source directory**.
Use an unused session name and look for the `main` and `shell` tabs.
If anything is wrong, undo the PATH and override changes and rename the
backups to their original names, checking for collisions first. If you
replaced a deployed config, [restore the old folder](INSTALL.md#undo-a-direct-installation).

## 6. Clean up after verification

Delete only the backups you made and no longer need. These examples ask for
confirmation. Skip any names you didn’t back up.

**Linux, WSL and macOS**

```sh
rm -i "$HOME/.local/bin/zellij.manual-backup" "$HOME/.local/bin/zj.manual-backup"
```

**Windows PowerShell**

```powershell
Remove-Item -Confirm -LiteralPath "$env:LOCALAPPDATA\Programs\Zellij\bin\zellij.exe.manual-backup"
Remove-Item -Confirm -LiteralPath "$env:LOCALAPPDATA\Programs\zellij-config\bin\zj.cmd.manual-backup"
Remove-Item -Confirm -LiteralPath "$env:LOCALAPPDATA\Programs\zellij-config\bin\zj.ps1.manual-backup"
```

**Windows Command Prompt**

```bat
del /p "%LOCALAPPDATA%\Programs\Zellij\bin\zellij.exe.manual-backup"
del /p "%LOCALAPPDATA%\Programs\zellij-config\bin\zj.cmd.manual-backup"
del /p "%LOCALAPPDATA%\Programs\zellij-config\bin\zj.ps1.manual-backup"
```

In your file manager, show hidden files and review any other renamed
wrappers and the retired helper folder before moving them to Trash.
The old bin folder’s `.zj-helper.lock` and `.zj-binary.lock` can stay.
Remove them only after retiring those installers and confirming none is
running. Remove only empty, dedicated directories. Preserve shared bin
folders, config backups, local preferences and [launcher state](GENERALIZATION.md#executables-and-paths)
that running or recoverable sessions may still use.
