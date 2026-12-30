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
`label`, an `icon`, a background `color` such as `"#27458f"` and at most one of these, except that
a plugin that only shows something can have one of the others too:

| Field | Example | Does |
|---|---|---|
| `run` | `["xdg-open", "."]` | Starts a program (no shell) |
| `profile` | `"more"` | Switches profile |
| `hotkey` | `"ctrl+shift+t"` | Types a key combination |
| `plugin` | `"counter"` | Hands the key to a plugin |

`icon` is a picture file (PNG, JPEG, WebP or SVG; `~/` works, other paths are relative to the config
folder) or the name of an installed app's icon, such as `"firefox"`. **More icons** in the window lists the app's own icons, those of installed apps,
and pictures in the config folder and its `icons` folder.

The window does all of this too, see below, and rewrites `config.json` in a standard layout. Commands take quotes, but
`~`, `$VAR` and pipes need `sh -c '...'`. Unknown fields in the file are refused, so a misspelt one is never dropped.

`"brightness": 60` at the top level sets the deck's brightness; without it the deck keeps its own.

Hotkeys need write access to `/dev/uinput`. They send key positions, so letters follow a US layout.

Closing the window hides it in the tray when the desktop has one; otherwise it quits.
`just autostart-on` starts it hidden at login, `just autostart-off` undoes that.

The deck can be unplugged and plugged back in at any time, or be missing at start.

## The window

The deck is on the left, with the profiles under it. The **Library** on the right has all that can go on a key, in groups.

- Drag something from the library onto a key, or click it to fill the first empty key. Or click a key first, to choose what
  goes there.
- Click a key in use to change it: its look or icon, label, colour, and what happens **when pressed**. **Change** puts
  something else on it, **Clear key** empties it.
- Drag a key onto another to trade places.
- To move a key to another profile, hold it over that profile's card until it opens, then drop it on a key. Or let go on
  the card right away: it goes to the same place there, or the first empty key. The arrows beside the cards work too, and
  so do things from the library.
- Every change is saved and on the deck at once. **Undo**, or Ctrl+Z, takes back the last ones. If something can't be
  used, such as an unknown hotkey, the form says so and stays until it is right or you leave it twice.
- **Done**, Escape or a second click on the key goes back to the library.

Click a profile to show it, and again to rename or delete it. **New profile** adds one. Keys that switch to a renamed
profile follow. A profile that keys elsewhere switch to can't be deleted until those keys are changed.

**Settings** has the brightness, start at login, the config folder, and the version. The tray menu opens it too.

The keys grow and shrink with the window.

## Plugins

Everyday ones are in the library from the start. **Add more plugins** below it lists the others to **Install** or
**Remove**, including battery, all temperatures, monitor, Key Light, previous track, microphone, Discord, timer, stopwatch, counter and macro.
A search finds those too.

| Plugin | Shows or does | Options |
|---|---|---|
| Clock | The time | Nine looks, date, 12 or 24 hours, seconds |
| Date | The date | Icon, calendar page or text; six formats |
| Timer | Counts down | Minutes, looks, blink or start again at the end |
| Stopwatch | Counts up | Looks, tenths |
| Counter | Counts presses | Step, up or down, goal, back to zero when held, looks |
| Mute, Volume up, Volume down | The volume | Looks, percent per press, up to 150% |
| Microphone | On or off | Toggle, or hold to talk |
| Play or pause, Next, Previous | Controls the media player | Show the title |
| Lock | Locks the screen | Or puts the computer to sleep |
| Processor, Memory, Graphics | How busy or full | Looks; for memory percent, in use or free |
| Temperature | One sensor | Which one, °C or °F, looks |
| All temperatures | The hottest of each part | °C or °F |
| Fan | Its speed | Which one, looks |
| Disk | Free space | Which one; free, in use or percent; looks |
| Network | Speed | Down or up, adapter, bytes or bits, looks |
| Battery | Charge | Which one, such as the mouse; looks |
| Monitor | Its brightness, contrast, volume, input, or on and off | Up, down or a fixed level; an input to go back to; which monitor; looks |
| Key Light | Controls Elgato lights over Wi-Fi | One or all lights, power, brightness, colour temperature, presets and looks |
| Macro | Plays keystrokes and clicks | See below |
| Discord | Mutes or deafens you | See below |

Looks for an amount are Fill, Blood, Blocks, Ring, Gauge, Number, Chart, Bars and Icon, and for some also one bar per
processor core, a thermometer or a battery. All but the icon and number can change colour with the amount, or keep one. The form
shows each as the key would have it now.

Temperature lists every sensor that Linux knows, with its reading now: the processor as a whole and each core, SSDs,
memory, graphics and the mainboard, as far as the computer has them. Linux names some only by number.

Sound plugins need `wpctl` (WirePlumber); the media keys and lock need `busctl`, and the media keys a player
that supports MPRIS. Graphics works with AMD and Intel, and with Nvidia if `nvidia-smi` is there; only Intel has been tried.

Each has an icon that follows its state. An icon you set on the key wins, but only over the icon look.
`glyphs.blood` has them all; any key or plugin can use one by name, such as `blooddeck:mic-off`.

In the config such a plugin has only a name, `"plugins": [{ "name": "clock" }]`, and its options are the key's `settings`:

```json
{ "key": 0, "plugin": "clock", "settings": { "style": "analog", "date": "%a %d", "hours": 24, "seconds": true } }
```

There `date` can also be any other `strftime`-like format, such as `"%A"`; `""` means none. Each runs as a process
of its own, from the app's program.

### Monitor

Works with Dell and other monitors that speak DDC/CI, over the video cable. In a Dell's own menu, DDC/CI must be on.

Linux lets only administrators use the cable's I2C lines. If that is so, the form explains it and has **Allow access**, which
makes Linux ask for a password through `pkexec`; blooddeck never sees it. That adds `/etc/udev/rules.d/60-blooddeck-monitor.rules`, one rule that
lets programs of whoever is signed in at the computer use the I2C lines of graphics cards. To undo it, delete the
file and restart. `packaging/60-blooddeck.rules` has the same rule, to install by hand:

```sh
sudo cp packaging/60-blooddeck.rules /etc/udev/rules.d/ && sudo udevadm control --reload && sudo udevadm trigger
```

If there is no `/dev/i2c-*` at all, load the `i2c-dev` module. The key says "Can't" for what the monitor doesn't offer. USB-C inputs
have no standard number; the two in the list are Dell's. Picture-by-picture and the USB switch aren't covered.

### Key Light

For the original **Key Light Air** and Key Lights that use the same local HTTP API. Pair the lights with Wi-Fi first.
In the library, search for **Elgato**, click **Install** and put **Key Light** on a key.

Pick a light by name or leave **All Key Lights** to control all the ones found. The form shows the current power,
brightness and colour temperature. Under **A press**, choose what you want the key to do.

- **Toggle power** turns the group off if any light is on, and on if all are off. **Turn on** and **Turn off** also work separately.
- **Brighter** and **Dimmer** change each light by the chosen number of percentage points. **Set brightness** sets 1–100%.
- **Warmer** and **Cooler** step down or up in kelvin. **Set colour temperature** sets 2900–7000 K. The lamp rounds to its nearest supported value.
- **Turn on with a preset** sets both values and turns the light on. Changing brightness or temperature alone leaves the other settings alone.

The plugin uses `curl` on the host. Finding lights by name needs Avahi running, with `avahi-browse` and
`avahi-resolve-host-name`. If discovery is unavailable, choose **Enter an address** and supply a host name or IP address
and the port (usually 9123). An IPv6 link-local address needs the interface, for example `fe80::1234%eth0`.
The plugin polls while its keys are visible and only writes on a key press. For a group, the adjustment keys show
the average of the lights that answered. The form shows their range and tells you if a light is offline.

In `config.json`, add `{ "name": "keylight" }` to `plugins`. These two example keys adjust brightness on all
discovered lights and set the colour temperature of a single light at an example address.

```json
[
  { "key": 0, "plugin": "keylight", "settings": { "light": "all", "action": "brighter", "step": 5 } },
  { "key": 1, "plugin": "keylight", "settings": { "light": "manual", "host": "192.0.2.50", "action": "temperature", "kelvin": 4500 } }
]
```

### Macro

Press **Record** in the form, then type, click and scroll in the red box, and press **Stop recording**. Or
write the steps, separated by commas. The form lists them all; click one to change or delete it,
and one with a red edge has a mistake. Waits that are skipped are not listed:

| Step | Does |
|---|---|
| `ctrl+shift+t`, `enter`, `f5` | Presses keys, as in a hotkey |
| `"Hello, you"` | Types text |
| `click`, `rightclick`, `middleclick` | Clicks where the pointer is |
| `scrollup`, `scrolldown` | Scrolls one notch |
| `300ms` | Waits, up to `60000ms` |

A press plays them once, over and over while held, or until the next press. Pressing a key that plays stops it.
So does switching the profile.

- Recording covers only the red box. Watching the whole desktop would need read access to every keyboard,
  which would let any program of yours log what you type.
- Where the pointer was isn't recorded. Keys that the desktop takes for itself, such as Super, don't reach the box; write those.
- Steps are kept as plain text in `config.json`. Leave out passwords.
- Like hotkeys, macros need write access to `/dev/uinput` and follow a US layout.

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

A plugin is any program, in any language. [docs/writing-plugins.md](docs/writing-plugins.md) goes through it
step by step, with `examples/dice.py` as the example, and says how to add one to the app itself.

## Limits

On GNOME the window runs through XWayland, so it can look soft on fractional display scaling.
Labels use one font, Sofia Sans, so
scripts it lacks show as boxes. SVG icons that rely on radial gradients, masks or filters draw
incompletely; use a PNG for those. A changed picture file shows after the next config change.

## When it quits

The app says why it quits on its error output, which the journal keeps when it starts at login
(`journalctl --user | grep blooddeck`). No such line means it crashed or was killed outright.

## Tests

`just test` runs the unit tests and `just e2e` the end-to-end tests, which run the real app against
a pretend deck. They use a hidden desktop, config folder and session bus of their own, so they never
touch your deck, your config or a running copy. What hotkeys and macros type goes to a file, through `BLOODDECK_UINPUT`. They need GNOME's `mutter` with Xwayland, `dbus-daemon`,
`xprop`, ImageMagick, `curl`, and Python with PyGObject and Pillow. The Key Light test uses two local HTTP servers
and simulated discovery. `just e2e --repeat 5 plugins` repeats one
of them; `BLOODDECK_E2E_KEEP=1` keeps the files each run made.

`BLOODDECK_DEVICE=/dev/hidrawN` makes the app use that device and no other. The tests name a
pseudo-terminal there, and the model in `BLOODDECK_PRODUCT`, such as `006c`.

## Layout

Unit tests sit beside what they test, as `NAME_tests.blood`.

| Folder | What is in it |
|---|---|
| `src/app/` | The app: `window` is the main loop, `views` what it draws, `host` runs plugins, `saving` changes the config file, `deck` handles the connected deck; `config`, `state`, starting programs, settings, the command line (`main`) |
| `src/deck/` | `devices` has one row per known deck; wire formats, Linux hidraw access, drawing and encoding key pictures |
| `src/forms/` | What the forms for keys and profiles and the icon browser know, without drawing |
| `src/looks/` | Icons, colours, the font, and the drawings that plugins put on keys |
| `src/plugins/` | Plugin messages and restarts. `catalog` lists the plugins and their options. `bundled`, `macros`, `monitor`, `keylight` and `discord` implement them. `measuring` and `sensors` read the computer |
| `src/desktop/` | D-Bus, tray icon, title bar, virtual keyboard, monitors, Elgato light discovery and control |
| `docs/` | How to write a plugin |
| `examples/` | Example plugins, in Python and Blood |
| `tests/e2e/` | End-to-end tests |
| `packaging/` | Flatpak, desktop entry, app icon, font licence, udev rules |
| `build/` | Where `just` puts programs; not in git |

## Licence

GPL-3.0-or-later, see `LICENSE.md`. Informed by [OpenDeck](https://github.com/nekename/OpenDeck)
(GPL-3.0-or-later). `protocol.blood` and `devices.blood` are derived from
[elgato-streamdeck](https://github.com/OpenActionAPI/rust-elgato-streamdeck) (MPL-2.0).

`src/looks/typeface.blood` and `outlines.blood` hold the font [Sofia Sans](https://github.com/lettersoup/Sofia-Sans), under the
SIL Open Font License in `packaging/fonts/OFL.txt`. `make.py` beside it made them.

Not affiliated with Elgato.
