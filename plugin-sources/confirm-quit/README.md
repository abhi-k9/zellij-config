# Quit confirmation plugin

This bundled build adapts the quit-dialog pattern from
[qdelettre/zellij-confirm](https://github.com/qdelettre/zellij-confirm/tree/9d15b816523b92d98bcff0d921030ff26a044abf)
under its [MIT license](LICENSE). It is a local adaptation, not an upstream
release artifact. Source, dependencies and the toolchain are committed together.

[User guide and display styles](../../docs/QUIT_CONFIRMATION.md) ·
[Build and publish](../../docs/CONTRIBUTING.md#rebuild-and-publish-a-bundled-plugin) ·
[Manual tests](../../cheatsheets/verification-checklist.html#item-13)

## How confirmation works

[The plugin](src/main.rs) handles a single fixed question. An unmodified
`y` calls Zellij’s client Quit. It never executes a shell or `kill-session`.
The last client leaving through Quit stops the running programs.

`display_style` selects a floating popup or a pinned, borderless status
line. Both request `ChangeApplicationState`. Status also requests
`ReadApplicationState` and subscribes to geometry updates before permission
approval so it can position the line as soon as the initial state arrives.

The plugin subscribes to keys only after approval. Denial closes the dialog.
Confirmation requires a rendered question, which prevents the permission
answer, an invalid style or an undersized pane from triggering Quit.
[Display requirements and answer keys](../../docs/QUIT_CONFIRMATION.md#choose-a-display-style)

## Build and verify

From this directory in the full checkout, run `python3 build.py --check`
(Windows `py -3 build.py --check`). The [shared instructions](../../docs/CONTRIBUTING.md#rebuild-and-publish-a-bundled-plugin)
cover the pinned toolchain, digest checks and two-commit publication process.
This adaptation pins `zellij-tile` 0.46.1. Keep the reviewed source and
artifact together when changing the SDK.

## Dependency notices and source availability

[Dependency notices](THIRD_PARTY_LICENSES.txt), the [MPL source record](mpl-sources/README.md)
and [Rust notices](../../licenses/rust-std.COPYRIGHT.txt) accompany the build.
Preserve the [redistribution notices](../../THIRD_PARTY_NOTICES.md) with the WASM.
Dependencies retain their own license terms.

## Behavioral validation

Use disposable sessions and repeat with popup and status styles and both bars.

- [ ] Deny permission. The dialog closes and the session stays alive.
- [ ] Open it again and grant the reviewed permissions. The question appears
  and stays open after Enter or a modified **y**.
- [ ] Resize the terminal, then cancel with **Esc**. Check that the pane
  geometry returns to normal and the prompt can open again.
- [ ] Connect two clients. Confirm with an unmodified **y** in one client.
  Only that client should exit.

Follow [the quit checklist](../../cheatsheets/verification-checklist.html#item-13).
