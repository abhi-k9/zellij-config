# Zellij config

Keep your editor, shell and logs together in a named terminal workspace.
This configuration gives Zellij a Catppuccin Mocha theme and four layouts.
The included `zj` command loads the configuration and starts your workspace.
You can detach, close your terminal and return to the same running programs later.

## Install and start

**[Install on Linux, WSL, macOS or Windows](docs/INSTALL.md)** ·
[Update](docs/INSTALL.md#update-the-checkout) ·
[Roll back](docs/INSTALL.md#roll-back-a-checkout-update)

**Let your package manager update Zellij and Git update the config and launcher.**
If you installed either command by hand, [migrate and clean up old copies](docs/MIGRATE.md).

| Component | Recommended installation |
| --- | --- |
| `zellij` runs your terminal sessions. | Use [your platform’s package manager](docs/INSTALL.md#1-before-you-clone), such as pacman, Homebrew or WinGet. |
| The config defines keys, layouts, themes and plugins. | Clone this repository into the Zellij config folder. Keep the checkout together. |
| The launcher starts Zellij with verified plugins and local preferences. | Add the checkout’s `launcher/` to PATH. Use `zj` on Linux, WSL or macOS and `zj.cmd` on Windows. Both use Python 3.10+. |

That’s the whole installation. Skip `install-zellij` and the setup scripts.

You can also run plain `zellij`. In a direct clone it reads the KDL files,
uses its own plugin downloader and ignores the launcher's local JSON preferences.

Already have a config you want to keep? [Try this one alongside it](docs/INSTALLATION_OPTIONS.md#start-from-a-separate-checkout).
Use setup only to [deploy a separate copy](docs/INSTALLATION_OPTIONS.md#deploy-a-separate-copy)
or [copy just the launcher](docs/INSTALLATION_OPTIONS.md#standalone-launcher-helpers).

## Your first session

The install examples start a session called `project` with two tabs, `main`
and `shell`. Try the following from inside that session. For each shortcut,
release the first key combination before pressing the next key.

| To… | Press |
| --- | --- |
| Open a shell beside the current pane | **Ctrl+p**, then **r** |
| Switch to the second tab | **Esc**, then **Ctrl+t**, then **2** |
| Detach and leave programs running | **Esc**, then **Ctrl+o**, then **d** |

Back at your original prompt, run `zj attach project` to return.
Forgot a session name? Run `zj list-sessions`.

For your next project, open its directory and run `zj -s myapp -n dev`.
Here `myapp` is a new session name and `dev` opens tabs for code, Git and logs.
For one shell, choose `minimal`. For a richer status bar, see the
[layout guide](docs/QUICK_START.md#work-on-a-project).

## Working offline

If you’re on a plane or your network blocks GitHub, `ZJ_OFFLINE=1` tells the
launcher to use verified plugin files already on your machine and skip startup
downloads and update checks. Install the tools and keep the entire checkout
before disconnecting. Any nonempty value enables offline mode, including
`0`. Clear the variable to resume normal startup.
[Offline commands by shell](docs/QUICK_START.md#start-without-a-network-connection)

## Update an existing installation

Use your [package manager’s upgrade command](docs/INSTALL.md#1-before-you-clone)
for Zellij. In a clean [config checkout](docs/INSTALL.md#update-the-checkout),
`git pull --ff-only` updates the config, plugins and launcher together.
Start a fresh session to use the changes.

If you used setup, [refresh the copies](docs/INSTALLATION_OPTIONS.md) too.
You can [restore a deployment](docs/INSTALLATION_OPTIONS.md#restore-a-deployment)
or [undo a direct installation](docs/INSTALL.md#undo-a-direct-installation).

## Customize and troubleshoot

| What would you like to do? | Guide |
| --- | --- |
| Learn shortcuts or keep a copy at your desk | [Everyday workflows](docs/QUICK_START.md#keys-you-will-use-most) · [Printable cheatsheets](cheatsheets/) |
| Change the layout, clock or quit prompt | [Personal preferences](docs/GENERALIZATION.md#save-choices-outside-shared-kdl) · [Quit confirmation](docs/QUIT_CONFIRMATION.md) |
| Find out which config is active | Run `zj doctor` (Windows: `zj.cmd doctor`). See [config directory selection](docs/CONFIGURATION.md#config-directory-selection). |
| Fix a terminal or plugin problem | [Troubleshooting](docs/TROUBLESHOOTING.md) · [PowerShell script error](docs/INSTALL.md#windows-powershell-says-scripts-are-disabled) |
| Choose another install method or check versions | [Installation options](docs/INSTALLATION_OPTIONS.md) · [Version pins](VERSIONS.md) |

For keybindings, plugins, backups and contributor checks, see the
[configuration reference](docs/CONFIGURATION.md). Plugin credits and licenses
are in the [third-party notices](THIRD_PARTY_NOTICES.md).

## Contributing

To try a change from a separate checkout, trace a launch from the shell wrapper
into Python, or find the tests for a specific module, start with the
[contributor guide](docs/CONTRIBUTING.md).
