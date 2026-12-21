# Zellij config

Keep your editor, shell and logs together in a named terminal workspace.
This configuration gives Zellij a Catppuccin Mocha theme and four layouts.
The included `zj` command loads the configuration and starts your workspace.
You can detach, close your terminal and return to the same running programs later.

## Install and start

**[Install on Linux, WSL, macOS or Windows](docs/INSTALL.md)** ·
[Update](docs/INSTALL.md#update-the-checkout) ·
[Roll back](docs/INSTALL.md#roll-back-a-checkout-update)

Start with Git and Python 3.10+. Clone this repo into the Zellij config
folder, add its `launcher/` folder to PATH and install Zellij if needed.
Run **`zj`** on Linux, WSL or macOS, or **`zj.cmd`** in Windows PowerShell
or Command Prompt. Skip the setup scripts for this installation.

| What you need | Where it comes from |
| --- | --- |
| **Zellij** runs your terminal sessions. | Keep your working `zellij` executable or [install the version selected by this repo](docs/INSTALL.md#3-install-zellij-if-needed). |
| **The config** defines keys, layouts, themes and plugins. | The clone itself is the config. Keep `config.kdl` and its companion files together. |
| **The launcher** starts Zellij with verified plugins and your local preferences. | `zj`, `zj.cmd` and `zj.ps1` all run the same Python 3.10+ helper included in the clone. |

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

[Updating the checkout](docs/INSTALL.md#update-the-checkout) updates the config,
plugins and included launcher together. If you used setup, refresh the copied
files too. You can [restore a deployment](docs/INSTALLATION_OPTIONS.md#restore-a-deployment),
[undo a direct installation](docs/INSTALL.md#undo-a-direct-installation) or
[change the Zellij executable](docs/INSTALL.md#update-or-revert-zellij) independently.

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
