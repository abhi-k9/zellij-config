# Zellij config

Keep an editor, shells and logs in a named terminal workspace. Detach, then
return to the same running programs. This config includes four layouts,
Catppuccin Mocha and a launcher called `zj`. The default, minimal and dev
layouts use Zellij’s built-in compact bar. The only external plugin, zjstatus,
is optional. [Try numbered tabs, keyboard hints and sync warnings](docs/ZJSTATUS.md).

**Detach with Ctrl+o, then d to leave programs running.** Ctrl+o, then q
opens Zellij’s dialog with Quit selected. **Confirming Quit ends the session
for everyone.** Press Esc to cancel.

**[Install](docs/INSTALL.md)** · [Everyday tasks](docs/QUICK_START.md) ·
[Preferences](docs/GENERALIZATION.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) ·
[Cheatsheets](#printable-cheatsheets)

## Install and start

**[Start with the installation checklist](docs/INSTALL.md)** for Linux,
WSL, macOS or Windows. You need three things.

- [ ] **Zellij 0.46 or newer** — [Install the package](docs/INSTALL.md#1-before-you-clone).
  `zellij --version` prints the version of the program that runs your sessions.
- [ ] **Git checkout** — [Back up any old config](docs/INSTALL.md#2-protect-your-existing-config),
  then [clone this repo](docs/INSTALL.md#3-clone-and-add-the-launcher-to-path).
  The config folder now contains `config.kdl`, `layouts/` and `plugins/`.
- [ ] **Launcher** — With Python 3.10+ installed, add the checkout’s
  `launcher/` folder to PATH. [Check `zj doctor`](docs/INSTALL.md#4-verify-and-start)
  in a new terminal. It should show your packaged Zellij and the cloned `config.kdl`.

Skip `install-zellij` and the setup scripts for this installation.
Already installed a copy by hand? [Migrate and remove old copies](docs/MIGRATE.md).

## Look up a shortcut

Run `zj keys close pane` to find **Ctrl+p then x** for the focused pane.
Use `zj keys close tab` for **Ctrl+t then x**, which closes the whole tab
and all its panes. Searching only shows instructions.
Try `zj keys` for common actions, `zj keys tab 3` for a numbered tab or
`zj keys Ctrl+q` to learn why that key stays free. Use `zj --help` for examples.
Inside Zellij, press **Alt+/** or **Ctrl+o**, then **h** to
[search the live bindings](docs/QUICK_START.md#find-a-shortcut).

## Check your workspace

| Command | What to expect |
| --- | --- |
| `zj layouts` | Local layout names and your selected default |
| `zj config` | A summary of startup settings after applying local preferences |
| `zj doctor -n dev` | Check the selected executable and validate the dev layout without starting it |
| `zj sessions` | Zellij’s list of running and saved sessions. Look for `EXITED` before reconnecting. |

See [diagnostic options](docs/CONFIGURATION.md#inspect-your-installation) for
machine-readable results and troubleshooting.

## Your first session

Open a terminal in your project folder. Use `zj` on every platform.
On Windows, PowerShell and Command Prompt both run `zj.cmd`. No alias or
execution policy change is needed. If `project` is already running, pick
another name or attach to it.

- [ ] Run `zj -s project -n default`. The `main` and `shell` tabs appear.
- [ ] In `main`, press **Ctrl+p**, release, then **r**. A second pane opens
  on the right. **Ctrl+t**, then **2** takes you to `shell`.
- [ ] Press **Ctrl+o**, then **d**. Back at your original prompt, run
  `zj attach project`. The split in `main` is still there.

If something looks different, [check the selected files and session](docs/TROUBLESHOOTING.md#settings-have-no-effect).

## Update an existing installation

[Update Zellij with your package manager](docs/INSTALL.md#update-or-revert-zellij).
In a clean [Git checkout](docs/INSTALL.md#update-the-checkout), `git pull --ff-only`
updates the config, optional bar and launcher together. Start a fresh session
to pick up the changes. Plugin checks use local files first.
Background [release notices](docs/CONFIGURATION.md#update-notices) are now opt-in.
Use `zj --check-updates` for a one-time online comparison.

[Roll back an update](docs/INSTALL.md#roll-back-a-checkout-update) ·
[Undo a direct installation](docs/INSTALL.md#undo-a-direct-installation) ·
[Manage a separate installation](docs/INSTALLATION_OPTIONS.md)

## Find a guide

| I want to… | Start here |
| --- | --- |
| Choose a layout or [look up a shortcut](docs/QUICK_START.md#find-a-shortcut) | [Layouts](docs/QUICK_START.md#work-on-a-project) · [Common keys](docs/QUICK_START.md#keys-you-will-use-most) |
| Resume work or recover a session | [Reattach](docs/QUICK_START.md#return-to-your-workspace) · [Recovery limits](docs/CONFIGURATION.md#session-recovery-clipboard-and-terminal-behavior) |
| Work offline | [Offline commands by shell](docs/QUICK_START.md#start-without-a-network-connection) |
| Change the theme, clock or keys | [Local preferences](docs/GENERALIZATION.md) |
| Check which files load or why a plugin asks for access | [Config selection](docs/CONFIGURATION.md#config-directory-selection) · [Plugin permissions](docs/CONFIGURATION.md#plugins-and-permissions) |
| Fix a startup, keyboard or display issue | [Troubleshooting by symptom](docs/TROUBLESHOOTING.md) |
| Try this config alongside my own | [Use a separate checkout](docs/INSTALLATION_OPTIONS.md#custom-config-directory) |

## Printable cheatsheets

Open the HTML files from your checkout in a browser to read or print them.
Keep `reference.css` and `keys.js` beside the sheets. Press **/** to search
the shortcut sheet offline. GitHub’s file viewer shows the source.

[Keys and commands](cheatsheets/zellij-cheatsheet.html) ·
[Plugins and themes](cheatsheets/zellij-plugins-cheatsheet.html) ·
[KDL syntax](cheatsheets/kdl-syntax-cheatsheet.html) ·
[Terminal checklist](cheatsheets/verification-checklist.html)

## Contributing

[Contributor guide and tests](docs/CONTRIBUTING.md) ·
[Configuration reference](docs/CONFIGURATION.md) ·
[Version pins](VERSIONS.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
