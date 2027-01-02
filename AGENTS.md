# Working on blooddeck

[`README.md`](README.md) covers setup and links to the [user guides](README.md#documentation).
[`CONTRIBUTING.md`](CONTRIBUTING.md#layout) describes the folder layout. [`docs/writing-plugins.md`](docs/writing-plugins.md)
covers plugin messages and how to add a bundled plugin. Keep these docs up to date with the code.
This file has what they leave out.

`~/repos/OpenDeck` is a reference for behaviour only. Never change or commit anything there.

## Rules

- Use the official [Blood skill](https://github.com/anomalyco/blood/tree/HEAD/skills/blood) for Blood development.
  Check version-specific syntax and APIs against the toolchain pinned in `package.blood`.
- Ask before each commit and each push. Use conventional commits (`feat:`, `fix:`, `docs:` ...), with a short
  bullet list in the body for anything larger.
- The app may be running on the real deck. Don't stop it, and don't touch `~/.config/blooddeck` or `~/.config/autostart`.
- Start at login may point at `build/blooddeck-window`. Put test builds outside the repo instead of using
  `just build-window`, and don't use `just window`, which opens the app with the real config and deck.
- The deck commands (`just info`, `brightness`, `draw`, `watch`) talk to the real deck too. Use `just e2e` to try things.

## Commands

`just` lists all recipes. They call `~/.blood/bin/blood`, or `$BLOOD`.

```sh
just test                      # all unit tests
just test -k brightness        # those with this in their name
just e2e                       # all end-to-end tests; builds into ~/.cache/blooddeck-e2e
just e2e plugins               # one of them, tests/e2e/test_plugins.py
just e2e --repeat 5 plugins    # look for a rare failure
```

While editing, `just test` is enough. Before calling something done, all of these must pass, with no lint findings:

```sh
just check
just lint
just test
~/.blood/bin/blood build blooddeck.main -o /tmp/blooddeck-check/blooddeck
~/.blood/bin/blood build blooddeck.window.main -o /tmp/blooddeck-check/blooddeck-window
```

Create `/tmp/blooddeck-check` first. `just ci` is not enough: it leaves out the window program and the end-to-end tests. Run `just e2e` when
the window, plugins, config or deck handling changed.

## How it fits together

**Namespaces don't follow folders.** `src/app/window.blood`, `views`, `saving`, `host` and `deck` are all
`blooddeck.window`; most other files are `blooddeck.NAME` whatever their folder.

**Two programs, three roles.** `blooddeck.main` is the command line. `blooddeck.window.main` is the app, and also every
bundled plugin: the app starts itself again with `--plugin NAME`, which goes to `blooddeck.bundled.run`.

**One loop.** `run` in `window.blood` owns everything. Signals, the tray, the deck, the plugin socket and each plugin are
file descriptors it watches; each event becomes a `Msg` that changes the one `State`. `views.blood` only draws `State` and
sends `Msg`s. `state.blood` does no input or output, so logic there can be unit tested. Nothing in the loop may block: slow
work, such as finding devices on the network, belongs in a plugin's process.

**Config changes go through `saving.blood`.** `save` refuses to write when the file on disk differs from what the app last
read, or has mistakes, so an edit made elsewhere is never lost. `commit` adds undo. `use_config` switches to new text and starts or stops
plugins to match. A file edited elsewhere is noticed on the one-second tick, and clears the undo history.

**Closing descriptors.** Those the window watches go in `State.closing`, and are closed after its next round. Closing one at
once frees its number for a new connection, which the window would take for the old one.

**Keys are drawn offscreen** by `render.blood`, with the same text engine as the window, and encoded for the model in
`devices.blood`. Plugins that show an amount send SVGs made by `meters.blood` and `faces.blood`.

**Visuals** are animations that move with numbers from a helper process instead of the clock, see `visuals.blood`. Every round of
the loop, `sync_visuals` in `visual_host.blood` starts or stops the helpers to match the config, and tells each the deck's size and the style
while its frames can be seen, or to stop. Its `set_frame`s are drawn by `State.advance_live`. `sync_deck` stops drawing moving keys
after 25 ms so that presses are handled, then goes on in the next round with the newest frame. Tests must never start the real
`pw-record`, which would listen to the computer: `harness.py` puts a silent stand-in first in `PATH`, which a test can replace.

**Capabilities.** Functions list what they touch in `needs { ... }`, so a new effect has to be added all the way up to `main`.
C functions beyond what `std` declares must also be named in `ffi` in `package.blood`.

**End-to-end tests** run the real app with a pretend deck on a pty, on a private D-Bus and hidden desktop, see
`tests/e2e/harness.py`. It describes how decks talk separately from `devices.blood` on purpose; don't make it share the app's table.
Each test is a separate process and all run at once, so they can't share files or ports.

**The version** is in `package.blood`, `src/app/about.blood` and the metainfo file in `packaging/`; `just e2e about` compares them.
Don't change it: the Flatpak workflow sets it in the release tag only, see [`packaging/README.md`](packaging/README.md#a-new-version).
It picks the version from commit types, so the type in a pull request's title matters.
