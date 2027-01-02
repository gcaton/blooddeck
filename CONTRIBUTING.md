# Contributing

Bug reports, deck reports, ideas and pull requests are all welcome.

## Reporting something

[Open an issue](https://github.com/gcaton/blooddeck/issues/new/choose) and pick the form that fits.
Check the [existing issues](https://github.com/gcaton/blooddeck/issues?q=is%3Aissue) and
[known limits](docs/usage.md#limits) first.

**Only the MK.2 has been tried on real hardware**, so a report from any [other deck](README.md#decks)
helps, even if everything worked.

For a security problem, [report it privately](SECURITY.md) instead.

Issues are public. `config.json` can hold commands, macro text, addresses and folder names, so paste only the
part that matters and read it through first. Never post `discord.json`, `discord-token.json` or other
files with passwords or tokens.

## Changing the code

For a new plugin, a new deck protocol or a change to how something works, open an issue first so we can agree on
it before you put in the time. Small fixes can go straight to a pull request.

1. Fork the repository and make a branch.
2. Set up the [native build](README.md#native-build). `just` lists every command.
3. Make the change, with tests. Unit tests sit beside the code as `NAME_tests.blood`, and end-to-end
   tests are in [`tests/e2e/`](tests/e2e/).
4. Run `just test` as you go, then everything under [Tests](#tests) before you open the pull request.
   GitHub checks, lints, runs the unit tests and builds each pull request, but doesn't run `just e2e`, so say if you did.

`just e2e` uses a pretend deck and leaves yours alone. `just window` and the deck commands use your real one.

- [Layout](#layout) says what is in each folder and how to add a deck model.
- [Writing a plugin](docs/writing-plugins.md) covers your own plugins and [adding one to the app](docs/writing-plugins.md#adding-one-to-the-app).
- [AGENTS.md](AGENTS.md) explains how the parts fit together. It is written for coding agents, but
  [that section](AGENTS.md#how-it-fits-together) is useful to anyone.

## Pull requests

- Keep each one to a single change.
- Pull requests are squashed into one commit, so give yours a
  [conventional](https://www.conventionalcommits.org/) title, such as `fix: keep the timer running on unplug`.
- Say what changed, why, and how you tested it. Name the deck if you used a real one, and add a screenshot if
  the window or keys look different.
- Update the [README](README.md) and any [guides](README.md#documentation) affected by the change.
- Add the source and licence of any code, data, fonts or artwork you bring in to
  [Credits and licences](THIRD-PARTY-NOTICES.md).

Contributions are distributed under the project's [licence](README.md#licence), GPL-3.0-or-later. `protocol.blood` and
`devices.blood` in `src/deck/` stay under MPL-2.0.

## Tests

Use the [native build prerequisites](packaging/README.md#native-requirements). Build test binaries outside the checkout
so a launcher or login entry can keep using `build/blooddeck-window`.

```sh
just check
just lint
just test
mkdir -p /tmp/blooddeck-check
"${BLOOD:-$HOME/.blood/bin/blood}" build blooddeck.main -o /tmp/blooddeck-check/blooddeck
"${BLOOD:-$HOME/.blood/bin/blood}" build blooddeck.window.main -o /tmp/blooddeck-check/blooddeck-window
just e2e
```

`just test` runs Blood unit tests and [installer tests](packaging/test_prereqs.py).
`just test -k brightness` filters the Blood tests by name. `just ci` leaves out the window build
and end-to-end tests.

`just e2e` builds the window and counter in `~/.cache/blooddeck-e2e` by default. The
[test harness](tests/e2e/harness.py) runs the real app against a pretend deck on a hidden
desktop with its own config and session bus. Hotkeys and macros type into a file through
`BLOODDECK_UINPUT`. The tests leave your deck, config and running app alone.

After `just flatpak`, run `just e2e-flatpak` to check the installed app separately. It starts
with a temporary home and a private desktop, closes to the tray, opens the same window again
and quits. This check disables host commands, network and access to the deck.

The suites need GNOME's `mutter` with XWayland, `dbus-daemon`, `xprop`, ImageMagick, `curl`,
`openssl` and Python with PyGObject, Pillow and `websocket-client`. Local HTTP, HTTPS and
WebSocket servers simulate the speed test, Key Lights, a Hue Bridge, OBS and Home Assistant. Bing,
weather, idle and lock events, desktop controls, audio and Discord use stand-ins. Suites run in parallel.

Use `just e2e apps colors themes` to check the app picker, key colours and animations, or
`just e2e --repeat 5 plugins` to repeat one suite. `BLOODDECK_E2E_KEEP=1` keeps the files each run made.

`BLOODDECK_DEVICE=/dev/hidrawN` makes the app use that device and no other. The tests name a
pseudo-terminal there, and the model in `BLOODDECK_PRODUCT`, such as `006c`.

## Layout

Blood unit tests sit beside what they test, as `NAME_tests.blood`.

| Folder | What is in it |
|---|---|
| [`src/app/`](src/app/) | `window` runs the main loop, `views` and `theme_form` draw the window, `surface` applies themes, `host` runs plugins, `visual_host` runs the helpers of full-profile visuals and `deck` handles hardware. Also `state`, `config`, `templates`, `saving`, `transfer`, `import_review`, `backup` and the CLI (`main`) |
| [`src/deck/`](src/deck/) | Deck models, wire formats, Linux hidraw access, drawing and encoding key pictures |
| [`src/forms/`](src/forms/) | Key and profile editors, app picker and icon browser |
| [`src/looks/`](src/looks/) | Icons, colours, palettes, animations, fonts and plugin drawings |
| [`src/plugins/`](src/plugins/) | Plugin messages, restarts, catalogue, device integrations, timekeeping, command checks and service connections. `bundled` dispatches plugins. `measuring` and `sensors` read the computer |
| [`src/desktop/`](src/desktop/) | D-Bus, file chooser, tray icon, title bar, virtual keyboard, monitors and Elgato light discovery and control |
| [`docs/`](docs/) | User guides, plugin reference and screenshots |
| [`examples/`](examples/) | Example plugins in Python and Blood |
| [`tests/e2e/`](tests/e2e/) | End-to-end tests |
| [`.github/workflows/`](.github/workflows/) | Lint, unit test and build pull requests and `main`. Build the Flatpaks and [publish a GitHub release](packaging/README.md#a-new-version) |
| [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/) | Forms for bugs, deck reports and ideas |
| [`packaging/`](packaging/) | Prerequisite installer, Flatpak, desktop entry, app icon, font licence and udev rules |
| [`LICENSES/`](LICENSES/) | Licence texts for the code and libraries listed in [Credits and licences](THIRD-PARTY-NOTICES.md) |
| `build/` | Local programs built by `just`, ignored by Git |

To add a model that uses an existing protocol, add a row to `all` in [`devices.blood`](src/deck/devices.blood)
with its USB product ID, columns, rows, picture size and rotation. A new protocol also needs a
`Wire` there and its reports in [`protocol.blood`](src/deck/protocol.blood).
