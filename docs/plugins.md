# Bundled plugins

Search the **Library** for a plugin or choose **Add more plugins**. **Install** adds a bundled
plugin's name to your [config](config.md). Change or clear any keys that use it before choosing
**Remove**. Some plugins also need host tools. Use `just prereqs --plugins` for the Flatpak or
`just prereqs native --plugins` for a native build.

If a key isn't updating, check [plugin health](#plugin-health). Plugins made for Elgato's
software aren't compatible. You can also [write your own plugin](writing-plugins.md).

## Plugin catalogue

| In the library | Name in `config.json` | What you can do |
|---|---|---|
| [Clock](#clocks-timers-and-counters) | `clock` | Choose from nine looks, 12 or 24 hours, seconds, date, city and time zone |
| [Date](#clocks-timers-and-counters) | `date` | Show the date or days to an event, with seven date formats, city and time zone |
| [Timer](#clocks-timers-and-counters) | `timer` | Count down, pause, blink, repeat, alternate focus and breaks or send alerts |
| [Stopwatch](#clocks-timers-and-counters) | `stopwatch` | Count up with optional tenths and laps |
| [Counter](#clocks-timers-and-counters) | `counter` | Count presses, set a starting value, step, direction and goal, or hold to reset |
| [Volume](#audio-and-playback) | `mute` | Show the output level, toggle mute or set a fixed volume |
| [Volume up, Volume down](#audio-and-playback) | `volume-up`, `volume-down` | Step or repeat while held, with an optional 150% ceiling for Volume up |
| [Microphone](#audio-and-playback) | `microphone` | Mute, unmute, toggle or hold to talk on a selected input |
| [Audio device](#audio-and-playback) | `audio-device` | Set the default input or output, alternate between two or cycle |
| [Play or pause, Next track, Previous track](#audio-and-playback) | `play-pause`, `next-track`, `previous-track` | Control the active player or a specific one, show artist and title or seek |
| [Lock screen](#desktop-controls) | `lock` | Lock or request sleep, with an optional one-second hold before sleep |
| [Desktop controls](#desktop-controls) | `desktop` | Silence notifications, keep awake or set deck brightness |
| [Bing wallpaper](#bing-wallpaper) | `bing-wallpaper` | Cycle regional pictures on press or at intervals, or get the latest daily |
| [Processor, Memory, Graphics](#system-readings-and-looks) | `cpu`, `memory`, `gpu` | Show usage, set warning thresholds, choose memory units or pick a GPU |
| [Processor heat, Drive heat](#system-readings-and-looks) | `temperature` | Show one sensor in °C or °F |
| [All temperatures](#system-readings-and-looks) | `temperatures` | Show the hottest sensor per part or up to four selected rows |
| [Fan speed](#system-readings-and-looks) | `fan` | Show rpm and warn when a fan slows down |
| [Disk space](#system-readings-and-looks) | `disk` | Show free or used space or a percentage and warn when space runs low |
| [Network](#system-readings-and-looks) | `network` | Show download, upload or both in bytes or bits |
| [Internet speed test](#internet-speed-test) | `speed-test` | Measure download, upload and latency on a schedule or on press |
| [Battery](#system-readings-and-looks) | `battery` | Choose a battery and show its charge and charging state |
| [Monitor](#monitor) | `monitor` | Adjust brightness, contrast, volume, input or power for one or all monitors |
| [Key Light](#key-light) | `keylight` | Control Elgato lights and groups over Wi-Fi, adjust levels and save presets |
| [Philips Hue](#philips-hue) | `hue` | Control lights, plugs, rooms, zones and scenes or show live sensor readings |
| [Macro](#macro) | `macro` | Record, edit and repeat keystrokes and clicks with delays |
| [Coding agent](#coding-agent) | `coding-agent` | Open Claude Code, Codex or another agent in a terminal and see when it is working or needs you |
| [Command status](#command-status) | `command-status` | Run a local check on a timer and show the first line or a percentage |
| [OBS Studio](#obs-studio-and-home-assistant) | `obs` | Switch scenes, record or stream and show live status |
| [Home Assistant](#obs-studio-and-home-assistant) | `home-assistant` | Show sensors, control lights and switches or activate scenes |
| [Weather](#weather) | `weather` | Find a city and show temperature, conditions, humidity, wind, precipitation or UV |
| [Discord](#discord) | `discord` | Mute or deafen yourself and see your current state |

## System readings and looks

![Clock faces, charts, gauges, rings, a thermometer, a timer, the date and tomorrow's weather](images/looks.png)

The editor previews each look with the current reading. Depending on the key, you can choose
Fill, Blood, Blocks, Ring, Gauge, Number, Chart, Bars or Icon. Processor also offers **Cores**,
temperature has **Tube** and Battery has **Cell**.

**Colour of the amount** changes the meter independently of the [key background](usage.md#key-colours-and-themes).
Choose a fixed colour, **Match text** or **Automatic** to follow the reading. Icon and Number usually
have no meter. Your own icon replaces the built-in one on the Icon look.

**Network** shows rates in bytes per second (`MB/s`) or bits per second (`Mb/s`). Pick an adapter
or leave **All** to combine them. **Both** puts download on top and upload underneath, at the same
size. **Rate colour → By direction** keeps download blue and upload orange at any speed. A fixed
colour or **Match text** applies to both. The arrows still show the direction, even on **Number**.

**Fill** gives each direction its own horizontal meter when showing both. A dot means there's
traffic below 1% of the scale. **Chart** and **Bars** show each direction's last 12 readings,
newest on the right. Both rows use the same scale, set by the highest visible rate in those
12 readings, with a minimum of 100 kB/s (800 kb/s). The editor shows the current scale.

**Processor heat** and **Drive heat** start with different sensors. Both let you choose from the
temperature sensors Linux reports, including individual cores, SSDs, memory, graphics and the
mainboard where available. Linux names some sensors only by number.

Graphics supports AMD and Intel, and Nvidia with `nvidia-smi`. Only Intel has been tried on real hardware.
A missing adapter or sensor is shown as missing. The
`warn` setting uses percent for CPU, memory and graphics, decimal GB free for disk, and rpm for fans.
Zero keeps the usual colour behaviour.

## Internet speed test

Install **Internet speed test** from **Add more plugins** and put it on a key. The first test
runs when the key becomes visible. **Minutes between tests** defaults to 60. Set it to **0**
for press only. Press to run early. Visible keys share the results and the shortest positive
interval, measured from the end of the last attempt. Tests never overlap and stop when the
last key needing a test leaves the active profile.

The plugin uses host `curl` and [Cloudflare's speed test service](https://github.com/cloudflare/speedtest)
at `speed.cloudflare.com`. A zero-byte request measures latency. Separate timed transfers
measure download and upload over one HTTPS connection. Only zeroes are uploaded.
The editor shows the server, data centre code when available, time of the test, transfer
duration, payload, latency and both rates. The key can show either or both rates with the
Network looks above, in bits or bytes per second. A custom label takes the place of the
server caption on a graph or number.

| Test size | Download | Upload | Hourly for 24 hours, plus protocol overhead |
|---|---:|---:|---:|
| Quick (default) | 10 MB | 2 MB | 288 MB |
| Extended | 4 × 25 MB | 25 MB | 3 GB |

Short transfers can understate throughput on fast connections. Try **Extended** to give
the connection longer to reach speed. Results can differ from a multi-connection speed test.
Extended divides the full 100 MB by the combined time of four downloads. This avoids a
single large request that Cloudflare can reject with HTTP 403. If any transfer fails,
the key shows the error and the editor identifies the failed step and keeps the last
complete result. Press the key to try again.

The key with the shortest positive interval sets the scheduled test size. A press uses
the size on the pressed key. Changing size alone waits for the next test.

For example, add `{"name":"speed-test"}` to `plugins` and use this key for a test every two hours.

```json
{ "key": 0, "plugin": "speed-test", "settings": { "minutes": 120, "size": "quick", "shows": "both", "unit": "bits", "style": "number" } }
```

## Clocks, timers and counters

Leave the time zone empty for local time or enter an IANA name such as `Australia/Brisbane` or `UTC`.
Named zones use the system zone database and `/usr/bin/date`. The city field is an optional caption.
To count down to an event, enter a target date as `YYYY-MM-DD` on a **Date** key.

For an analogue clock with a second hand, add `{ "name": "clock" }` to `plugins` and put this
entry in a profile's `keys` array.

```json
{ "key": 0, "plugin": "clock", "settings": { "style": "analog", "date": "%a %d", "hours": 24, "seconds": true } }
```

`date` takes a `strftime`-like format. For example, `"%A"` shows the weekday and `""` hides the date.

Timer and Stopwatch keep running when hidden and follow a key dragged to a new position or profile.
Their state lasts until the plugin exits. Timers run for one second to 24 hours. For 30 seconds set
minutes to zero and seconds to 30. In pause mode, tap to pause or resume and hold to reset.
A focus timer alternates between work and breaks. Optional alerts use `notify-send`, including for
hidden timers. With laps enabled, holding Stopwatch freezes the display for four seconds while timing continues.

Counter saves its count to the config. To count down from ten, set **Starting value** to 10, choose
**Down** and set the hold action to **Back to starting value**. Changing the starting value leaves an
already saved count alone until reset.

## Audio and playback

The [Music profile](usage.md#music-animation) combines playback controls with an equaliser.
You can also add individual controls to any profile.

Sound keys use [WirePlumber's wpctl](https://pipewire.pages.freedesktop.org/wireplumber/man/wpctl.html).
Named devices and the **Audio device** picker need `wpctl list audio sinks` and `wpctl list audio sources`.
A change of default targets new streams. An existing call can stay on its original device.
For a pair, choose two outputs or two inputs. **Volume up** and **Volume down** repeat after
half a second if an interval is set.

For repeatable presets choose **Mute microphone** or **Unmute microphone**. These work on a key
or in a multi-action. The plugin checks the resulting state on the same input before allowing the
next step. A toggle and Hold to talk require a direct press. While a release is waiting for a mute,
other microphone keys cannot open the input.

Hold to talk needs an input it can identify by name or serial number. Releasing the last hold,
unplugging, switching profiles or quitting normally mutes that original input. Release interrupts
a slow volume poll. The plugin checks the input's identity before muting and reads back its state.
Until it confirms the mute, **Check mic** stays on the keys and the window warns you, even on
another profile. Check the input in your sound settings. The plugin retries while it can verify the
original device and makes up to three final retries when quitting. If the audio tool stays unavailable
or the device can no longer be identified, the input may still be open.

Playback keys use `busctl` and [MPRIS](https://specifications.freedesktop.org/mpris/latest/Player_Interface.html).
They prefer a playing app and remember it when paused. Pick a specific player to keep several keys
on the same app. Play or pause also offers seek steps in players that support them.

## Desktop controls

Silence notifications, stop the computer from going to sleep, dim the deck in the evening, or lock the screen
as you walk away.

Do not disturb uses GNOME's notification banner setting through `gsettings` or `dunstctl` on other
desktops running Dunst. The setting stays in effect until changed. Keep awake uses `systemd-inhibit`
to block idle and sleep until the next press, leaving the last visible Keep awake key or quitting.

**Deck brightness** sets a fixed level or alternates between **Day** and **Evening**, using the same
setting as the window. The label shows what the next press will set. The [key colour](usage.md#key-colours-and-themes)
shows the current level, falling back to **Default** if it matches neither preset.

**Lock screen** uses `busctl`. Its sleep option runs `systemctl suspend`, optionally only on release
after a one-second hold.

## Bing wallpaper

Install **Bing wallpaper** and choose a **Region** on the key. **Automatic** lets Bing choose.
Pick **Other…** to enter a language and country code such as `nl-NL`. Some markets share images.
On the first change the plugin checks [Bing's archive](https://www.bing.com/HPImageArchive.aspx?format=js&idx=0&n=8)
for up to eight recent pictures and sets the newest one marked available for wallpaper use.
Each press steps back one picture and wraps to the newest. Keys for the same region share a position.
The plugin checks for new pictures on the next change after an hour. A new daily picture starts a fresh cycle.
The photo spans the key above the position or your custom label. The editor shows the
downloaded image's pixel dimensions and photo credit.

Choose **Change wallpaper** on the key.

- **On press** is the default. There is no background polling.
- **Rotate** advances through the pictures every `minutes` minutes (default 60, minimum 1).
  A press advances immediately and restarts the interval.
- **Latest daily** checks the archive afresh and sets its newest eligible photo once each
  local day. Set a time such as `07:30` or leave it blank for midnight. If blooddeck opens
  later, it catches up. You can still press to advance after the daily change.

One schedule runs while blooddeck is open, even on a different profile. The first scheduled
key in profile order, then key number, controls it. The editor identifies that key when
another key is selected. Restarting remembers the last successful change. Missed intervals
advance once, and a failed automatic change retries after five minutes.

Each change checks the active displays at their physical resolution, before desktop scaling.
If any display exceeds 1920 × 1080, blooddeck requests Bing's UHD version (3840 × 2160).
This includes 5K and ultrawide screens. The desktop handles scaling and cropping. If UHD is
unavailable or display detection fails, the plugin can use the archive's original image,
normally 1920 × 1080. Cached HD pictures upgrade as you cycle through them. The plugin
uses `busctl` on GNOME and Cinnamon, `kscreen-doctor` on Plasma and `xrandr` as a fallback.

The plugin uses host `curl`, then `gsettings` on GNOME or Cinnamon, or `plasma-apply-wallpaperimage`
on KDE Plasma. It sets GNOME's light and dark wallpapers where available. It keeps eight recent
images and a spare slot in `$XDG_DATA_HOME/blooddeck/wallpapers` (usually
`~/.local/share/blooddeck/wallpapers` for the native build). Leave those files in place while
using the wallpaper. The desktop keeps it when blooddeck quits.

Add `{"name":"bing-wallpaper"}` to `plugins` for a hand-written config. This key requests
Australia's latest wallpaper after 7:30 am. For a half-hourly rotation, use
`"schedule": "rotate", "minutes": 30` in place of `schedule` and `after`.

```json
{ "key": 1, "plugin": "bing-wallpaper", "settings": { "region": "en-AU", "schedule": "daily", "after": "07:30" } }
```

## Coding agent

Install **Coding agent** from **Add more plugins** and put it on a key. Pick the agent and type your
project's folder. A press opens the agent there in a new terminal, ready to type.

| Agent | Last session | Pick a session | Opening prompt | Model | Live state |
|---|---|---|---|---|---|
| Claude Code | Yes | Yes | Yes | Yes | Running, Working, Needs you, Done |
| Codex | Yes | Yes | Yes | Yes | Running |
| Gemini CLI | Yes | | Yes | Yes | Running |
| GitHub Copilot | Yes | Yes | Yes | Yes | Running |
| OpenCode | Yes | | Yes | | Running |
| Aider | Yes | | | Yes | Running |
| Qwen Code | Yes | Yes | | Yes | Running |
| Your own command | | | | | Running |

The form hides what an agent can't do and says which agents aren't installed. The agent runs through your
login shell, so one installed with nvm or Bun is found and has the API keys your shell sets. If it fails,
the terminal stays open with a shell in the project.

While no session is open, the key shows the project's git branch. Keys with the same agent and folder share
their state, and several sessions show the one that needs you most. The state is checked every two seconds.
Set separate colours for **Working** and **Waiting** under **Key colour**. For the live state, Claude Code gets
extra hooks for that session with `--settings`. Your own settings and hooks still apply and aren't changed.
If **Extra arguments** has a `--settings` of its own, the key only shows Running.

Each press opens another session, except within two seconds of the last. The key can't bring an open terminal
to the front. **New worktree** adds a git worktree and branch for each session, called `agent-DATE-TIME`, in a folder
beside the project. Remove it with `git worktree remove` when you are done.

**Automatic** uses `xdg-terminal-exec` if you have it, then the first of Ptyxis, Konsole, GNOME Terminal, GNOME
Console, Xfce Terminal, MATE Terminal, Ghostty, kitty, Alacritty, WezTerm, foot and xterm.

Agents ask for permission as usual. If you disable these prompts with an argument, an accidental
press can start the agent with your opening prompt and no further confirmation. The
[import preview](config.md#move-a-deck-to-another-pc) shows the full command for each of these keys.

```json
{ "key": 4, "plugin": "coding-agent",
  "settings": { "agent": "claude", "folder": "~/repos/app", "prompt": "Review my uncommitted changes" } }
```

`start` is `""`, `"continue"` or `"pick"`. `worktree` is `true` or `false`. The other settings are `model`, `args`,
`terminal` (the program, such as `"ghostty"`) and, with `"agent": "custom"`, `command`.

## Command status

Use a trusted, read-only command. It runs automatically with your user permissions while the key
is visible. The plugin splits arguments like [Run a command](usage.md#apps-and-commands). Press Enter or
finish editing before the check starts.

This example checks a user service every ten seconds and opens its logs when you press the key.
Replace `example.service` with your service name and `xterm` with a terminal that accepts `-e`.

```json
{ "key": 3, "plugin": "command-status",
  "settings": { "command": "systemctl --user is-active example.service", "interval": 10, "timeout": 2 },
  "run": ["xterm", "-e", "journalctl", "--user", "-u", "example.service"] }
```

Checks are serial. Keys with the same command, interval and timeout share a result. The interval is
1–86400 seconds and timeout is 1–10 seconds. Output is limited to 4 KiB. The first line can be
plain text or a whole percentage from 0 to 100. A non-zero exit code replaces the output on
the key with a message such as **Exit 3**. Timeouts also show on the key.
If a profile or config change interrupts a check, the plugin keeps its previous result and
retries promptly if the check is still visible.

## Weather

Enter a city or postcode and press **Search** or Enter. Pick a result by region and country.
Only a submitted search goes to [Open-Meteo's location search](https://open-meteo.com/en/docs/geocoding-api).
Choosing a result saves its name and rounded coordinates in `config.json`. **Enter coordinates**
still accepts latitude and longitude separated by a comma. Manually entered text is saved as typed.
Check the config before sharing. The plugin uses host `curl` to send coordinates rounded
to two decimal places to [Open-Meteo](https://open-meteo.com/en/docs). No location is detected.

Use **Show on key** to pick a reading for **Now**, **Today** or **Tomorrow**.
Temperature and feels-like readings use °C or °F and show the daily low and high for a forecast.
Conditions use the day's most severe weather code. Daily forecasts show mean humidity,
peak wind speed or gusts (km/h or mph), highest precipitation chance, total precipitation
(mm or inches) or peak UV index. Keys for one place share all readings for 15 minutes,
so you can put several on a profile. Hidden keys make no forecast requests.

```json
{ "key": 2, "plugin": "weather", "settings": { "place": "Brisbane, Queensland, Australia", "location": "-27.47,153.03", "shows": "tomorrow", "metric": "chance" } }
```

[Weather data by Open-Meteo](https://open-meteo.com/) and [location data by GeoNames](https://www.geonames.org/)
via Open-Meteo are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
blooddeck rounds readings, converts units and translates weather codes into words and icons.
The [free service](https://open-meteo.com/en/terms) is for non-commercial use.

## Monitor

Use a key to change a monitor's brightness, contrast, volume or input.

Works with Dell and other monitors that speak DDC/CI, over the video cable. In a Dell's own menu, DDC/CI must be on.
Choose one display or all detected displays. The editor previews live readings. For a level, **Day and evening**
alternates between two percentages.

If Linux restricts access to the monitor, the editor offers **Allow access**. Linux asks for a
password through `pkexec`. This installs `/etc/udev/rules.d/60-blooddeck-monitor.rules` to let
the active local user access the graphics card's I²C lines. To undo it, remove that file and
restart. The [device rules](../README.md#device-access-and-plugin-tools) also include this permission.

If there are no `/dev/i2c-*` devices, load the `i2c-dev` module. The key says **Can't** for
features the monitor doesn't offer. The two USB-C input numbers are Dell's and may differ on
other monitors. Picture-by-picture and the USB switch aren't covered.

## Key Light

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

## Philips Hue

Turn a room off, set a desk lamp to warm white or bring up a scene you made in the Hue app.
A sensor key lights up amber when it detects motion or an open contact. You can change both the alert and clear colours.

![A simulated Hue Bridge reporting motion in the hall. The first key shows motion, 23.5 °C and 316 lux together. The next three show individual readings.](images/hue-sensor.png)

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

## Macro

A macro types and clicks for you. Record something you do often, such as signing off an email, and play it back with one
press.

![The form of a macro key that types a sign-off, with its six steps listed](images/macro.png)

Press **Record**, type, click and scroll in the red box, then press **Stop recording**. You can
also write the steps, separated by commas. Click a step to change or delete it. A red edge marks
a mistake. The list hides waits you've chosen to skip.

| Step | Does |
|---|---|
| `ctrl+shift+t`, `enter`, `f5` | Presses keys, as in a hotkey |
| `"Hello, you"` | Types text |
| `click`, `rightclick`, `middleclick` | Clicks where the pointer is |
| `scrollup`, `scrolldown` | Scrolls one notch |
| `300ms` | Waits, up to `60000ms` |

A press plays them once, over and over while held, or until the next press. Pressing a playing macro
key again, switching profiles, unplugging the deck or blanking it on lock stops playback.
Select a step to move it earlier or later. A final wait counts before
the next round, along with the gap between rounds (50–60000 ms). **Skip them** leaves out the recorded waits.

- Recording covers only the red box. Watching the whole desktop would need read access to every keyboard,
  which would let any program of yours log what you type.
- The recorder leaves out pointer positions. Write shortcuts that the desktop intercepts, such as those using Super.
- Steps are kept as plain text in `config.json`. Leave out passwords.
- Like hotkeys, macros need write access to `/dev/uinput` and follow a US layout.

## OBS Studio and Home Assistant

Switch scenes and start recording in OBS Studio, or see and control your lights, switches and sensors at home through
Home Assistant.

Each optional plugin needs **Python 3 and [websocket-client](https://websocket-client.readthedocs.io/en/latest/)** on the host.
The module must be available to `python3 -I`, including when using the Flatpak. On Fedora the package
is `python3-websocket-client`. Each service shares one connection across its visible keys and closes it
when the last one leaves the active profile. An OBS step on a hidden profile can open a temporary
connection for that step. Changes made in the other app update the keys.

In the key editor enter a WebSocket server and its credential, then choose **Save connection**.
Leave the address blank for the local default. Use `wss://hostname:port` for a remote server with
a trusted certificate, without a path. Plain `ws://` is limited to `localhost` or `127.0.0.1`.
Redirects are disabled. Changing the address requires entering the credential again.
**Retry** reconnects using the saved settings.

- **OBS Studio** uses the [OBS WebSocket 5 protocol](https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md).
  In OBS, open **Tools → WebSocket Server Settings**, enable the server and authentication, and copy
  its password. The default is `ws://127.0.0.1:4455`. Choose a program scene from the list,
  toggle recording or show streaming status. For a repeatable preset, choose **Start recording**
  or **Stop recording**. A multi-action checks the selected scene or recording state, changes it
  only if needed and waits for confirmation. If a recording is paused, **Start recording** asks
  you to resume it in OBS and ends the sequence. A failed or lost reply also ends the sequence. Check OBS
  before retrying, since a lost reply can follow a successful action. Only **Start or stop streaming**
  controls the stream, by direct press. The check mark identifies the active scene.
- **Home Assistant** uses the [Home Assistant WebSocket API](https://contributors.home-assistant.io/core/internals/websocket-api/).
  Create a long-lived access token in your Home Assistant profile. The default is `ws://127.0.0.1:8123`.
  The plugin adds `/api/websocket` and subscribes to the entity IDs on the active profile.
  Enter an ID such as `light.desk` and choose a press action. Lights, switches and `input_boolean`
  support on, off and toggle. Choose **Turn on or activate scene** for `scene.work`. Sensors and
  binary sensors only show state. **Show state only** is the default for every entity.

The server and credential are stored together in `obs.json` or `home-assistant.json` beside
`config.json`, unencrypted with file mode `0600`. Keep these files private. Sharing `config.json`
still exposes names such as your scenes and entity IDs. The services never replay a press on reconnect.

## Discord

Mute or deafen yourself in a Discord call. The key follows changes you make in Discord.
You'll need to register a Discord app before signing in.

1. Give a key the Discord plugin and press **Make a Discord app**. On the app's OAuth2 page, add the
   redirect `http://localhost` and copy the client ID. Either turn on Public Client or copy the
   secret too.
2. Paste the client ID and, if needed, the secret into the key editor and save.
3. With Discord running, press the key when it says "Sign in" and approve in Discord.

If you distribute a build, you can register a Public Client and put its ID in `BUILT_IN` in
[`discord.blood`](../src/plugins/discord.blood). Never put a secret there. Until Discord approves the
app, its documentation allows only invited testers, up to 50.

The form shows connection and sign-in errors. **Retry** reconnects. **Sign out** forgets the saved
token on this computer and keeps the app registration. Press the key to sign in again.

What you paste and the sign-in are kept in `discord.json` and `discord-token.json` beside
`config.json`, unencrypted but readable only by you. To sign in, `curl` contacts discord.com.
The rest goes through Discord's local socket, including when Discord is a Flatpak. Discord lets
one program at a time control the voice settings and restores them when blooddeck quits.

## Plugin health

Each plugin runs in its own process and keeps its keys up to date. For example, one clock plugin
can show the time in several cities, each with a different look.

If a plugin exits or can't start, blooddeck tries again after 1, 2, 4, 8, 16 and 32 seconds,
then once a minute. Running for a full minute resets this delay.

Open **Settings → Plugin health** to see each process, its connection to blooddeck, the last
successful key update and problems on visible keys. A process can be connected while its service
still needs an account or host tool. An unchanged reading may produce no new message.
**Retry now** starts a stopped plugin before the next automatic attempt. You can also reconnect a
service, retry failed status checks, retry an internet speed test or refresh weather.

## Writing a plugin

You can write a plugin in any language. The [plugin guide](writing-plugins.md) walks through
[a die that rolls when pressed](../examples/dice.py), explains how to [report live state for key colours](writing-plugins.md#key-colours-and-live-state)
and shows how to bundle a plugin with the app. There's also a [counter written in Blood](../examples/counter.blood).
