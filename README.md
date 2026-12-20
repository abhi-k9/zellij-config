# Zellij config

Keep your editor, shell and logs together in a named terminal workspace.
This configuration gives Zellij a Catppuccin Mocha theme and four layouts.
The included `zj` command loads the configuration and starts your workspace.
You can detach, close your terminal and return to the same running programs later.

## Install and start

You’ll need Git, Python 3.10 or newer, and Zellij. If you already have a
Zellij configuration, back it up before cloning. Start with the
[prerequisite checks](docs/INSTALL.md#before-you-clone), then choose your shell.

| System | Installation instructions |
| --- | --- |
| Windows | [PowerShell](docs/INSTALL.md#windows-powershell) · [Command Prompt (CMD)](docs/INSTALL.md#windows-command-prompt) |
| macOS | [zsh](docs/INSTALL.md#macos-with-zsh) · [fish](docs/INSTALL.md#linux-with-fish) |
| Linux or WSL | [Bash](docs/INSTALL.md#linux-with-bash) · [fish](docs/INSTALL.md#linux-with-fish) |

On Windows, use `zj.cmd` wherever this guide shows `zj`. It works in both CMD
and PowerShell, including when PowerShell blocks `zj.ps1`.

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

From your config checkout, run `git status` to review local edits, then
`git pull --ff-only`. Start a fresh session to use the new files. If you
installed a separate copy, [rerun setup](docs/INSTALLATION_OPTIONS.md#deploy-a-separate-copy).
The Zellij executable has its own [upgrade steps](VERSIONS.md).

## Customize and troubleshoot

| What would you like to do? | Guide |
| --- | --- |
| Learn shortcuts or keep a copy at your desk | [Everyday workflows](docs/QUICK_START.md#keys-you-will-use-most) · [Printable cheatsheets](cheatsheets/) |
| Change the layout, clock or quit prompt | [Personal preferences](docs/GENERALIZATION.md#save-choices-outside-shared-kdl) · [Quit confirmation](docs/QUIT_CONFIRMATION.md) |
| Find out which config is active | Run `zj doctor` (Windows: `zj.cmd doctor`). See [config directory selection](docs/CONFIGURATION.md#config-directory-selection). |
| Fix a terminal or plugin problem | [Troubleshooting](docs/TROUBLESHOOTING.md) · [PowerShell script error](docs/INSTALL.md#windows-powershell-says-scripts-are-disabled) |
| Use a separate config directory or update versions | [Installation options](docs/INSTALLATION_OPTIONS.md) · [Versions and upgrades](VERSIONS.md) |

For keybindings, plugins, backups and contributor checks, see the
[configuration reference](docs/CONFIGURATION.md). Plugin credits and licenses
are in the [third-party notices](THIRD_PARTY_NOTICES.md).

## Contributing

To try a change from a separate checkout, trace a launch from the shell wrapper
into Python, or find the tests for a specific module, start with the
[contributor guide](docs/CONTRIBUTING.md).
