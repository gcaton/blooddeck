# <img src="packaging/io.github.gcaton.blooddeck.svg" width="48" alt=""> blooddeck

**Set up and run your Elgato Stream Deck on Linux.**

A Stream Deck is a small pad of buttons with a screen behind each one. blooddeck lets you decide what
those buttons show and what they do. Put your favourite apps on them, turn the volume down, keep an eye on
how hard your computer is working, or get ready for a meeting with one press. You set it all up by
dragging things onto a picture of your deck.

![The blooddeck window: the deck's keys on the left with four profiles below them, and the library of things to put on a key on the right](docs/images/window.png)

## What you can do with it

- **Open things.** Start an app, run a command, type a keyboard shortcut or play back a recorded macro.
- **See things at a glance.** The time, the weather, the days left to a date, and how busy, hot or full your computer is.
- **Control what's around you.** Sound, music, microphone, monitor, Elgato Key Lights and Philips Hue.
- **Connect other apps.** OBS Studio, Home Assistant and Discord.
- **Do several things at once.** One key can run a whole list of actions in order.
- **Keep separate sets of keys.** Make a profile for work, one for calls and one for games, and switch with a press.

It is a native app written in [Blood](https://blood-lang.org/), with no web page inside. It doesn't run plugins
made for Elgato's own software, but comes with its own and you can [write more](#writing-one).

## Getting started

The simplest way to install blooddeck is as a Flatpak, which keeps it and what it needs in one package.
You build it on your own computer with two commands.

With `just` and Python 3 installed, run these as your usual user to build and install the Flatpak.

```sh
just prereqs
just flatpak
```

Open **blooddeck** from your application menu. Quit other deck software first, or both will draw on
the same keys. If you need device permissions, `just prereqs --udev` installs
[`60-blooddeck.rules`](packaging/60-blooddeck.rules) for the deck, virtual input and monitor controls.
Reconnect the deck or reboot for the rules to take effect.

| Command | What it checks and installs |
|---|---|
| `just prereqs` | Flatpak build tools, runtime, SDK and LLVM extension |
| `just prereqs native` | Blood, its locked packages, Clang, wgpu-native and the desktop libraries |
| `just prereqs --plugins` | Flatpak prerequisites plus host tools for bundled plugins. Works with `native` too |
| `just prereqs all --udev` | Both builds, plugin tools and the device rules |

Add `--check` to any of these to report missing items without installing them. Host packages use
DNF on Fedora or APT on Debian and Ubuntu. See [packaging](packaging/README.md) for details.

Run `just` for the grouped command menu. Use `just --list --group deck` to list only deck commands.

For a native build, run `just window` for the window or `just watch` for the terminal demo.
Blood 0.0.26 lives in `~/.blood` unless you set `BLOOD`. The window
needs Clang with [C23 `#embed`](https://clang.llvm.org/c_status.html#c23) support, `wgpu-native` v29
(library in `/usr/local/lib`, headers in `/usr/local/include/webgpu`), a Vulkan driver and development
packages for Wayland, XCB including RandR, xkbcommon, FreeType, HarfBuzz and Fontconfig.

After `just build-window`, `just install-desktop` adds the launcher and icon to your Linux application menu.
It points at the built binary in this checkout. Run it again if you move the checkout.

## The window

The window shows your deck as it looks right now. What you change here appears on the real keys straight away, so there
is no save button to remember. The deck is on the left, with the profiles under it. The **Library** on the right has
all that can go on a key, in groups.

- Drag something from the library onto a key, or click it to fill the first empty key. Or click a key first, to choose what
  goes there.
- Click a key in use to change it: its look or icon, label, colour, and what happens **when pressed**. **Change** puts
  something else on it, **Clear key** empties it.

![Changing the Processor key: the form on the right shows ten looks to pick from, each with the current reading](docs/images/edit-key.png)

- Drag a key onto another to trade places.
- To move a key to another profile, hold it over that profile's card until it opens, then drop it on a key. Or let go on
  the card right away: it goes to the same place there, or the first empty key. The arrows beside the cards work too, and
  so do things from the library.

![The Files key being dragged from the Home profile onto an empty key in the Calls profile](docs/images/drag.png)

- Every change is saved and on the deck at once. **Undo**, or Ctrl+Z, takes back the last ones. If something can't be
  used, such as an unknown hotkey, the form says so and stays until it is right or you leave it twice.
- **Done**, Escape or a second click on the key goes back to the library.

A profile is a full set of keys, like a page you can turn to. Click a profile to show it, and again to rename or delete it. **New profile** adds one. Keys that switch to a renamed
profile follow. A profile that keys elsewhere switch to can't be deleted until those keys are changed.

Open **Settings** from the window or the tray to adjust brightness, choose a startup profile, start at login
or decide whether closing the window hides it in the tray or quits. You can also open the config folder
and check the version here.

The keys grow and shrink with the window.

### Move a deck to another PC

1. In **Settings → Configuration**, choose **Export…** and save the JSON file. Copy it to the new PC.
2. On the new PC, choose **Import…**. You can also pick an existing `config.json`. If your desktop has
   no file dialog, enter the full path to the file.
3. Check the number of profiles, keys and plugins, then choose **Replace**. Only import files you trust.
   Plugins and status commands can run immediately. **Undo** brings back the previous deck during this session.

The file includes all profiles, key positions, actions, looks, plugin settings and deck preferences.
It contains readable text, including commands and any private data you put into key settings. Keep it safe.
The app leaves its separate account files and start-at-login setting on each PC. Pair Hue and sign back
into services on the new PC. Check any commands, paths or devices specific to the old computer.

Export bundles the pictures used by keys from your config folder, including `icons/`. Import restores
them with unique names in `icons/`. Without pictures the export is a plain config. Installed apps,
their icons and external plugin programs need to be installed on the new machine. Copy pictures outside
the config folder or reached through links separately. Settings reports any pictures it skipped.
The limits are 4 MiB of config, 256 pictures of up to 8 MiB each and 32 MiB for the whole JSON file.

## Multi-action keys

A multi-action key does several things with one press, in the order you choose. The **Meeting** key below switches the
sound to a headset, sets the lights, starts the video call and then shows another profile.

![The form of the Meeting key, with its label, colour and the first steps of its list](docs/images/multi-action.png)

Choose **Multi-action** in the library or under **When pressed** on a display key. Pick existing keys
in order, including keys on other profiles. **Earlier**, **Later** and **Remove** change the list.
For a meeting, try selecting a headset, applying a Key Light preset, opening the meeting app and
switching to your Calls profile. A fixed device and a preset make that safe to repeat.

A step uses the referenced key's current action. It follows a drag or a profile rename. Remove
references before deleting a key or changing it to an unsupported action. Supported steps include
apps and commands, hotkeys, single-run macros, audio device selection, playback controls, volume,
Key Light, Philips Hue controls and monitor actions. A profile switch must be last. Sequences can't contain other sequences.

Only one sequence runs at a time. A step waits for a plugin reply, up to 20 seconds or two minutes for
a macro. Launching a program counts as starting it, without waiting for it to finish. A failure stops the
remaining steps and identifies the failed step. Earlier actions stay in effect. Changing profile or
reloading the config stops the sequence.

## Plugins

Plugins are what make a key more than a shortcut. Each one is a small helper that keeps its key up to date,
such as a clock that ticks or a volume key that shows the level. Many let you choose how the key looks:

![Fifteen keys with different looks: five clocks, then charts, gauges, rings, a thermometer, a timer, the date and tomorrow's weather](docs/images/looks.png)

Everyday plugins are in the library from the start. **Add more plugins** lets you install and remove
optional ones. Search includes both. Installing a bundled plugin adds its name to your config.
Some plugins also need tools on your computer, listed below. Use `just prereqs --plugins` for the
Flatpak or `just prereqs native --plugins` for a native build.

| Plugin | Shows or does | Options |
|---|---|---|
| Clock | The time | Nine looks, date, 12 or 24 hours, seconds, city and time zone |
| Date | The date or days to an event | Icon, calendar page or text, six formats, city and time zone |
| Timer | Counts down | Minutes and seconds, pause, blink, repeat, focus and breaks, alerts |
| Stopwatch | Counts up | Tenths and lap display |
| Counter | Counts presses | Starting value, step, direction, goal and hold to reset |
| Volume, Volume up, Volume down | Sound level | Output, mute, set, step, repeat and a 150% ceiling for Volume up |
| Microphone | Input and mute state | Toggle or hold to talk on a selected input |
| Audio device | The default output or input | Choose one, alternate between two or cycle |
| Play or pause, Next, Previous | Control a media player | Active or fixed player, artist and title, seek |
| Lock | Lock the screen or request sleep | Optional one-second hold before sleep |
| Desktop controls | Do not disturb, Keep awake or deck brightness | Fixed or alternating levels |
| Processor, Memory, Graphics | Load or usage | Warning thresholds, memory units, GPU choice |
| Temperature | One sensor | Sensor, °C or °F and look |
| All temperatures | Several sensors | Hottest per part or up to four selected rows |
| Fan | Speed | Fan and low-speed warning |
| Disk | Free space | Drive, free or used space, percent and low-space warning |
| Network | Traffic | Download, upload or both, adapter, bytes or bits |
| Battery | Charge and charging indicator | Battery and look |
| Monitor | Brightness, contrast, volume, input or power | Monitor group, presets and live preview |
| Key Light | Control Elgato lights over Wi-Fi | Individual lamps, groups, power, brightness, colour temperature and presets |
| Philips Hue | Control lights, smart plugs, rooms, zones and scenes | Power, dimming, colour, white temperature and live sensor readings |
| Macro | Play keystrokes and clicks | Record, reorder and repeat with delays |
| Command status | Output of a local check | First line or percentage, interval, timeout and separate press action |
| OBS Studio | Switch scenes, record or stream | Program scene, recording and streaming state |
| Home Assistant | Show readings and control devices | Sensor, light, switch, input boolean or scene |
| Weather | Current conditions and daily forecasts | City coordinates, today or tomorrow, °C or °F |
| Discord | Mute or deafen | Live connection status, retry and sign out |

Looks for an amount are Fill, Blood, Blocks, Ring, Gauge, Number, Chart, Bars and Icon, and for some also one bar per
processor core, a thermometer or a battery. All but the icon and number can change colour with the amount, or keep one. The form
shows each as the key would have it now.

Temperature lists every sensor that Linux knows, with its reading now: the processor as a whole and each core, SSDs,
memory, graphics and the mainboard, as far as the computer has them. Linux names some only by number.

Graphics supports AMD and Intel, and Nvidia with `nvidia-smi`. Only Intel has been tried on real hardware.
A missing adapter or sensor is shown as missing. The network **All** choice combines adapters. The
`warn` setting uses percent for CPU, memory and graphics, decimal GB free for disk, and rpm for fans.
Zero keeps the usual colour behaviour.

Each has an icon that follows its state. An icon you set on the key wins, but only over the icon look.
`glyphs.blood` has them all; any key or plugin can use one by name, such as `blooddeck:mic-off`.

In the config such a plugin has only a name, `"plugins": [{ "name": "clock" }]`, and its options are the key's `settings`:

```json
{ "key": 0, "plugin": "clock", "settings": { "style": "analog", "date": "%a %d", "hours": 24, "seconds": true } }
```

There `date` can also be any other `strftime`-like format, such as `"%A"`; `""` means none. Each runs as a process
of its own, from the app's program.

### Clocks, timers and counters

Tell the time here or anywhere else, count down to a break, time yourself, or keep a tally of anything you like.

Leave the time zone empty for local time or enter an IANA name such as `Australia/Brisbane` or `UTC`.
Named zones use the system zone database and `/usr/bin/date`. Enter a target date as `YYYY-MM-DD`.
The city field is an optional caption.

Timer and Stopwatch keep running when hidden and follow a key dragged to a new position or profile.
Their state lasts until the plugin exits. Timers run for one second to 24 hours. For 30 seconds set
minutes to zero and seconds to 30. In pause mode, tap to pause or resume and hold to reset.
A focus timer alternates between work and breaks. Optional alerts use `notify-send`, including for
hidden timers. With laps enabled, holding Stopwatch freezes the display for four seconds while timing continues.

Counter saves its count to the config. To count down from ten, set **Starting value** to 10, choose
**Down** and set the hold action to **Back to starting value**. Changing the starting value leaves an
already saved count alone until reset.

### Audio and playback

Turn the sound up, down or off, swap between speakers and a headset, mute your microphone, and control your
music without leaving what you are doing.

Sound keys use [WirePlumber's wpctl](https://pipewire.pages.freedesktop.org/wireplumber/man/wpctl.html).
Named devices and the **Audio device** picker need `wpctl list audio sinks` and `wpctl list audio sources`.
A change of default targets new streams. An existing call can stay on its original device.
For a pair, choose two outputs or two inputs. Volume repeats after half a second if an interval is set.
Hold to talk resolves the original input before unmuting it and mutes that input on release, unplug,
profile switch or normal exit. It won't start a hold on an unidentified default input.

Playback keys use `busctl` and [MPRIS](https://specifications.freedesktop.org/mpris/latest/Player_Interface.html).
They prefer a playing app and remember it when paused. Pick a specific player to keep several keys
on the same app. Play or pause also offers seek steps in players that support them.

### Desktop controls

Silence notifications, stop the computer from going to sleep, dim the deck in the evening, or lock the screen
as you walk away.

Do not disturb uses GNOME's notification banner setting through `gsettings` or `dunstctl` on other
desktops running Dunst. The setting stays in effect until changed. Keep awake uses `systemd-inhibit`
to block idle and sleep until the next press, leaving the last visible Keep awake key or quitting.
Deck brightness sets a fixed level or alternates between day and evening, using the same setting as
the window. **Lock screen** uses `busctl`. Its sleep option runs `systemctl suspend`, optionally only
on release after a one-second hold.

### Command status

Keep watch over something of your own. blooddeck runs a command every few seconds and shows the answer on the key.
This one is for people who are at home in a terminal.

Use a trusted, read-only command. It runs automatically with your user permissions while the key
is visible. The command is split into arguments using the same quotes as **Run a command**. The
plugin does not insert a shell. Press Enter or finish editing before the check starts. For example,
show whether a user service is active and open its logs on press.

```json
{ "key": 3, "plugin": "command-status",
  "settings": { "command": "systemctl --user is-active example.service", "interval": 10, "timeout": 2 },
  "run": ["xterm", "-e", "journalctl", "--user", "-u", "example.service"] }
```

Checks are serial. Keys with the same command, interval and timeout share a result. The interval is
1–86400 seconds and timeout is 1–10 seconds. Output is limited to 4 KiB. The first line can be
plain text or a whole percentage from 0 to 100. Errors and timeouts show on the key.

### Weather

See the weather now, or what today or tomorrow will bring, for any place you choose.

Enter city coordinates as latitude and longitude, separated by a comma. The entered text stays in
`config.json`, so check it before sharing. The plugin uses host `curl` to send the coordinates rounded
to two decimal places to [Open-Meteo](https://open-meteo.com/en/docs). No location is detected.
Keys for one place share a forecast for 15 minutes. Hidden keys make no requests.
[Weather data by Open-Meteo](https://open-meteo.com/) is available under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [free service](https://open-meteo.com/en/terms)
is for non-commercial use.

### Monitor

Change your screen's brightness, contrast, volume or input from the deck, instead of hunting for the buttons
behind it.

Works with Dell and other monitors that speak DDC/CI, over the video cable. In a Dell's own menu, DDC/CI must be on.
Choose one display or all detected displays. The editor previews live readings. For a level, **Day and evening**
alternates between two percentages.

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

Switch Elgato Key Lights on and off, make them brighter or dimmer, and warmer or cooler. One key can control a single
light or several together.

For the original **Key Light Air** and Key Lights that use the same local HTTP API. Pair the lights with Wi-Fi first.
In the library, search for **Elgato**, click **Install** and put **Key Light** on a key.

Pick a light by name or leave **All Key Lights** to control all the ones found. The form shows the current power,
brightness and colour temperature. Under **A press**, choose what you want the key to do.

- **Choose a group** selects just the lights you want. **Save current levels as a preset** captures the readings without changing the lamps. A group can keep different levels for each lamp.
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

### Philips Hue

Turn a room off, set a desk lamp to warm white or bring up a scene you made in the Hue app.
A sensor key lights up amber when it detects motion and goes back to its usual colour when it clears.

![A simulated Hue Bridge reporting motion in the hall. The first key shows motion, 23.5 °C and 316 lux together. The next three show individual readings.](docs/images/hue-sensor.png)

1. Search the library for **Philips Hue**, install it and add it to a key.
2. Choose **Pair bridge**, then press the button on the Hue Bridge within 30 seconds. Leave the IP
   blank for discovery with Avahi. If there are several bridges or discovery is unavailable, enter
   the bridge's local IPv4 address from the Hue app.
3. Pick a **Target** and choose the device or scene by name. The pairing is shared by all Hue keys.

- **Light or plug** offers toggle, on and off. Dimmable lamps can go up or down by a percentage
  per press or turn on at a fixed brightness. Compatible lamps can turn on in white (2000–6500 K)
  or a colour from the swatches or a hex code such as `#ff8040`. The choices follow the
  capabilities of the selected light. A plug only supports power.
- **Room or zone** sends a single group command. **Scene** recalls a saved Hue scene.
- **Sensor** is read-only. **Overview** combines motion or contact state with temperature and light
  level in lux when available. Pick a single reading for a larger display, including battery level.
  Choose Celsius or Fahrenheit in the form. An open contact also lights up the key. If the
  bridge reports a disconnected sensor, the key shows **Offline** and clears the alert.

The plugin uses Python 3 on the host and the [local Hue v2 API](https://developers.meethue.com/new-hue-api/).
It needs an up-to-date square Bridge or Bridge Pro with a Signify-signed certificate. Bluetooth-only
lights and the original round bridge aren't supported. The visible keys share one event stream.
Changing a light in the Hue app updates the deck. Hidden keys only make requests when used in a multi-action.

The verified bridge ID, address and application key stay in `hue.json` beside `config.json`, unencrypted
with file mode `0600`. **Retry** reconnects. **Forget bridge** removes the local pairing for all keys.
Pair again after moving to a new computer or changing the bridge's address. Saved keys use stable
IDs, so renaming a device keeps its bindings.

### Macro

A macro types and clicks for you. Record something you do often, such as signing off an email, and play it back with one
press.

![The form of a macro key that types a sign-off, with its six steps listed](docs/images/macro.png)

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
So does switching the profile. Select a step to move it earlier or later. A final wait counts before
the next round, along with the gap between rounds (50–60000 ms). **Skip them** leaves out the recorded waits.

- Recording covers only the red box. Watching the whole desktop would need read access to every keyboard,
  which would let any program of yours log what you type.
- Where the pointer was isn't recorded. Keys that the desktop takes for itself, such as Super, don't reach the box; write those.
- Steps are kept as plain text in `config.json`. Leave out passwords.
- Like hotkeys, macros need write access to `/dev/uinput` and follow a US layout.

### OBS Studio and Home Assistant

Switch scenes and start recording in OBS Studio, or see and control your lights, switches and sensors at home through
Home Assistant.

Each optional plugin needs **Python 3 and [websocket-client](https://websocket-client.readthedocs.io/en/latest/)** on the host.
The module must be available to `python3 -I`, including when using the Flatpak. On Fedora the package
is `python3-websocket-client`. Each service shares one connection across its visible keys and closes it
when the last one leaves the active profile. Changes made in the other app update the keys.

In the key editor enter a WebSocket server and its credential, then choose **Save connection**.
Leave the address blank for the local default. Use `wss://hostname:port` for a remote server with
a trusted certificate, without a path. Plain `ws://` is limited to `localhost` or `127.0.0.1`.
Redirects are disabled. Changing the address requires entering the credential again.
**Retry** reconnects using the saved settings.

- **OBS Studio** uses the [OBS WebSocket 5 protocol](https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md).
  In OBS, open **Tools → WebSocket Server Settings**, enable the server and authentication, and copy
  its password. The default is `ws://127.0.0.1:4455`. Choose a program scene from the list,
  toggle recording or show streaming status. Only **Start or stop streaming** controls the stream.
  The check mark identifies the active scene.
- **Home Assistant** uses the [Home Assistant WebSocket API](https://contributors.home-assistant.io/core/internals/websocket-api/).
  Create a long-lived access token in your Home Assistant profile. The default is `ws://127.0.0.1:8123`.
  The plugin adds `/api/websocket` and subscribes to the entity IDs on the active profile.
  Enter an ID such as `light.desk` and choose a press action. Lights, switches and `input_boolean`
  support on, off and toggle. Choose **Turn on or activate scene** for `scene.work`. Sensors and
  binary sensors only show state. **Show state only** is the default for every entity.

The server and credential are stored together in `obs.json` or `home-assistant.json` beside
`config.json`, unencrypted with file mode `0600`. Keep these files private. Sharing `config.json`
still exposes names such as your scenes and entity IDs. The services never replay a press on reconnect.

### Discord

Mute your microphone or silence everyone in a Discord call. The key shows whether you are muted.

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

The form shows connection and sign-in errors. **Retry** reconnects. **Sign out** forgets the saved
token on this computer and keeps the app registration. Press the key to sign in again.

What you paste and the sign-in are kept in `discord.json` and `discord-token.json` beside
`config.json`, unencrypted but readable only by you. To sign in, `curl` contacts discord.com; the rest
goes through Discord's local socket, also when Discord is a Flatpak. Discord lets one program at a
time control the voice settings, and puts them back as they were when that program, here blooddeck,
quits.

### Writing one

If nothing here does what you want and you can write a little code, you can make your own. A plugin is any program, in any language. [docs/writing-plugins.md](docs/writing-plugins.md) goes through it
step by step, with `examples/dice.py` as the example, and says how to add one to the app itself.

## Decks

blooddeck knows most Stream Deck models, from the six-key Mini to the 36-key + XL, and works out
which one you have when you plug it in.

Only the MK.2 has been tried on real hardware. The others follow what the `elgato-streamdeck` crate
says about them and pass the same tests with a pretend deck: the first Stream Deck, V2, Mini, Neo, XL,
+, + XL, Pedal and the modules. Dials, touch strips and the Neo's screen do nothing yet. With several
decks connected, the app uses the first it finds.

To add a model that talks like one of these, add a row to `all` in `devices.blood`: its USB product
id, columns, rows, picture size, and how the picture is turned. The window, the pictures and the keys
follow from that. One that talks differently also needs a `Wire` there and its reports in
`protocol.blood`.

## Config

Most people never need this part, because the window covers everyday setup. It is for editing by hand, copying your
setup to another computer, or adding a plugin you wrote. Your keys and profiles are all in one readable text file.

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
| `sequence` | `[{"profile":"Setup","key":1},{"profile":"Setup","key":4}]` | Runs the actions of those keys in order |

`icon` is a picture file (PNG, JPEG, WebP or SVG; `~/` works, other paths are relative to the config
folder) or the name of an installed app's icon, such as `"firefox"`. **More icons** in the window lists the app's own icons, those of installed apps,
and pictures in the config folder and its `icons` folder.

The window does all of this too, see [The window](#the-window), and rewrites `config.json` in a standard layout. Commands take quotes, but
`~`, `$VAR` and pipes need `sh -c '...'`. Unknown fields in the file are refused, so a misspelt one is never dropped.

`"brightness": 60` at the top level sets the deck's brightness. Without it the deck keeps its own.
`"startup_profile": "work"` opens that profile at launch and after importing a deck. By default the first
profile opens. Renaming a profile updates the preference and deleting it restores the default.

Hotkeys need write access to `/dev/uinput`. They send key positions, so letters follow a US layout.

Closing the window hides it in the tray when the desktop has one. Set `"quit_on_close": true` to quit
instead. Without a tray the app always quits on close.
`just autostart-on` starts it hidden at login, `just autostart-off` undoes that.

The deck can be unplugged and plugged back in at any time, or be missing at start.

## Limits

A few things don't work perfectly yet.

On GNOME the window runs through XWayland, so it can look soft on fractional display scaling.
Labels use one font, Sofia Sans, so
scripts it lacks show as boxes. SVG icons that rely on radial gradients, masks or filters draw
incompletely; use a PNG for those. A changed picture file shows after the next config change.

## When it quits

The app says why it quits on its error output, which the journal keeps when it starts at login
(`journalctl --user | grep blooddeck`). No such line means it crashed or was killed outright.

## Tests

This part and the next are for people who want to work on blooddeck itself.

`just test` runs the Blood unit tests and the installer tests in `packaging/test_prereqs.py`.
`just e2e` runs the real app against a pretend deck. The tests use a hidden desktop, config
folder and session bus of their own, so they never touch your deck, your config or a running copy.
What hotkeys and macros type goes to a file, through `BLOODDECK_UINPUT`.
They need GNOME's `mutter` with Xwayland, `dbus-daemon`,
`xprop`, ImageMagick, `curl`, `openssl` and Python with PyGObject, Pillow and `websocket-client`. Local
HTTP, HTTPS and WebSocket servers simulate Key Lights, a Hue Bridge, OBS and Home Assistant. Weather, desktop controls,
audio and Discord use stand-ins. Tests run in parallel with a limit on the number of hidden desktops.
`just e2e --repeat 5 plugins` repeats one suite. `BLOODDECK_E2E_KEEP=1` keeps the files each run made.

`BLOODDECK_DEVICE=/dev/hidrawN` makes the app use that device and no other. The tests name a
pseudo-terminal there, and the model in `BLOODDECK_PRODUCT`, such as `006c`.

## Layout

Blood unit tests sit beside what they test, as `NAME_tests.blood`.

| Folder | What is in it |
|---|---|
| `src/app/` | `window` runs the main loop, `views` draws the window, `host` runs plugins, `saving` changes the config, `transfer` and `backup` move decks between computers, `deck` handles the hardware. Also `config`, `state`, starting programs, settings and the command line (`main`) |
| `src/deck/` | `devices` has one row per known deck; wire formats, Linux hidraw access, drawing and encoding key pictures |
| `src/forms/` | What the forms for keys and profiles and the icon browser know, without drawing |
| `src/looks/` | Icons, colours, the font, and the drawings that plugins put on keys |
| `src/plugins/` | Plugin messages and restarts, catalog, device integrations, timekeeping, command checks and service connections. `bundled` dispatches the plugins. `measuring` and `sensors` read the computer |
| `src/desktop/` | D-Bus, file chooser, tray icon, title bar, virtual keyboard, monitors, Elgato light discovery and control |
| `docs/` | How to write a plugin, and the pictures in this file |
| `examples/` | Example plugins, in Python and Blood |
| `tests/e2e/` | End-to-end tests |
| `packaging/` | Prerequisite installer, Flatpak, desktop entry, app icon, font licence, udev rules |
| `build/` | Where `just` puts programs; not in git |

## Licence

GPL-3.0-or-later, see `LICENSE.md`. Informed by [OpenDeck](https://github.com/nekename/OpenDeck)
(GPL-3.0-or-later). `protocol.blood` and `devices.blood` are derived from
[elgato-streamdeck](https://github.com/OpenActionAPI/rust-elgato-streamdeck) (MPL-2.0).

`src/looks/typeface.blood` and `outlines.blood` hold the font [Sofia Sans](https://github.com/lettersoup/Sofia-Sans), under the
SIL Open Font License in `packaging/fonts/OFL.txt`. `make.py` beside it made them.

Not affiliated with Elgato.
