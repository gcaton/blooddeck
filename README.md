# <img src="packaging/io.github.gcaton.blooddeck.svg" width="48" alt=""> blooddeck

blooddeck is a hobby project for using an Elgato Stream Deck on Linux. It's written in
[Blood](https://blood-lang.org/). So far, only the MK.2 has been tested on real hardware.

You can assign apps, commands, keyboard shortcuts and [plugins](docs/plugins.md) to keys
and save different layouts as profiles. Plugins made for Elgato's software aren't compatible.

[Getting started](#getting-started) · [Your first key](#your-first-key) · [Music EQ](#music-animation) ·
[Decks](#decks) · [Documentation](#documentation)

![The Home profile with 15 keys, four profiles below the deck and the library on the right](docs/images/window.png)

## Getting started

Quit any other software that uses the deck before starting blooddeck. You can edit profiles
without a deck connected.

### Flatpak

Run `uname -m` to check your architecture. Download `blooddeck-x86_64.flatpak` or
`blooddeck-aarch64.flatpak` from the [latest release](https://github.com/gcaton/blooddeck/releases/latest).
With [Flatpak installed](https://flatpak.org/setup/), run these commands in the download folder.

```sh
flatpak install --user "./blooddeck-$(uname -m).flatpak"
flatpak run io.github.gcaton.blooddeck
```

Flatpak can fetch the runtime from Flathub. To update, install the new bundle the same way
and choose **Quit** in the tray before reopening blooddeck.

Commands and external plugins run on the host, even with the Flatpak. Only use
[configs and plugins you trust](SECURITY.md#what-to-expect-from-the-app).

### Native build

On x86_64 or aarch64 Linux, install `just` and Python 3, then run these commands from the checkout.

```sh
just prereqs native
just window
```

The [packaging guide](packaging/README.md) covers build requirements, the desktop launcher
and building the Flatpak from source.

### Device access and plugin tools

If the deck stays disconnected or hotkeys don't work, check the [udev rules](packaging/60-blooddeck.rules).
Use the `hidraw` line for the deck, `uinput` for hotkeys and macros, and `i2c` for monitor controls.
An administrator can add just the lines you need to
[`/etc/udev/rules.d/60-blooddeck.rules`](https://www.freedesktop.org/software/systemd/man/latest/udev.html),
then run [`sudo udevadm control --reload`](https://www.freedesktop.org/software/systemd/man/latest/udevadm.html).

From a checkout, `just prereqs --udev` or `just prereqs native --udev` installs all three rules.
Reconnect the deck or reboot after installing the rules.

Some plugins need [additional tools](packaging/README.md#prerequisites) on the host.
Use `just prereqs --plugins` for Flatpak or `just prereqs native --plugins` for a native build.

## Your first key

Drag **Clock** from the **Library** onto an empty key. Under **When pressed**, choose
**Open an app** and select your calendar. Choose **Done** to return to the library.

Press the physical key to open the calendar. Click the key in the window to edit it.
Changes save automatically. By default, closing the window leaves blooddeck running in the
[tray](docs/usage.md#settings-and-the-tray) so the keys keep working.

## Music animation

In **Library → Profile templates**, select **Music**, then **Add Music**. The
[equaliser](docs/usage.md#music-animation) follows the default audio output using PipeWire's
`pw-record` on the host. The bottom row holds the playback controls and **Back**. The equaliser is one
of six [styles](docs/usage.md#music-styles), with others such as rings that spread on each beat and a glowing sound wave.

![Music profile on a 15-key deck with blue and purple equaliser bars above Previous, Pause, Next, Volume and Back](docs/images/music-eq.png)

## Decks

blooddeck uses the first deck it finds. Dials, touch strips and the Neo's extra screen aren't supported.

| Stream Deck models | Keys | Layout |
|---|---:|---|
| Pedal | 3 | 3 pedals, no screens |
| Mini, Mini MK.2, Mini Discord Edition, Module 6 | 6 | 3 × 2 |
| Neo, + | 8 | 4 × 2 |
| Original, V2, MK.2, MK.2 Scissor Keys, Module 15, Module 15 Scissor Keys | 15 | 5 × 3 |
| XL, XL V2, Module 32 | 32 | 8 × 4 |
| + XL | 36 | 9 × 4 |

Support for models other than the MK.2 is based on the `elgato-streamdeck` crate.
The [model tests](tests/e2e/test_models.py) simulate the original Stream Deck, Mini, XL, + and Pedal.
[Reports from real hardware](https://github.com/gcaton/blooddeck/issues/new?template=deck.yml) are welcome.

## Documentation

- [Using blooddeck](docs/usage.md) covers profiles, multi-action keys, themes, tray settings
  and [known limits](docs/usage.md#limits).
- The [plugin catalogue](docs/plugins.md) lists the bundled plugins, their settings and required tools.
- [Configuration](docs/config.md) covers `config.json`, backups and
  [moving a deck to another PC](docs/config.md#move-a-deck-to-another-pc).
- [Writing a plugin](docs/writing-plugins.md) explains the protocol with examples in Python and Blood.
- [Contributing](CONTRIBUTING.md) includes the [tests](CONTRIBUTING.md#tests) and
  [repository layout](CONTRIBUTING.md#layout).

## Licence

blooddeck is distributed under [GPL-3.0-or-later](LICENSE.md). [OpenDeck](https://github.com/nekename/OpenDeck)
was a reference for how it behaves. [`protocol.blood`](src/deck/protocol.blood) and
[`devices.blood`](src/deck/devices.blood) are derived from
[elgato-streamdeck](https://github.com/OpenActionAPI/rust-elgato-streamdeck) and remain available
under [MPL-2.0](LICENSES/MPL-2.0.txt).

[`packaging/fonts/make.py`](packaging/fonts/make.py) generates `src/looks/typeface.blood` and
`outlines.blood` from [Sofia Sans and Sofia Sans Semi Condensed](https://github.com/lettersoup/Sofia-Sans),
distributed under the [SIL Open Font License](packaging/fonts/OFL.txt).

See [Credits and licences](THIRD-PARTY-NOTICES.md) for Blood, wgpu-native and their dependencies.
To read the installed notices offline, open the `files/share/licenses/io.github.gcaton.blooddeck`
folder under the path printed by `flatpak info --show-location io.github.gcaton.blooddeck`.

OpenAI Codex helped write and test parts of the app, documentation, packaging and GitHub Actions workflow.

Not affiliated with Elgato.
