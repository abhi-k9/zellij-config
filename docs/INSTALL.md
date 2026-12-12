# Install the Zellij config

Install the tools once, then run the commands for your usual shell. Allow a
network connection for the initial downloads. If you use WSL, follow the Linux
steps inside your distribution.

## Before you clone

| Tool | What it does | Check in your terminal |
| --- | --- | --- |
| [Git](https://git-scm.com/downloads) | Downloads this configuration | `git --version` |
| [Python 3.10+](https://www.python.org/downloads/) | Runs the included `zj` launcher | `python3 --version` on Linux/macOS, `py -3 --version` or `python --version` on Windows |
| [Zellij](https://zellij.dev/documentation/installation) | Runs the terminal workspace | `zellij --version` |

If a check fails, use the tool’s installation link, reopen the terminal and
try again. The [version list](../VERSIONS.md) gives the Zellij release used here.

The clone becomes your active configuration. On Linux and macOS it lives in
`~/.config/zellij`. On Windows it lives in `%APPDATA%\Zellij\config`.
If you already cloned this repository there, keep your checkout and skip the
clone command. In PowerShell you can check it from any directory with
`& "$env:APPDATA\Zellij\config\launcher\zj.cmd" doctor`. The source config
should be `%APPDATA%\Zellij\config\config.kdl`.

**If that folder contains a different config, back it up before cloning.**
To keep an existing config active and try this one elsewhere, follow the
[custom directory instructions](INSTALLATION_OPTIONS.md#custom-config-directory).

From the project directory where you want your panes to open, follow **one**
of the sections below. Clone once. On later visits, use the launcher or
reattach to the session you already started.

## Linux with Bash

```bash
git clone https://github.com/abhi-k9/zellij-config.git "$HOME/.config/zellij"
export PATH="$HOME/.config/zellij/launcher:$PATH"
zj -s project -n default
```

Add the same `export PATH` line to `~/.bashrc` to use `zj` in future terminals.

## Linux with fish

```fish
git clone https://github.com/abhi-k9/zellij-config.git "$HOME/.config/zellij"
fish_add_path "$HOME/.config/zellij/launcher"
zj -s project -n default
```

Run `fish_add_path` once. The change takes effect immediately and persists
across fish sessions.

## macOS with zsh

```zsh
git clone https://github.com/abhi-k9/zellij-config.git "$HOME/.config/zellij"
export PATH="$HOME/.config/zellij/launcher:$PATH"
zj -s project -n default
```

Add the same `export PATH` line to `~/.zshrc` for future terminals.
The fish instructions also work on macOS if fish is your shell.

## Windows Command Prompt

Open the **Command Prompt** profile in Windows Terminal and run:

```bat
git clone https://github.com/abhi-k9/zellij-config.git "%APPDATA%\Zellij\config"
set "PATH=%APPDATA%\Zellij\config\launcher;%PATH%"
zj.cmd -s project -n default
```

To keep the command available, add `%APPDATA%\Zellij\config\launcher` to
your **user Path** in **Environment Variables**, then reopen Windows Terminal.

## Windows PowerShell

Open the **PowerShell** profile in Windows Terminal and run:

```powershell
git clone https://github.com/abhi-k9/zellij-config.git "$env:APPDATA\Zellij\config"
$env:Path = "$env:APPDATA\Zellij\config\launcher;$env:Path"
zj.cmd -s project -n default
```

For future terminals, open **Environment Variables**, add
`%APPDATA%\Zellij\config\launcher` to your **user Path**, then reopen Windows Terminal.

### Windows PowerShell says scripts are disabled

If typing `zj` gives “zj.ps1 cannot be loaded because running scripts is
disabled”, run **`zj.cmd`** explicitly. It starts the same launcher and works
with your existing execution policy. To type `zj` in the current PowerShell
session, run `Set-Alias -Name zj -Value zj.cmd`. In a new session, use
`zj.cmd` again or recreate the alias.

## Check your first launch

You should see two tabs named `main` and `shell`. Press **Ctrl+o**, release
both keys, then press **d** to leave the session running. Return from your
original terminal with `zj attach project` (Windows: `zj.cmd attach project`).

If your shell cannot find `zj`, repeat the PATH step for your shell above.
If the launcher starts but picks up another config or Zellij executable, run
`zj doctor` (Windows: `zj.cmd doctor`) and check the paths it reports.

Continue with the [everyday workflow guide](QUICK_START.md#work-on-a-project)
to try a development layout, split a pane or switch projects.
