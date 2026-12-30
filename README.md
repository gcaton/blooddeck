# blooddeck

Spike: a native stream controller app written in [Blood](https://blood-lang.org/). No HTML, no
webview, no legacy plugins. Linux and Stream Deck MK.2 only.

Needs Blood 0.0.26 in `~/.blood`, Clang 16+, `just`, and udev rules that give you access to the
deck. Quit other deck software first, or both will draw on the same keys.

Run `just` to list commands, `just watch` for the terminal demo, `just window` for the window.

The window also needs `wgpu-native` v29 (library in `/usr/local/lib`, headers in
`/usr/local/include/webgpu`), a Vulkan driver, and development packages for Wayland, XCB,
xkbcommon, FreeType, HarfBuzz and Fontconfig.

## Config

The window app reads `~/.config/blooddeck/config.json` at start and writes an example if there is
none. Saved changes apply within about a second; a file with mistakes is ignored and the window says
why. Keys are numbered 0 to 14, left to right, top to bottom. Each key can have a
`label`, an `icon` and at most one action:

| Field | Example | Does |
|---|---|---|
| `run` | `["xdg-open", "."]` | Starts a program (no shell) |
| `profile` | `"more"` | Switches profile |
| `hotkey` | `"ctrl+shift+t"` | Types a key combination |
| `plugin` | `"counter"` | Hands the key to a plugin |

`icon` is a picture file (PNG, JPEG, WebP or SVG; `~/` works, other paths are relative to the config
folder) or the name of an installed app's icon, such as `"firefox"`.

Or edit keys in the window: click one, fill in the form, press Enter or Save. Saving rewrites
`config.json` in a standard layout. Commands take quotes, but `~`, `$VAR` and pipes need
`sh -c '...'`. Profiles and plugins can only be added in the file. Unknown fields in the file are
refused, so a misspelt one is never dropped.

Hotkeys need write access to `/dev/uinput`. They send key positions, so letters follow a US layout.

Closing the window hides it in the tray when the desktop has one; otherwise it quits.
`just autostart-on` starts it hidden at login, `just autostart-off` undoes that.

The deck can be unplugged and plugged back in at any time, or be missing at start.

## Plugins

A plugin is any program, in any language. List it under `plugins`:

```json
"plugins": [{ "name": "counter", "run": ["/path/to/blooddeck-counter"] }]
```

It connects to the Unix socket in `BLOODDECK_SOCKET` and trades JSON, one object per line.

| From the plugin | From the app |
|---|---|
| `{"event":"hello","name":"counter"}` | `{"event":"appear","keys":[2]}` |
| `{"event":"set_label","key":2,"label":"5"}` | `{"event":"key_down","key":2}`, `{"event":"key_up","key":2}` |

A plugin can only label its own keys. Removing or changing a
plugin in the config closes its connection, and it should then exit. Bad JSON, or not reading its messages, ends the connection.
Plugins run with your full user rights, and any program of yours can connect under any name.
`counter.blood` is an example (`just build-counter`).

## Limits

On GNOME the window runs through XWayland, so it can look soft on fractional display scaling.
Labels use one font, so
scripts it lacks show as boxes. SVG icons that rely on radial gradients, masks or filters draw
incompletely; use a PNG for those. A changed picture file shows after the next config change.
Plugins can set labels, not icons.

## Files

| File | Role |
|---|---|
| `protocol.blood`, `hid.blood` | MK.2 wire format; Linux hidraw access |
| `config.blood`, `state.blood` | Config file; app state, no input or output |
| `window.blood` | The app: window, key actions, plugin host |
| `editor.blood`, `command.blood` | The form that edits a key; splitting command lines |
| `render.blood`, `art.blood` | Key pictures; the drop picture and JPEG |
| `icons.blood` | Finding, loading and fitting icons |
| `launch.blood`, `hotkey.blood` | Starting programs; virtual keyboard |
| `plugins.blood`, `counter.blood` | Plugin messages; example plugin |
| `dbus.blood`, `tray.blood` | Small D-Bus codec; tray icon and menu |
| `titlebar.blood` | Uses X11 on GNOME, which then draws the title bar |
| `main.blood`, `autostart.blood` | Command line; start at login |

## Licence

GPL-3.0-or-later, see `LICENSE.md`. Informed by [OpenDeck](https://github.com/nekename/OpenDeck)
(GPL-3.0-or-later). `protocol.blood` is derived from
[elgato-streamdeck](https://github.com/OpenActionAPI/rust-elgato-streamdeck) (MPL-2.0).

Not affiliated with Elgato.
