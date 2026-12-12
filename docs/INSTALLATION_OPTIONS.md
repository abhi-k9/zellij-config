# Installation options

For the standard installation, [follow the installation guide](INSTALL.md).

## Custom config directory

Keep the entire checkout together. Its root contains `config.kdl`, `layouts/`,
`themes/`, `plugins/` and `launcher/`. Add its `launcher` directory to PATH.
When you clone outside the standard config directory, pass
`zj --config-dir /path/to/checkout` on each launch, or set `ZELLIJ_CONFIG_DIR`
to that directory. On Windows use `zj.cmd`. If `ZELLIJ_CONFIG_FILE` is set,
it still selects the file. Run `zj doctor --config-dir /path/to/checkout` to
inspect the paths. To select both explicitly, run
`zj --config /path/to/checkout/config.kdl --config-dir /path/to/checkout`.
For details, see the
[config directory selection rules](CONFIGURATION.md#config-directory-selection).

## Standalone launcher helpers

From the source checkout:

```sh
./setup.sh --launcher-only                    # Defaults to ~/.local/bin
./setup.sh --launcher-only --bin-dir ~/bin    # Choose another directory
```

This leaves your configuration untouched and requires only Python 3.10+ to
install. Running `zj` still requires Zellij. Add the chosen directory to PATH;
for a custom config location, pass `zj --config-dir /path/to/checkout`.
On Windows, run `python tools/manage.py install --launcher-only` from the source
checkout, optionally with `--bin-dir`. Its default is
`%LOCALAPPDATA%\Programs\zellij-config\bin`. The PowerShell equivalent is
`./setup.ps1 -LauncherOnly` with optional `-BinDir`, where scripts are allowed.
Rerun the command after updating the checkout to refresh the installed helper
copies, using the same `--bin-dir` if you chose one. Use `--dry-run` / `-DryRun`
to preview without writing files.

Launcher-only installation copies the wrappers and Python helper package; it
does not install Zellij or copy/bind a configuration. Repository management
commands such as `install`, `check` and `versions` still run from the full source
checkout. The checked-in launcher uses current checkout code; installed helper
copies keep their installed code until refreshed.

Existing files or directories named `zj`, `zj.cmd` or `zj.ps1` are preserved
unless identified as this repository's launcher. Setup reports each skipped
name; choose another `--bin-dir` if a collision prevents using the desired wrapper.

From Fish, installing the helpers and adding their default directory is:

```fish
./setup.sh --launcher-only
fish_add_path "$HOME/.local/bin"
zj -s project -n default
```

Use your chosen directory with `fish_add_path` when passing `--bin-dir`.

## Deploy a separate copy

A separate checkout can still deploy a verified copy with private backups:

```sh
./setup.sh --dry-run
./setup.sh                       # Downloads first, bundled fallback on failure
./setup.sh --offline             # Bundled files only; no downloads
./setup.sh --restore
```

Windows equivalents are `./setup.ps1`, `-DryRun`, `-Offline` and `-Restore`.
If scripts are disabled, use `python tools/manage.py install` from the source
checkout with `--dry-run`, `--offline` or `--restore` instead; see the
[PowerShell workaround](INSTALL.md#windows-powershell-says-scripts-are-disabled).
Setup requires Python 3.10+ and an installed Zellij executable. It validates
plugins, config and layouts before activation. It refuses to replace its own
checkout; a directly cloned config needs no deployment.

Deployment keeps the target directory's local preferences and revalidates them
against the updated config. It does not import the source checkout's preferences
or bake choices into deployed KDL. Use `zj` for local preferences with either a
direct checkout or a deployed copy; plain `zellij` always ignores the JSON.

Setup installs launchers in `~/.local/bin` on Unix or
`%LOCALAPPDATA%\Programs\zellij-config\bin` on Windows. Use `--bin-dir` / `-BinDir`
to override that, or `--no-launcher` / `-NoLauncher` for config only.

Publication uses reversible directory renames, a per-target lock, private
snapshots and an interruption recovery journal. It has a short name gap and is
not a power-loss durability guarantee. Managed symlinks are materialized without
writing external dotfiles; snapshots retain the original links. See the
[configuration and recovery guide](CONFIGURATION.md).
