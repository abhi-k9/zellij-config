# Zellij config

Keep an editor, shells and logs in a named terminal workspace. Detach, then
return to the same running programs. This config includes four layouts,
Catppuccin Mocha and a launcher called `zj`.

**[Install](docs/INSTALL.md)** · [Everyday tasks](docs/QUICK_START.md) ·
[Preferences](docs/GENERALIZATION.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) ·
[Cheatsheets](#printable-cheatsheets)

## Install and start

[Follow the steps for Linux, WSL, macOS or Windows](docs/INSTALL.md).
Use your **package manager for Zellij** and **Git for the config and launcher**.

| Component | How to get it |
| --- | --- |
| `zellij` runs your sessions | [Install the package](docs/INSTALL.md#1-before-you-clone) with pacman, apt, Homebrew or WinGet. |
| Config, layouts, themes and plugins | [Clone this repository](docs/INSTALL.md#3-clone-and-add-the-launcher-to-path) into the Zellij config folder. |
| `zj` checks managed plugins and applies local preferences | Add the checkout’s `launcher/` to PATH. Use `zj.cmd` on Windows. Both require Python 3.10+. |

That’s the whole installation. Skip `install-zellij` and the setup scripts.
Already installed a copy by hand? [Migrate and remove old copies](docs/MIGRATE.md).

## Your first session

After installation, open a terminal in your project folder. Pick an unused
session name. If the install guide already started `project`, try the keys below.

| Task | Linux, WSL or macOS | Windows |
| --- | --- | --- |
| Check the executable and config | `zj doctor` | `zj.cmd doctor` |
| Start a workspace | `zj -s project -n default` | `zj.cmd -s project -n default` |
| Return after detaching | `zj attach project` | `zj.cmd attach project` |

In the `main` tab, press **Ctrl+p**, release, then **r** to split right.
Use **Ctrl+t**, then **2** to switch to the `shell` tab.
**Ctrl+o**, then **d** detaches and keeps your programs running.

## Update an existing installation

[Update Zellij with your package manager](docs/INSTALL.md#update-or-revert-zellij).
In a clean [Git checkout](docs/INSTALL.md#update-the-checkout), `git pull --ff-only`
updates the config, plugins and launcher together. Start a fresh session
to pick up the changes.

[Roll back an update](docs/INSTALL.md#roll-back-a-checkout-update) ·
[Undo a direct installation](docs/INSTALL.md#undo-a-direct-installation) ·
[Manage a separate installation](docs/INSTALLATION_OPTIONS.md)

## Find a guide

| I want to… | Start here |
| --- | --- |
| Choose a layout or learn shortcuts | [Layouts](docs/QUICK_START.md#work-on-a-project) · [Common keys](docs/QUICK_START.md#keys-you-will-use-most) |
| Resume work or recover a session | [Reattach](docs/QUICK_START.md#return-to-your-workspace) · [Recovery limits](docs/CONFIGURATION.md#session-recovery-clipboard-and-terminal-behavior) |
| Work offline | [Offline commands by shell](docs/QUICK_START.md#start-without-a-network-connection) |
| Change the theme, clock or keys | [Local preferences](docs/GENERALIZATION.md) · [Quit confirmation](docs/QUIT_CONFIRMATION.md) |
| Check which files load or why a plugin asks for access | [Config selection](docs/CONFIGURATION.md#config-directory-selection) · [Plugin permissions](docs/CONFIGURATION.md#plugins-and-permissions) |
| Fix a startup, keyboard or display issue | [Troubleshooting by symptom](docs/TROUBLESHOOTING.md) |
| Try this config alongside my own | [Use a separate checkout](docs/INSTALLATION_OPTIONS.md#custom-config-directory) |

## Printable cheatsheets

Open the HTML files from your checkout in a browser to read or print them.
GitHub’s file viewer shows the source.

[Keys and commands](cheatsheets/zellij-cheatsheet.html) ·
[Plugins and themes](cheatsheets/zellij-plugins-cheatsheet.html) ·
[KDL syntax](cheatsheets/kdl-syntax-cheatsheet.html) ·
[Terminal checklist](cheatsheets/verification-checklist.html)

## Contributing

[Contributor guide and tests](docs/CONTRIBUTING.md) ·
[Configuration reference](docs/CONFIGURATION.md) ·
[Version pins](VERSIONS.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
