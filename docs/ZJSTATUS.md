# Optional status bar

Use **zjstatus** for keyboard hints, numbered tabs and a clock. Keep
**compact-bar** for a smaller built-in interface with no external plugin.
Both use one row. No special font is required for the enhanced bar.

## Compare two sessions

Run these in separate terminal windows outside Zellij. Pick unused names.
The commands work in PowerShell, Command Prompt, Bash, Fish and zsh.
Run `zj doctor -n zjstatus` first. Look for `verified bundle` or `verified cache`.
If you see a warning, [check the files](CONFIGURATION.md#how-the-launcher-verifies-plugins)
before starting offline.

```sh
zj -s compare-default -n default
zj -s compare-zjstatus -n zjstatus
```

- [ ] In the first window expect the compact bar with `main` and `shell`.
- [ ] In the second, [review the permissions](CONFIGURATION.md#plugins-and-permissions).
  Even with Git off, zjstatus asks to read and change application state
  and run commands. If you trust the plugin, click its row and press **y**.
  A second tab may ask separately. Decline and use `default` if unsure.
- [ ] Look for `NORMAL` and `[1:main]  2:shell`. Press **Ctrl+t** for
  `x:Close` and **Esc** to return. Neither launch saves the layout.
- [ ] Press **Ctrl+o**, then **d** to detach. Confirming Quit instead
  ends the whole session for all attached clients.

## Read the row

Examples at a comfortable width, with spacing shortened for this page:

```text
 NORMAL                                 [1:main]  2:shell   studio  15:42
 PANE     r:Right d:Down x:Close  [1:main]  2:shell   studio  15:42
 TAB      n:New x:Close r:Rename  [1:main]  2:shell   studio  15:42
 SESSION  h:Keys d:Detach q:Quit   [1:main]  2:shell   studio  15:42
 LOCKED   F12 unlock                     [1:main]  2:shell   studio  15:42
```

**Mode and hints.** Blue means Normal. Green marks Pane (**Ctrl+p**),
mauve Tab (**Ctrl+t**), pink Session (**Ctrl+o**), lavender Scroll,
peach Resize, teal Move and yellow Search. Gray marks Locked. Red
draws attention to prompts and synchronized input. Press the displayed
key to unlock. The launcher adjusts the hint for `--lock-key "Ctrl g"`.
Hints describe the managed bindings. For personal remaps edit the matching
`mode_*` strings in [the layout](../layouts/zjstatus.kdl) or
[search the effective keys](QUICK_START.md#find-a-shortcut).

**Tabs.** Brackets and blue fill identify the active tab. Numbers start
at one, even with duplicate names. Use **Ctrl+t**, then **1** through **9**,
or use the arrows in Tab mode for higher numbers. Click inside a visible
tab label to focus it. With more than three tabs, `<2` means two earlier
tabs are omitted and `3>` means three later tabs are omitted.

| Marker | Meaning |
| --- | --- |
| Red `SYNC` before a tab | Input can go to multiple panes. Stop typing commands until you check the intended tab. **Ctrl+t**, then **s** toggles sync on that tab. |
| `F` after a tab | A pane is fullscreen. **Ctrl+p**, then **f** toggles it. |
| `+` after a tab | The tab has a floating pane, possibly hidden. **Ctrl+p**, then **w** toggles floating panes. |

Markers can appear together. The floating marker reports presence, not
a visible count. A swap name such as `vertical` appears when available.
Click the name to cycle arrangements, or run `zj action next-swap-layout`.

**Narrow windows.** Mode, hints and tabs share the left side so they can use
the full width when the right group (session, swap, optional Git and clock)
disappears. The shorter hints
leave room for both default tabs at 80 columns in Pane, Tab and Session
modes. At 40 columns you
might see just `NORMAL     [1:main]  2:shell`. Longer hints can hide
some tabs and warnings. **A missing marker does not
prove sync is off.** Return to Normal and widen before typing. The plugin
limits tab count, not individual name widths. An exceptionally long tab
name can wrap out of view. Use **Ctrl+t**, then **r** to shorten it.

## Show, hide or change the bar

- [ ] Press **Ctrl+p**, then **Shift+z** twice. The current bars hide
  and return. From a pane, `zj action hide-bars`, `zj action show-bars`
  and `zj action toggle-bars` control visibility across tabs.
- [ ] Press **Ctrl+p**, then lowercase **z**. Only pane frames change.
  The saved zjstatus layout defaults frames off. Set `--pane-frames on`
  for persistent borders. A one-off `-n` respects your current setting.
- [ ] For another bar in the same session, **adding** a layout creates
  two new tabs. From the config directory run
  `zj action new-tab --layout ./layouts/zjstatus.kdl` or substitute
  `default.kdl`. Use `.\layouts\zjstatus.kdl` in Command Prompt.
  Existing panes stay on the old tabs. This loads the source layout
  through the running server and can trigger Zellij's own download.
  For verified offline use, prefer a fresh session through `zj`.

Hiding a bar keeps its implementation. There is no safe general in-place
switch. In testing, `override-layout` with both retention flags left two
bars. Dropping retention can remove unrelated panes or plugins.

## Save or restore the layout

Run these from the checkout. On Windows use `py -3` in place of `python3`.
For separate deployments use the [target directory](GENERALIZATION.md)
in place of `.` after `--config-dir`.

```sh
python3 tools/manage.py configure --config-dir . --layout zjstatus --dry-run
python3 tools/manage.py configure --config-dir . --layout zjstatus
zj -s bar-check
```

- [ ] The preview reports `"layout": "zjstatus"` without writing. After
  saving, check the bar in the new session. Reattaching keeps the old bar.
- [ ] To restore the compact bar for future sessions, detach and run
  `python3 tools/manage.py configure --config-dir . --layout default`.
  Start `zj -s compact-check`. Other explicit preferences stay intact.

## Clock and Git

- [ ] Run `python3 tools/manage.py configure --config-dir . --timezone UTC`.
  Start a fresh session with `-n zjstatus` and compare the 24-hour clock
  with UTC. Portable uses UTC and classic uses America/Denver. The plugin
  uses the [configured zone](GENERALIZATION.md#timezones-and-optional-commands).
  It does not detect your system zone. For custom KDL, change
  `datetime_format` to `%a %d %b | %H:%M` to restore the date, `%I:%M %p` for 12 hours or
  `%H:%M %Z` for a zone label.
- [ ] To opt in, run `python3 tools/manage.py configure --config-dir . --git-status on`.
  Launch a fresh `zj -s branch-check -n zjstatus` **from a repository**.
  At sufficient width `start:main` means the starting directory is on
  branch `main`. Moving between panes or running `cd` does not retarget it.
  Focused-directory updates proved unreliable in v0.25.0.
- [ ] Disable with `python3 tools/manage.py configure --config-dir . --git-status off`.
  Start a fresh session. The label disappears. Git is off in portable
  and on in classic unless overridden.

Each enabled bar requests `git symbolic-ref --quiet --short HEAD` with a
60-second interval. It uses local Git directly and displays only standard
output. Missing Git, a detached HEAD or a non-repository leaves no label.
A long branch can hide the right group. Upstream can [repeat requests
while one is pending](https://github.com/dj95/zjstatus/issues/327).

For a missing bar try `zj action show-bars`, widen the terminal and check
`zj doctor`. Use the [offline checklist](QUICK_START.md#start-without-a-network-connection)
to test the verified local copy. Plain `zellij` ignores launcher preferences.
