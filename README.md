# blooddeck

Spike: a native stream controller app written in [Blood](https://blood-lang.org/). No HTML, no
webview, no legacy plugins. Linux and Stream Deck MK.2 only.

Needs Blood 0.0.26 in `~/.blood`, Clang 16+, `just`, and udev rules that give you access to the
deck. Quit other deck software first, or both will draw on the same keys.

Run `just` to list commands, `just watch` for the demo.

| File | Role |
|---|---|
| `protocol.blood` | MK.2 wire format, pure code |
| `hid.blood` | Linux hidraw access |
| `art.blood` | Key pictures drawn in code |
| `main.blood` | Command line |

## Licence

GPL-3.0-or-later, see `LICENSE.md`. Informed by [OpenDeck](https://github.com/nekename/OpenDeck)
(GPL-3.0-or-later). `protocol.blood` is derived from
[elgato-streamdeck](https://github.com/OpenActionAPI/rust-elgato-streamdeck) (MPL-2.0).

Not affiliated with Elgato.
