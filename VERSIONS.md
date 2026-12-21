# Selected versions

Generated from `versions.json`. Pins change only on an explicit update.

Zellij: **v0.46.1**. These pins select artifacts; CI records validation.

| Plugin | Tag / source commit | Artifact | SHA-256 |
| --- | --- | --- | --- |
| zjstatus | v0.25.0 | https://github.com/dj95/zjstatus/releases/download/v0.25.0/zjstatus.wasm | `282ceab219e56e1908c9fac33907241fe6c3e1ef7d85faab3e5f438cef87b8fe` |
| monocle | 4eccc83f586c0680aee0c16e5157e3d279f2a278 | https://raw.githubusercontent.com/abhi-k9/zellij-config/4eccc83f586c0680aee0c16e5157e3d279f2a278/plugin-sources/monocle/monocle.wasm | `a7e4b45003c5eecb346ba7845d47a1c991eca5cf5f2b7d6784f3558e7041f1b6` |
| multitask | v0.46.0 | https://github.com/leakec/multitask/releases/download/v0.46.0/multitask.wasm | `b8c548c31dc80ee2b36b5ee1015744e4d117dc5d61d69bea9e65ae8405f2dfb6` |
| confirm-quit | 4eccc83f586c0680aee0c16e5157e3d279f2a278 | https://raw.githubusercontent.com/abhi-k9/zellij-config/4eccc83f586c0680aee0c16e5157e3d279f2a278/plugin-sources/confirm-quit/confirm-quit.wasm | `59d6d369ab22dacaebad8673404cbe3c39742e035a9653ba88f0a840f289121a` |

Entries with `source: "bundled"` are repository-built plugins pinned to an
immutable artifact commit, not GitHub releases. Launch/setup use the verified
bundled bytes without downloading. `versions check` and `versions update --all`
leave these builds alone; explicit plugin updates require rebuilding and review.
See the [quit-confirmation build guide](docs/QUIT_CONFIRMATION.md) and
[Monocle compatibility build](plugin-sources/monocle/README.md).

## Change repository pins

For everyday updates, [use your package manager for Zellij](docs/INSTALL.md#update-or-revert-zellij)
and [Git for the config and launcher](docs/INSTALL.md#update-the-checkout).
If a manual copy takes precedence, [switch back to the package](docs/MIGRATE.md).

Maintainers can choose a command below from the full source checkout.

```sh
python3 tools/manage.py versions check
python3 tools/manage.py versions update --all
python3 tools/manage.py versions update --plugin zjstatus=latest
python3 tools/manage.py versions update --zellij latest
python3 tools/manage.py versions update --zellij v0.46.1
```

On Windows use `py -3` or `python` instead of `python3`.

`versions check` contacts GitHub and reports selected versus latest tags without changing
source files. A successful lookup exits 0 even when tags differ; it does not test
compatibility or imply that a different tag is newer. The launcher's `--check-updates`
command has its own 0/1/2 status contract; see the [configuration guide](docs/CONFIGURATION.md#update-notices).

A plugin update downloads and verifies the selected WASM files and upstream notices
before changing pins, bundled bytes, licenses and generated references. Selecting a
Zellij version records release asset digests and leaves the installed executable alone.
To test that release, [install an isolated binary](docs/INSTALLATION_OPTIONS.md#use-a-pinned-zellij-executable)
with `install-zellij` and select it with `ZJ_ZELLIJ_BIN`. Otherwise checks use PATH.

Review `git diff` and [run the checks](docs/CONTRIBUTING.md#run-the-checks-from-a-fresh-checkout)
before committing. Use a fresh launcher session to test changes.

If a new plugin release has no published GitHub digest, provide a trusted digest with
`--sha256 NAME=HEX`; the updater refuses to treat its own computed hash as independent
verification. Updates never select prereleases through `latest`. A trusted hash proves
artifact identity, not compatibility: test the selected Zellij/plugin combination
before adopting it. See the [local preferences and migration guide](docs/GENERALIZATION.md).
