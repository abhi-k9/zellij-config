# Zellij config

A Catppuccin Mocha workspace for Zellij with four layouts. Start with
`default` for two shell tabs, or choose `minimal` for a single shell.
The included `zj` launcher prepares the pinned plugins and starts your session.

## Install and start

Choose your shell: [Linux Bash](#linux-with-bash) · [Linux fish](#linux-with-fish) ·
[macOS zsh](#macos-with-zsh) · [Windows CMD](#windows-command-prompt) ·
[Windows PowerShell](#windows-powershell). For WSL, follow the Linux instructions
inside your distribution.

Install Git, Python **3.10 or newer**, and [Zellij](https://zellij.dev/documentation/installation)
on your PATH. Check with `git --version`, `python3 --version` (Windows:
`py -3 --version` or `python --version`), and `zellij --version`.
The [version list](VERSIONS.md) identifies the Zellij release used by this config.

The clone destination in each example is Zellij's config directory. **If it
already contains files, move it to a backup location before cloning.**
Run the commands from the project directory you want your new panes to open in.

### Linux with Bash

```bash
git clone https://github.com/abhi-k9/zellij-config.git "$HOME/.config/zellij"
export PATH="$HOME/.config/zellij/launcher:$PATH"
zj -s project -n default
```

Add the same `export PATH` line to `~/.bashrc` to use `zj` in future terminals.

### Linux with fish

```fish
git clone https://github.com/abhi-k9/zellij-config.git "$HOME/.config/zellij"
fish_add_path "$HOME/.config/zellij/launcher"
zj -s project -n default
```

Run `fish_add_path` once. The change takes effect immediately and persists
across fish sessions.

### macOS with zsh

```zsh
git clone https://github.com/abhi-k9/zellij-config.git "$HOME/.config/zellij"
export PATH="$HOME/.config/zellij/launcher:$PATH"
zj -s project -n default
```

Add the same `export PATH` line to `~/.zshrc` for future terminals.
The fish instructions also work on macOS if fish is your shell.

### Windows Command Prompt

Open the **Command Prompt** profile in Windows Terminal and run:

```bat
git clone https://github.com/abhi-k9/zellij-config.git "%APPDATA%\Zellij\config"
set "PATH=%APPDATA%\Zellij\config\launcher;%PATH%"
zj.cmd -s project -n default
```

To keep the command available, add `%APPDATA%\Zellij\config\launcher` to
your **user Path** in **Environment Variables**, then reopen Windows Terminal.

### Windows PowerShell

Open the **PowerShell** profile in Windows Terminal and run:

```powershell
git clone https://github.com/abhi-k9/zellij-config.git "$env:APPDATA\Zellij\config"
$env:Path = "$env:APPDATA\Zellij\config\launcher;$env:Path"
zj.cmd -s project -n default
```

For future terminals, add the launcher directory to your user Path as in the
[Command Prompt instructions](#windows-command-prompt).

#### Windows PowerShell says scripts are disabled

If typing `zj` gives “zj.ps1 cannot be loaded because running scripts is
disabled”, run **`zj.cmd`** explicitly. It starts the same launcher and works
with your existing execution policy. To type `zj` in the current PowerShell
session, run `Set-Alias -Name zj -Value zj.cmd`. In a new session, use
`zj.cmd` again or recreate the alias.

## Your first session

The command above creates a session named `project` with `main` and `shell`
tabs. Press **Ctrl+o**, release it, then press **d** to detach and leave your
programs running. Return with `zj attach project` (Windows: `zj.cmd attach project`).

**Working offline?** Set `ZJ_OFFLINE=1` when starting `zj` if you’re on a
plane or using a network that blocks GitHub. The launcher skips plugin downloads
and update checks, and uses the plugin files already on your machine.
[Start offline in your shell](docs/QUICK_START.md#start-without-a-network-connection).

- [Everyday workflows](docs/QUICK_START.md) — choose a layout, navigate panes and switch projects.
- [Personal preferences](docs/GENERALIZATION.md) — change your default layout, clock and session behavior.
- [Installation options](docs/INSTALLATION_OPTIONS.md) — use a custom directory, install standalone launchers or deploy a separate copy.
- [Troubleshooting](docs/TROUBLESHOOTING.md) — diagnose terminal and plugin issues. Run `zj doctor` (Windows: `zj.cmd doctor`) to see which paths the launcher uses.
- [Configuration reference](docs/CONFIGURATION.md) — keybindings, offline plugins, backups and contributor checks.
- [Versions and upgrades](VERSIONS.md) · [Quit confirmation](docs/QUIT_CONFIRMATION.md) · [Printable cheatsheets](cheatsheets/) · [Third-party notices](THIRD_PARTY_NOTICES.md)
