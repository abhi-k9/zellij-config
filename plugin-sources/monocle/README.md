# Monocle compatibility build

This repository build retains Monocle's file/content search behavior while
using the Zellij 0.46.1 SDK. The Linux terminal smoke test exercises this
build on the matching host. The original source is
[Monocle v0.100.2](https://github.com/imsnif/monocle/tree/ec980abab220a1ec0a4434b283ea160838219321),
with its [MIT notice](LICENSE.md) preserved. The upstream tag still declares
Cargo package version 0.100.1; this build does not invent an upstream release.

The upstream WASM uses zellij-tile 0.41.2. Newer Zellij mouse-hover events fail
to deserialize in that SDK and panic at `register_plugin!(State)`. The local
source changes are recorded in [UPSTREAM_CHANGES.patch](UPSTREAM_CHANGES.patch).
The patch records the SDK changes, the release build profile and the worker
and display fixes below. The [upstream project](https://github.com/imsnif/monocle/tree/ec980abab220a1ec0a4434b283ea160838219321)
retains its original documentation and development examples.

## Follow a search

1. A key event updates the query in `State`. As the user types, the plugin
   writes the query to `/data/current_search_term` and wakes the file-name and
   file-content workers. Esc clears a nonempty query. A second Esc hides the pane.
   [Event handling and worker registration](src/main.rs)
2. Each worker searches its own index of the mounted `/host` directory. Large
   files stay searchable by name even when the content worker skips their lines.
   Each worker retains only its latest 100 highest-ranked matches and drops
   stale replies when typing outruns a search. Each reply also
   includes its search term so the UI can discard results that arrive late.
   [Workers](src/backend_workers.rs)
3. The UI combines results according to the selected filter. A filename takes
   one row and a content match takes two. When results change, selection follows
   the previous path and line if they still fit on screen. Match highlighting
   uses character indices, while clipping measures visible terminal columns.
   Control characters render as spaces. File operations use the original path.
   [Result types](src/search_results.rs) · [Pane rendering](src/ui/mod.rs)
4. Unused result rows get padded so the shortcut hints stay in place. The
   bottom row chooses the longest labels that fit alongside the scan indicator.
   Its width calculation reserves all three animation dots even on frames with
   fewer dots. [Selection hints](src/ui/selection_controls_area.rs) · [Control labels](src/ui/controls_line.rs) · [Scan indicator](src/ui/loading_animation.rs)

Keep explanatory notes for the vendored Rust source here. With the pinned
toolchain, even comment-only Rust edits can change the rebuilt WASM digest.

## Maintenance scope

Keep this as an upstream compatibility build: retain upstream search/UI behavior
and keep local changes focused on compatibility, resource use and safety.
[Upstream PR #20](https://github.com/imsnif/monocle/pull/20) tracks the SDK/API
compatibility work. Prefer a compatible upstream release artifact once it has
passed filename/content search and mouse-event checks with the selected host;
review its notices and hashes before changing the inventory back to a release pin.

Updating the core Zellij pin does not update this source tree's SDK or Cargo
lock. Review those together when changing hosts; a successful WASM compilation
does not establish host event-payload compatibility. Avoid adding independent
search/UI features to this copy solely because its source is vendored here.

## Build and verify

Install Rust with its official toolchain installer and Python 3.10+. This
project selects Rust 1.100.1 and wasm32-wasip1 through rust-toolchain.toml.
Run from this directory in a full checkout:

```sh
python3 build.py
python3 build.py --check
```

The check compares the [shared Rust notices](../../licenses/rust-std.COPYRIGHT.txt)
with the pinned compiler’s `COPYRIGHT-library.html`. Include that file with
redistributed WASM copies, alongside the plugin and dependency notices.

Use `python` on Windows. The helper fixes Cargo's output directory explicitly,
normalizes source/cache paths for the compiled output, and uses Cargo.lock.
Check mode verifies the bundled MPL source archives against Cargo.lock, checks
the dependency notice inventory against the WASM dependency tree and
compares the rebuilt WASM with the colocated and repository plugin copies.

The plugin source is MIT licensed; dependency code retains its own terms.
[THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt) includes the complete
dependency notices and source availability details. Unmodified MPL source
archives are retained in [mpl-sources](mpl-sources/README.md).

## Behavioral validation

Parser success does not test plugin compatibility. In a disposable session,
launch the built WASM, approve its existing permissions, search a known file
name and a marker in its contents, then inject or exercise mouse hover, click
and scroll events in the floating pane. The search UI must remain usable and
never show `ERROR IN PLUGIN`. Repeat with the actual launcher after updating
the managed artifact pin. Native Windows mouse input still needs an on-machine
check; a Linux PTY test does not establish Windows terminal behavior.
