# Third-party components

The only third-party plugin shipped here is the unmodified
[zjstatus release](https://github.com/dj95/zjstatus/releases).
See [selected versions](VERSIONS.md) for the release URL and SHA-256 and
[versions.json](versions.json) for the machine-readable pins.

Keep the [upstream MIT copyright and permission notice](licenses/zjstatus.txt)
and [dependency notices and source links](licenses/zjstatus-dependencies.txt)
with redistributed copies. The latter includes the complete source locations
for the MPL 2.0 packages `colored` and `option-ext` in the upstream dependency
tree. Setup copies both notices to `third-party-licenses/` in a separate
deployment. A launcher-only installation copies no plugin binaries.
Keep historical notices with their corresponding backups.

[Zellij](https://github.com/zellij-org/zellij) and its built-in plugins are
[installed separately](docs/INSTALL.md#1-before-you-clone). The optional
[verified downloader](docs/INSTALLATION_OPTIONS.md#use-a-pinned-zellij-executable)
uses the release hashes in `versions.json`.
