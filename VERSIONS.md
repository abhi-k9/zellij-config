# Selected versions

Generated from `versions.json`. Pins change only on an explicit update.

Zellij: **v0.46.1**. These pins select artifacts; CI records validation.

| Plugin | Tag / source commit | Artifact | SHA-256 |
| --- | --- | --- | --- |
| zjstatus | v0.25.0 | https://github.com/dj95/zjstatus/releases/download/v0.25.0/zjstatus.wasm | `282ceab219e56e1908c9fac33907241fe6c3e1ef7d85faab3e5f438cef87b8fe` |
| monocle | 7691510b995ca4374a74dc8d2f92f8ce3b72977d | https://raw.githubusercontent.com/abhi-k9/zellij-config/7691510b995ca4374a74dc8d2f92f8ce3b72977d/plugin-sources/monocle/monocle.wasm | `1480f38f54cde3275d88abaab3137400cb816b13bd44f94c63d7e4eeebc148c6` |
| multitask | v0.46.0 | https://github.com/leakec/multitask/releases/download/v0.46.0/multitask.wasm | `b8c548c31dc80ee2b36b5ee1015744e4d117dc5d61d69bea9e65ae8405f2dfb6` |
| confirm-quit | 7691510b995ca4374a74dc8d2f92f8ce3b72977d | https://raw.githubusercontent.com/abhi-k9/zellij-config/7691510b995ca4374a74dc8d2f92f8ce3b72977d/plugin-sources/confirm-quit/confirm-quit.wasm | `9a8d2b03e9d18d2ee41a814e61bcb69499e9550fd22279ef6e6e84f764395c60` |

Entries with `source: "bundled"` are repository-built plugins pinned to an
immutable artifact commit, not GitHub releases. Launch/setup use the verified
bundled bytes without downloading. `versions check` and `versions update --all`
leave these builds alone; explicit plugin updates require rebuilding and review.
See the [quit-confirmation build guide](docs/QUIT_CONFIRMATION.md) and
[Monocle compatibility build](plugin-sources/monocle/README.md).

## Change versions when you choose

Run these commands from the full source checkout, not a copied launcher helper.

```sh
python3 tools/manage.py versions check
python3 tools/manage.py versions update --all
python3 tools/manage.py versions update --plugin zjstatus=latest
python3 tools/manage.py versions update --zellij latest
python3 tools/manage.py versions update --zellij v0.46.1
python3 tools/manage.py install-zellij --bin-dir ~/.local/bin
./check.sh
./launcher/zj --config-dir . attach --create project
```

On Windows use `python` instead of `python3` and `launcher/zj.cmd` to start.

`versions check` contacts GitHub and reports selected versus latest tags without changing
source files. A successful lookup exits 0 even when tags differ; it does not test
compatibility or imply that a different tag is newer. The launcher's `--check-updates`
command has its own 0/1/2 status contract; see the [configuration guide](docs/CONFIGURATION.md#update-notices).

A plugin update downloads and verifies the selected WASM files and upstream notices
before changing pins, bundled bytes, licenses and generated references. Selecting a
Zellij version records the release asset digests; it does not download or replace the
executable until `install-zellij` is run. On Windows choose a binary directory on PATH
instead of copying the Unix `~/.local/bin` example unchanged.

Checks use the executable selected by PATH or `ZJ_ZELLIJ_BIN`, not the manifest tag.
After installing a different Zellij version, verify that executable with `--version`
and point `ZJ_ZELLIJ_BIN` at it when testing multiple installations.

Review `git diff` and run the checks before committing. A direct checkout is the live
source configuration; new launcher sessions use its updated pins without setup.
A separately deployed copy needs setup again. The Zellij executable changes only
through the explicit install-zellij command (or your package manager). Updating installed
standalone launcher copies is a separate `install --launcher-only` operation.

If a new plugin release has no published GitHub digest, provide a trusted digest with
`--sha256 NAME=HEX`; the updater refuses to treat its own computed hash as independent
verification. Updates never select prereleases through `latest`. A trusted hash proves
artifact identity, not compatibility: test the selected Zellij/plugin combination
before adopting it. See the [local preferences and migration guide](docs/GENERALIZATION.md).
