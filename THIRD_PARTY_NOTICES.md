# Third-party components

This repository redistributes the upstream `zjstatus` and `multitask` releases,
plus repository builds of Monocle and a quit dialog. Their own sources are MIT
licensed; the source builds' SDK and other dependencies retain their separate
license terms.
The exact copyright and permission notices accompany the binaries and are also
copied into installed configurations. Current versions, hashes and source URLs are in
[VERSIONS.md](VERSIONS.md) and [versions.json](versions.json).

Normal setup deployment writes these notices to `third-party-licenses/` beside
the deployed config. Launcher-only installation copies helper code and pin
metadata; it does not deploy plugin binaries or their notices. A direct checkout
keeps the original notices in `licenses/`. Keep those files with redistributed
plugin copies. Both Rust builds also require the same
[standard library notices](licenses/rust-std.COPYRIGHT.txt). Keep that file
alongside each plugin notice. Setup verifies its digest and deploys it once.

| Component | Upstream | Verbatim notice |
| --- | --- | --- |
| zjstatus | <https://github.com/dj95/zjstatus> | [MIT notice](licenses/zjstatus.txt) |
| monocle | Compatibility build from [imsnif/monocle at ec980aba](https://github.com/imsnif/monocle/tree/ec980abab220a1ec0a4434b283ea160838219321) | [Original MIT and dependency notices](licenses/monocle.txt) |
| multitask | <https://github.com/leakec/multitask> | [MIT notice](licenses/multitask.txt) |
| confirm-quit | Adapted from [qdelettre/zellij-confirm at 9d15b816](https://github.com/qdelettre/zellij-confirm/tree/9d15b816523b92d98bcff0d921030ff26a044abf) | [Original MIT and dependency notices](licenses/confirm-quit.txt) |

## Source builds

| Component | Source and build notes | Dependency notices | MPL source archives |
| --- | --- | --- | --- |
| Quit confirmation | [Adapted dialog](plugin-sources/confirm-quit/README.md) | [Dependency licenses](plugin-sources/confirm-quit/THIRD_PARTY_LICENSES.txt) | [Source record](plugin-sources/confirm-quit/mpl-sources/README.md) |
| Monocle | [Compatibility build](plugin-sources/monocle/README.md) | [Dependency licenses](plugin-sources/monocle/THIRD_PARTY_LICENSES.txt) | [Source record](plugin-sources/monocle/mpl-sources/README.md) |

Both builds include the original MIT notice and dependency notices in the
combined files above. They ship corresponding sources for the MPL-2.0
dependencies `colored` and `option-ext`. Keep the notices and source availability
information with redistributed copies. Each build is pinned to an immutable
artifact commit. See [rebuild and publication steps](docs/CONTRIBUTING.md#rebuild-and-publish-a-bundled-plugin).

Zellij itself is [installed separately](docs/INSTALL.md#1-before-you-clone).
The optional [verified downloader](docs/INSTALLATION_OPTIONS.md#use-a-pinned-zellij-executable)
uses the release hashes in `versions.json`.
