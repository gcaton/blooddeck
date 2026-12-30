# blooddeck

A native Stream Deck app for Linux, written in [Blood](https://blood-lang.org/). No HTML, no webview,
no legacy plugins.

Needs Blood 0.0.26 in `~/.blood`, Clang 16+, `just`, and udev rules that give you access to the
deck, such as `packaging/60-blooddeck.rules`. Quit other deck software first, or both will draw on the same keys.

Run `just` to list commands, `just watch` for the terminal demo, `just window` for the window.

The window also needs `wgpu-native` v29 (library in `/usr/local/lib`, headers in
`/usr/local/include/webgpu`), a Vulkan driver, and development packages for Wayland, XCB,
xkbcommon, FreeType, HarfBuzz and Fontconfig.

`just flatpak` builds a Flatpak instead, see `packaging/README.md`.

## Decks

Only the MK.2 has been tried on real hardware. The others follow what the `elgato-streamdeck` crate
says about them and pass the same tests with a pretend deck: the first Stream Deck, V2, Mini, Neo, XL,
+, + XL, Pedal and the modules. Dials, touch strips and the Neo's screen do nothing yet. With several
decks connected, the app uses the first it finds.

To add a model that talks like one of these, add a row to `all` in `devices.blood`: its USB product
id, columns, rows, picture size, and how the picture is turned. The window, the pictures and the keys
follow from that. One that talks differently also needs a `Wire` there and its reports in
`protocol.blood`.

## Config

The window app reads `~/.config/blooddeck/config.json` at start and writes an example if there is
none. Saved changes apply within about a second; a file with mistakes is ignored and the window says
why. Keys are numbered from 0, left to right, top to bottom. Keys that the
connected deck lacks, up to 35, are kept. Each key can have a
`label`, an `icon`, a background `color` such as `"#234a9c"` and at most one action:

| Field | Example | Does |
|---|---|---|
| `run` | `["xdg-open", "."]` | Starts a program (no shell) |
| `profile` | `"more"` | Switches profile |
| `hotkey` | `"ctrl+shift+t"` | Types a key combination |
| `plugin` | `"counter"` | Hands the key to a plugin |

`icon` is a picture file (PNG, JPEG, WebP or SVG; `~/` works, other paths are relative to the config
folder) or the name of an installed app's icon, such as `"firefox"`. **Browse** in the window lists the app's own icons, those of installed apps,
and pictures in the config folder and its `icons` folder.

Or edit keys in the window: click one, fill in the form, press Enter or Save. Saving rewrites
`config.json` in a standard layout. Commands take quotes, but `~`, `$VAR` and pipes need
`sh -c '...'`. Unknown fields in the file are
refused, so a misspelt one is never dropped.

`"brightness": 60` at the top level sets the deck's brightness; without it the deck keeps its own.

Hotkeys need write access to `/dev/uinput`. They send key positions, so letters follow a US layout.

Closing the window hides it in the tray when the desktop has one; otherwise it quits.
`just autostart-on` starts it hidden at login, `just autostart-off` undoes that.

The deck can be unplugged and plugged back in at any time, or be missing at start.

**Move** in the form makes the key trade places with the next one you click, and **Clear** empties it.
Clicking another key saves what you typed; **Close** drops it.

**Settings** has the brightness, start at login, the config folder, and the version. The tray menu
opens it too.

**Edit profile** in the window renames the profile showing, adds a new one after it, or deletes it.
Keys that switch to a renamed profile follow. A profile that keys elsewhere switch to can't be
deleted until those keys are changed. It also lists all profiles, to pick one.

The keys grow and shrink with the window.

## Plugins

Some plugins come with the app: clock, date, timer, stopwatch, counter, mute, volume, microphone,
media keys, lock screen, processor, temperature, memory, disk, network, battery and Discord. The list beside the
keys searches them. **Install** adds one and **Remove** takes it away. Or click a key and press **Use** next to a plugin, which installs it too if need be. The sound plugins
need `wpctl` (WirePlumber); the media keys and lock screen need `busctl`, and the media keys a player
that supports MPRIS.

Each has an icon that follows its state. An icon you set on the key wins. `glyphs.blood` has them all;
any key or plugin can use one by name, such as `blooddeck:mic-off`.

The clock has nine looks: icon, digital, stacked, LCD, analog, numerals, ring, words and binary. Each can
add the date in one of six formats, use 12 or 24 hours, and show seconds (all but words). A click on
one in the form shows it at once. In the config:

```json
{ "key": 0, "plugin": "clock", "settings": { "style": "analog", "date": "%a %d", "hours": 24, "seconds": true } }
```

There `date` can also be any other `strftime`-like format, such as `"%A"`; `""` means none. An icon you
set on the key shows only with the icon look and no date.

In the config such a plugin has only a name: `"plugins": [{ "name": "clock" }]`. It runs as a process
of its own, from the app's program.

### Discord

Mutes or deafens you in Discord, and shows the state Discord has. Discord only answers registered
apps. blooddeck has none of its own yet, so for now:

1. Give a key the Discord plugin and press **Make a Discord app**. On the app's OAuth2 page, add the
   redirect `http://localhost` and copy the client ID. Either turn on Public Client or copy the
   secret too.
2. Paste them and save.
3. With Discord running, press the key when it says "Sign in" and approve in Discord.

To spare users that, register one app as a Public Client and put its ID in `BUILT_IN` in
`discord.blood`; the form then asks for nothing. Never put a secret there. Until Discord approves the
app, its documentation allows only invited testers, up to 50.

What you paste and the sign-in are kept in `discord.json` and `discord-token.json` beside
`config.json`, unencrypted but readable only by you. To sign in, `curl` contacts discord.com; the rest
goes through Discord's local socket, also when Discord is a Flatpak. Discord lets one program at a
time control the voice settings, and puts them back as they were when that program, here blooddeck,
quits.

### Writing one

A plugin is any program, in any language. List it under `plugins`, with `run`. It then shows in the
list too, but only the file can remove it. One named like a bundled plugin replaces that:

```json
"plugins": [{ "name": "counter", "run": ["/path/to/blooddeck-counter"] }]
```

It connects to the Unix socket in `BLOODDECK_SOCKET` and trades JSON, one object per line. It should
stay in the foreground and exit when the connection closes. Its error output joins the app's.

| From the plugin | Meaning |
|---|---|
| `{"event":"hello","name":"counter"}` | Must come first; the name from the config |
| `{"event":"set_label","key":2,"label":"5"}` | Change a key's label |
| `{"event":"set_settings","key":2,"settings":{"step":6}}` | Replace a key's settings in the config; `{}` removes them |
| `{"event":"set_icon","key":2,"icon":"/tmp/a.png"}` | Change a key's icon, a file or app name as in the config; the file is read again each time, `""` brings back the config's icon |
| `{"event":"set_icon","key":2,"icon":"<svg …>"}` | Fill the whole key with an SVG, which also hides the label; `currentColor` becomes white or black to suit the key's colour. A line can be up to 64 KiB |

| From the app | Meaning |
|---|---|
| `{"event":"appear","keys":[{"key":2,"settings":{"step":5}}]}` | The plugin's keys on the deck now; sent at the start, on a profile switch and when the config changes |
| `{"event":"key_down","key":2}`, `{"event":"key_up","key":2}` | A key was pressed or released |

A key's `settings` in the config can be any JSON object, passed on as it is:

```json
{ "key": 2, "plugin": "counter", "settings": { "step": 5 } }
```

A plugin can save settings too. The app writes them to `config.json` within about a second, in the
standard layout, and never over an edit it hasn't read or can't use. It sends no `appear` for them.

A plugin that exits is started again after 1 second, then 2, 4 and so on up to 60 if it keeps
failing. Bad JSON, or not reading its messages, ends the connection and restarts the plugin. Removing
it from the config, or quitting the app, stops it and everything it started.

A plugin can only change its own keys. Plugins run with your full user rights, and any program of
yours can connect under any name.
`counter.blood` is an example (`just build-counter`). It keeps its count in its settings.

## Limits

On GNOME the window runs through XWayland, so it can look soft on fractional display scaling.
Labels use one font, so
scripts it lacks show as boxes. SVG icons that rely on radial gradients, masks or filters draw
incompletely; use a PNG for those. A changed picture file shows after the next config change.

## When it quits

The app says why it quits on its error output, which the journal keeps when it starts at login
(`journalctl --user | grep blooddeck`). No such line means it crashed or was killed outright.

## Tests

`just test` runs the unit tests and `just e2e` the end-to-end tests, which run the real app against
a pretend deck. They use a hidden desktop, config folder and session bus of their own, so they never
touch your deck, your config or a running copy. They need GNOME's `mutter` with Xwayland, `dbus-daemon`,
`xprop`, ImageMagick, and Python with PyGObject and Pillow. `just e2e --repeat 5 plugins` repeats one
of them; `BLOODDECK_E2E_KEEP=1` keeps the files each run made.

`BLOODDECK_DEVICE=/dev/hidrawN` makes the app use that device and no other. The tests name a
pseudo-terminal there, and the model in `BLOODDECK_PRODUCT`, such as `006c`.

## Files

| File | Role |
|---|---|
| `devices.blood` | Every known deck, one row each |
| `protocol.blood`, `hid.blood` | Wire formats; Linux hidraw access |
| `config.blood`, `state.blood` | Config file; app state, no input or output |
| `window.blood` | The app: window, key actions, plugin host |
| `editor.blood`, `command.blood` | The form that edits a key; splitting command lines |
| `profiles.blood` | The form that adds, renames and deletes profiles |
| `render.blood`, `art.blood` | Key pictures; the drop picture, turning and encoding |
| `browse.blood`, `colors.blood` | What the icon browser lists; key colours |
| `icons.blood`, `glyphs.blood` | Finding, loading and fitting icons; the app's own icons |
| `launch.blood`, `hotkey.blood` | Starting programs; virtual keyboard |
| `plugins.blood`, `supervisor.blood`, `counter.blood` | Plugin messages; restarts; example plugin |
| `catalog.blood`, `bundled.blood` | The plugin list and its search; the plugins that come with the app |
| `faces.blood` | The clock's looks, as SVGs |
| `discord.blood` | The Discord plugin: its socket, signing in |
| `dbus.blood`, `tray.blood` | Small D-Bus codec; tray icon and menu |
| `titlebar.blood` | Uses X11 on GNOME, which then draws the title bar |
| `main.blood`, `autostart.blood` | Command line; start at login |
| `sandbox.blood`, `about.blood` | Reaching outside a Flatpak; version and links |
| `packaging/` | Flatpak, desktop entry, app icon, udev rules |
| `e2e/` | End-to-end tests |

## Licence

GPL-3.0-or-later, see `LICENSE.md`. Informed by [OpenDeck](https://github.com/nekename/OpenDeck)
(GPL-3.0-or-later). `protocol.blood` and `devices.blood` are derived from
[elgato-streamdeck](https://github.com/OpenActionAPI/rust-elgato-streamdeck) (MPL-2.0).

Not affiliated with Elgato.
