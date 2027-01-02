# <img src="packaging/io.github.gcaton.blooddeck.svg" width="48" alt=""> blooddeck

**Set up and run your Elgato Stream Deck on Linux.**

Drag an app, a shortcut or a live reading onto a picture of your deck. Changes appear on the keys
as you make them. A key can show how busy your processor is, turn red when you mute your mic or
get everything ready for a meeting with one press.

[Getting started](#getting-started) · [Supported decks](#decks) · [The window](#the-window) ·
[Plugins](#plugins) · [Config](#config) · [Tests](#tests) · [Contributing](CONTRIBUTING.md)

![The blooddeck window with the keys on the left, four profiles below them and the library on the right](docs/images/window.png)

## What you can do with it

- [Start an app or run a command](#apps-and-commands), send a keyboard shortcut or play a [macro](#macro).
- Open an [AI coding agent](#coding-agent) in your project and see when it needs you.
- Check [system readings](#system-readings-and-looks), the [weather](#weather) or the [days left to an event](#clocks-timers-and-counters).
- [Test your internet speed](#internet-speed-test) and change [Bing wallpapers](#bing-wallpaper) on a schedule or with a key.
- Control [sound and playback](#audio-and-playback), a [monitor](#monitor), [Elgato Key Lights](#key-light) or [Philips Hue](#philips-hue).
- Connect [OBS Studio and Home Assistant](#obs-studio-and-home-assistant) or [Discord](#discord).
- Run several actions in order with a [multi-action key](#multi-action-keys).
- Switch [profiles](#profiles) for work, calls and games, or [move your deck to another PC](#move-a-deck-to-another-pc).
- Choose a [theme](#key-colours-and-themes) for each profile, animate the grid or give a key different colours for each state.
- Fill a profile with an [equaliser, rings or waves](#music-animation) that move with the sound your computer plays.

blooddeck is a native app written in [Blood](https://blood-lang.org/). It comes with its own plugins
and you can [write more](#writing-one). Plugins made for Elgato's software aren't compatible.

## Getting started

Choose a **Flatpak** or a **native build** on Linux (x86_64 or aarch64).
Only builds from source need `just`, Python 3 and a checkout of this repository.
Quit other deck software before opening blooddeck so only one app draws on the keys.

### Flatpak

With [Flatpak installed](https://flatpak.org/setup/), download `blooddeck-x86_64.flatpak` or
`blooddeck-aarch64.flatpak` from the [latest release](https://github.com/gcaton/blooddeck/releases/latest).
Run `uname -m` to see which one you need. In the download folder, run

```sh
flatpak install --user "./blooddeck-$(uname -m).flatpak"
flatpak run io.github.gcaton.blooddeck
```

Flatpak can fetch the required runtime from Flathub. To update, download the new bundle,
install it the same way and choose **Quit** in the tray before reopening blooddeck.
See [device access and plugin tools](#device-access-and-plugin-tools) if your deck needs permissions.

To build the Flatpak yourself, run these commands from the repository folder as your usual user.

```sh
just prereqs
just flatpak
```

`just flatpak` finishes after installing. Open **blooddeck** from your application menu or run
`flatpak run io.github.gcaton.blooddeck`.

Commands on keys and plugins you write run on the host. Try
[setting up your first key](#your-first-key). See [packaging](packaging/README.md) for
build details and the [Flathub checklist](packaging/README.md#before-sending-it-to-flathub).

### Native build

```sh
just prereqs native
just window
```

`just window` builds and opens the app. To add a launcher and icon without opening the window,
run `just build-window` followed by `just install-desktop`. The launcher points at
`build/blooddeck-window` in this checkout. Install the launcher again if you move the checkout.

The native build uses Blood 0.0.26 from `~/.blood/bin/blood` unless you set `BLOOD`. The window
needs Clang with [C23 `#embed`](https://clang.llvm.org/c_status.html#c23) support, `wgpu-native` v29
(library in `/usr/local/lib`, headers in `/usr/local/include/webgpu`), a Vulkan driver and development
packages for Wayland, XCB including RandR, xkbcommon, FreeType, HarfBuzz and Fontconfig.

### Device access and plugin tools

If the deck stays disconnected or hotkeys don't work, check device permissions. Skip this step
if your system already provides access. [`60-blooddeck.rules`](packaging/60-blooddeck.rules)
has separate rules for Elgato devices, virtual keyboard input and monitor controls.

- **Already have the app?** You can install just the rules you need without any build tools.
  An administrator can put the selected lines in
  [`/etc/udev/rules.d/60-blooddeck.rules`](https://www.freedesktop.org/software/systemd/man/latest/udev.html),
  keeping any existing rules. For the deck alone, use the `hidraw` line. Reload the rules with
  [`sudo udevadm control --reload`](https://www.freedesktop.org/software/systemd/man/latest/udevadm.html)
  and reconnect the deck, or reboot.
- **Building from the checkout?** Run `just prereqs --udev` for Flatpak or `just prereqs native --udev`
  for a native build to install all three rules. Reconnect the deck or reboot for them to take effect.

| Command | What it checks and installs |
|---|---|
| `just prereqs` | Flatpak build tools, runtime, SDK and LLVM extension |
| `just prereqs native` | Blood, its locked packages, Clang, wgpu-native and the desktop libraries |
| `just prereqs --plugins` | Flatpak prerequisites plus host tools for bundled plugins. Works with `native` too |
| `just prereqs all --udev` | Both builds, plugin tools and the device rules |

Add `--check` to any of these to report missing items without installing them. Host packages use
DNF on Fedora or APT on Debian and Ubuntu. See [packaging](packaging/README.md) for details.

## The window

The deck is on the left, with your profiles below it and the **Library** on the right.
You can start without a deck plugged in. The window starts with a 15-key MK.2 layout and
adjusts to your model when you plug it in. **Click a key in the window to edit it. Press the
physical key to run it.**

### Your first key

1. Drag **Clock** from the library onto an empty key. You can also click a library item to fill
   the first free key, or click an empty key first to choose the position.
2. Pick a clock face from the previews and choose whether to show the date and seconds.
3. Under **When pressed**, choose **Open an app** and pick your calendar. The key now shows the time
   and opens your calendar when pressed.
4. Choose **Done**, press Escape or click the same key again to return to the library.

Changes save automatically. **Undo** or Ctrl+Z takes back up to 40 changes in this session.
If a value is invalid, the editor explains why. Fix it or try leaving the form a second time
to discard the unsaved edit. **Change** replaces what's on a key and **Clear key** empties it.

You can change the label and icon on keys that offer them. To use your own pictures, open
**Settings → Open the config folder**, put the files in `icons/` and choose **More icons**
in the key editor.

![Editing a Processor key with ten previews of the current reading](docs/images/edit-key.png)

### Apps and commands

For a dedicated launcher, drag **App or command** onto a key and choose **Open an app**.
Scroll through the list or search by name or desktop ID. Apps with the same name show their
IDs so you can pick the right one. You can also type a unique name or full ID, with or without
`.desktop`, and press Enter. **Browse all apps** reopens the list without clearing the saved choice.

The key uses the app's icon if blooddeck can read it. Otherwise it shows the standard launcher icon.
Pick a different picture under **Icon** or **More icons** to keep it even when you switch apps.
Choose **Use app icon** to follow the selected app again. Adding **Open an app** to a display key
such as **Clock** leaves its face alone.

The list includes launchers in subfolders and skips hidden entries. A file called
`applications/games/Play.desktop` has the ID `games-Play`. Opening an app uses `gtk-launch` on the host.

Choose **Run a command** to supply arguments. For example, `xdg-open https://blood-lang.org/` opens
a page in your browser. Quotes group arguments. For shell features such as pipes or `$HOME`, invoke
the shell explicitly with `sh -c 'xdg-open "$HOME/Documents"'`.

### Profiles

A profile is a full set of keys. **New profile** adds a blank one. Click a profile card to switch to it,
then click it again to rename it, change its theme or delete it.

Under **Library → Open and switch**, choose how to get around from the deck.

- **Profile** opens a named destination. Add a key there to take you back.
- **Previous profile** and **Next profile** follow the order of the profile cards, wrapping at
  either end. Put them in the same positions on each profile for continuous navigation. The
  arrow shows the direction and `2/4` means you’re on the second of four profiles. Set a label
  to replace the count, or clear it to show your position again.

Give each profile a unique, nonblank name. The same rule applies separately to plugin names
in the configuration, including files you import.
Keys follow a rename. Remove references to a profile before deleting it.
If the deck reports several presses together, they all use the original profile. The first
profile switch in key order takes effect after those presses, including a switch at the end
of a multi-action.

With no key selected, open **Library → Profile templates** to preview a layout for the current deck.

| Template | Keys on a 15-key deck |
| --- | --- |
| **Meeting** | Separate microphone mute and unmute, volume controls, output switching, clock, 30-minute timer and stopwatch |
| **Streaming** | Start and stop recording in OBS, stream status, microphone controls, stopwatch, clock, CPU, memory and network |
| **System Monitor** | CPU, memory, download and upload, disk usage, processor temperature, GPU, fan and clock |
| **Productivity** | 25-minute focus timer with 5-minute breaks, stopwatch, task counter, clock, date, Do not disturb and playback |
| **Music** | The [Music animation](#music-animation), with previous, play/pause, next and speaker mute in the bottom row |

Smaller layouts keep the first controls that fit, except for Music, which has its own set for
[each size of deck](#music-animation). The last key is always **Back** to the profile
you started from. **Add** opens the new profile and enables its bundled plugins. It keeps existing
profiles and the startup setting. A name already in use gets a number, such as **Meeting 2**.
Edit the keys as usual, or use **Undo** to take back the whole addition in one go.

Audio controls use `wpctl`. Streaming uses your saved OBS connection, which you can set up on any
OBS key. Opening the profile doesn't start recording or streaming. Sensor availability varies by
computer. If an external plugin replaces a required bundled one, the preview explains the conflict.

![Previewing the Meeting template and its Back key on a 15-key deck](docs/images/templates.png)

Drag one key onto another to swap them. To move a key to a different profile, hold it over the
profile card until it opens, then drop it where you want it. You can also drop it straight onto
the card to use the same position if free, or the first empty key. The arrows beside the cards
work during a drag, including when dragging from the library.

![The Files key being dragged from the Home profile onto an empty key in the Calls profile](docs/images/drag.png)

### Settings and the tray

Open **Settings** from the window or tray to check the connected model and firmware, adjust brightness,
choose a startup profile, open the config folder or check the app version. **Credits and licences**
opens the [third-party notices](THIRD-PARTY-NOTICES.md).

By default, closing the window hides it in the tray and the keys keep working. Open blooddeck again
or choose **Show window** in the tray to return to the same window. To exit, choose **Quit** in the
tray or set **When I close the window** to **Quit**. Without a tray icon, closing always quits.

On a normal quit, blooddeck finishes pending autosaves and blanks every key on the connected deck.
If the app crashes or is forcibly killed, the last pictures can remain on the keys. Reopen blooddeck
to make them work again.

**Profile on startup** offers **First profile**, **Last used** and each named profile. Last used
remembers switches from the deck and the window in a private `last-profile` file beside `config.json`.
It falls back to the first profile if the remembered name is missing. Import starts a fresh session
on the first profile for this choice. The remembered name stays on this computer.

Under **When idle or locked**, choose how long to wait before dimming and whether to turn keys off
when the screen locks. Both are off by default. Idle brightness is half the selected level, rounded
up and capped at 10%. The deck wakes when you use the desktop or press a key. The press still works.
If you haven't set a brightness, the deck wakes at 100%.

Locking turns brightness down to zero, blanks the pictures, cancels holds, macros and pending
multi-action steps, and ignores deck presses until unlock. The desktop needs to report its state over D-Bus.
Blooddeck checks GNOME's IdleMonitor and ScreenSaver interfaces and the freedesktop ScreenSaver
interface used by Plasma. If idle time is unavailable the timer follows the deck alone. Settings
warns if lock detection is unavailable. If the connection drops while locked, the keys stay off
until the desktop reports an unlock or you disable **Turn keys off when the screen locks**.

For the native app, turn on **Start at login, in the tray** in Settings. The command-line
equivalents are `just autostart-on` and `just autostart-off`. For Flatpak, add
`flatpak run io.github.gcaton.blooddeck --hidden` to your desktop's startup apps.

### Key colours and themes

Click a key and pick a swatch under **Key colour**. **More colours** adds bright and light shades,
black, white and a **Hex** field for colours such as `#164f75`. Text and built-in icons turn dark
on light backgrounds.

To see at a glance whether your microphone is live, search the library for **Microphone**, click
**Install** if needed and drag it onto a key. Choose **Mic on** and pick green, then **Muted** and
pick red. Choosing a tab lets you edit that colour without changing the microphone. The key follows
the actual input, even when you mute it elsewhere.

Other keys offer different pairs, such as **Running** and **Stopped** for a timer, **Playing** and
**Paused** for playback, or **Recording** and **Stopped** for OBS. The key uses **Default** when
the state is unknown or has no colour of its own. **More colours → Use default** clears just the
selected state's colour.

![Choosing a muted colour for a microphone key while the mic is on](docs/images/key-colours.png)

In **Settings → Deck theme**, choose Classic, Aurora, Sunset, Ocean, Forest or Spectrum. The palette
spans the grid, including empty keys. Choose **Sweep** for a diagonal band of light, **Ripple** for
rings from the centre or **Wave** for a rolling wave. Each pass lasts about three seconds and repeats
every 6, 15 or 30 seconds. **Play now** replays the active theme. The deck starts with **Classic**
and **Still**.

- **Give one profile its own theme.** Click the active profile card and choose a palette or animation
  under **Profile theme**. For example, choose **Still** for a work profile while the rest of the deck
  uses **Ripple**. **Use deck theme** brings that profile back to the shared settings.
- **Change every profile.** Changing the deck theme preserves individual profile themes. Choose
  **Apply to all** to clear them, or **Undo** to bring them back.
- **Keep a status colour visible.** A key's own colour takes priority over the theme. **Keep still**
  skips those keys. **Light edges** animates just their edges. To use the theme again, clear any
  state colours and pick the first swatch for the key's default colour.

![A ripple crossing the Studio profile, with the Aurora palette and a six-second interval](docs/images/theme.png)

### Music animation

Choose **Music** under **Animation**, for the deck theme or one profile's, to make the keys move with
the sound your computer plays. Then pick a **Style**:

| Style | What it shows |
|---|---|
| **Bars** | An equaliser with bass on the left and treble on the right. A single segment marks each bar's recent peak |
| **Mirror** | The same bars, growing up and down from the middle |
| **Pads** | Each key glows with its own range of notes, from the lowest at the bottom left to the highest at the top right |
| **Pulse** | A ring spreads from the middle on each beat. It needs music with a clear beat in the bass |
| **Scope** | The sound wave as a glowing line that leaves a fading trail and flares on each beat. It rests in the middle when it is silent |
| **Waterfall** | The last few seconds of sound moving down, with bass on the left and treble on the right |

Every style uses the palette's colours and every row except the bottom one, over a darker
shade of each key's background. Icons and labels are drawn on top. A key with its own colour, or one
being held, stays still. **Play now**, the interval and the choice for keys with their own colours
don't apply.

The **Music** [profile template](#profiles) sets this up with Bars and the Spectrum palette and puts controls in
the bottom row, with **Back** last. Changing the style leaves the keys alone.

| Deck | Bars | Rows of bars | Controls before Back |
|---|---|---|---|
| 6 keys, 3 × 2 | 9 | 1 | Play/pause, next |
| Neo and +, 4 × 2 | 12 | 1 | Previous, play/pause, next |
| 15 keys, 5 × 3 | 15 | 2 | Previous, play/pause, next, speaker mute |
| 32 keys, 8 × 4 | 24 | 3 | The same, then volume down and up |
| + XL, 9 × 4 | 27 | 3 | The same as with 32 keys |

**Mirror** has as many bars. Decks with one row above the controls show simpler pictures: **Pulse** moves out to
both sides and **Waterfall** holds about a second of sound.

Every style adapts to another size of deck, but the controls keep the key positions of the deck you added
them on. After changing to another size, add the template again. The Pedal has no screens, so it shows
no animation and isn't offered the template.

The animation follows whatever plays through the default output, including when you change it. It needs
`pw-record` on the host, from `pipewire-utils` on Fedora or `pipewire-bin` on Debian and Ubuntu.
`just prereqs --plugins` installs it. If it is missing or can't start, the animation rests, the theme form says so and the app tries again every five seconds.

blooddeck listens only while the current profile shows the animation, on the deck or in the open window. It
stops on other profiles and while the keys are off on lock. The sound is never saved.

### Move a deck to another PC

1. In **Settings → Configuration**, choose **Export…** and save the JSON file. Copy it to the new PC.
2. On the new PC, choose **Import…**. Import **replaces** the current profiles, keys, plugins and
   settings. It does not merge decks. You can also pick an existing `config.json`. If your desktop has
   no file dialog, enter the full path to the file.
3. Check the startup profile and **Programs, commands and keystrokes** before choosing
   **Replace**. Only import files you trust. **Undo** brings back the previous deck during this session.

Before replacing anything, blooddeck saves the current `config.json` in a private,
timestamped `backups/before-import-*.json` under the config folder. If the backup fails, the
import stops. Use **Open the config folder** to find these files. You can import one even after
restarting. These local copies refer to the original pictures, which import leaves in place.
Previewing, cancelling or restoring only missing pictures creates no backup.

The preview flags automatic wallpaper changes and scheduled speed tests, including their
shortest interval and largest transfer size. It also says if a theme listens to the computer's sound.
It lists external plugin programs, automatic status checks, and the commands, hotkeys and macros triggered by a
press or multi-action. Typed keys can run commands too, for example in a terminal. It shows which ones can start immediately on this deck, groups identical
checks by profile and shows the effective interval and timeout. Key numbers start at 1 in the
window. Use **Show full command** to see the exact program and arguments as a JSON array, and **Show all steps** for
what a macro types. Only open them where private arguments and text are safe to display. Changing pages hides the arguments again.
Previewing starts none of these programs. Bundled plugins can also use host tools and saved connections.

The file includes all profiles, key positions, actions, looks, colours, themes, plugin settings and deck preferences.
It contains readable text, including commands and any private data you put into key settings. Keep it safe.
The app leaves its separate account files and start-at-login setting on each PC. Pair Hue and sign back
into services on the new PC. Check any commands, paths or devices specific to the old computer.

Export bundles the pictures used by keys from your config folder, including `icons/`. Import restores
them with unique names in `icons/`. Without pictures the export is a plain config. Installed apps,
their icons and external plugin programs need to be installed on the new machine. Copy pictures outside
the config folder or reached through links separately. Settings reports any pictures it skipped.
The limits are 4 MiB of config, 256 pictures of up to 8 MiB each and 32 MiB for the whole JSON file.

## Multi-action keys

A multi-action key runs several actions in order. The **Meeting** key below mutes the microphone,
selects a USB headset, waits half a second, opens the video call app and switches to the Calls profile.

![Four steps on the Meeting key with a 500 ms delay before the video call app opens](docs/images/multi-action.png)

Choose **Multi-action** in the library or under **When pressed** on a display key. Pick existing keys
in order, including keys on other profiles. Each step shows its action, source profile and key number.
**Earlier**, **Later** and **Remove** change the list. Open **Run immediately** to add a wait
before that step, from 100 milliseconds to a minute. The wait starts when the previous action
finishes. The deck stays responsive. In JSON, the third step above is
`{"profile":"Calls","key":2,"delay_ms":500}`. Key numbers start at zero in the file.
Omit `delay_ms` for no wait.

Use **Mute microphone** and a specific headset so a second press keeps the same audio settings.
You can also insert a [Key Light preset](#key-light) before the profile switch.

A step uses the referenced key's current action. It follows a drag or a profile rename. Remove
references before deleting a key or changing it to an unsupported action. Supported steps include
apps and commands, hotkeys, single-run macros, audio device selection, playback controls, volume,
fixed microphone mute and unmute, OBS scene selection and fixed recording actions, Key Light,
Philips Hue controls and monitor actions. A profile switch must be last. **Previous profile** and
**Next profile** move from the active profile, even when the step uses a key on a different profile.
Sequences can't contain other sequences.

Only one sequence runs at a time. A step waits for a plugin reply, up to 20 seconds or two minutes for
a macro. Launching a program counts as starting it, without waiting for it to finish. A failure stops the
remaining steps and identifies the failed step. Earlier actions stay in effect. Changing profile or
reloading the config stops the sequence.

## Plugins

Each plugin runs in its own process and keeps its keys up to date. For example, one clock plugin
can show the time in several cities, each with a different look.

If a plugin exits or can't start, blooddeck tries again after 1, 2, 4, 8, 16 and 32 seconds,
then once a minute. Running for a full minute resets this delay.

Open **Settings → Plugin health** to see each process, its connection to blooddeck, the last
successful key update and problems on visible keys. A process can be connected while its service
still needs an account or host tool. An unchanged reading may produce no new message.
**Retry now** starts a stopped plugin before the next automatic attempt. You can also reconnect a
service, retry failed status checks, retry an internet speed test or refresh weather.

![Fifteen keys showing five clock faces, charts, gauges, rings, a thermometer, a timer, the date and tomorrow's weather](docs/images/looks.png)

Search the **Library** for a plugin or choose **Add more plugins**. **Install** adds a bundled
plugin's name to your [config](#config). Change or clear any keys that use it before choosing
**Remove**. Some plugins also need host tools. Use `just prereqs --plugins` for the Flatpak or
`just prereqs native --plugins` for a native build.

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

### System readings and looks

The editor previews each look with the current reading. Depending on the key, you can choose
Fill, Blood, Blocks, Ring, Gauge, Number, Chart, Bars or Icon. Processor also offers **Cores**,
temperature has **Tube** and Battery has **Cell**.

**Colour of the amount** changes the meter independently of the [key background](#key-colours-and-themes).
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

### Internet speed test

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

### Clocks, timers and counters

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

### Audio and playback

Turn the sound up, down or off, swap between speakers and a headset, mute your microphone, and control your
music without leaving what you are doing.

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

### Desktop controls

Silence notifications, stop the computer from going to sleep, dim the deck in the evening, or lock the screen
as you walk away.

Do not disturb uses GNOME's notification banner setting through `gsettings` or `dunstctl` on other
desktops running Dunst. The setting stays in effect until changed. Keep awake uses `systemd-inhibit`
to block idle and sleep until the next press, leaving the last visible Keep awake key or quitting.

**Deck brightness** sets a fixed level or alternates between **Day** and **Evening**, using the same
setting as the window. The label shows what the next press will set. The [key colour](#key-colours-and-themes)
shows the current level, falling back to **Default** if it matches neither preset.

**Lock screen** uses `busctl`. Its sleep option runs `systemctl suspend`, optionally only on release
after a one-second hold.

### Bing wallpaper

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

### Coding agent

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

Agents ask for permission as usual. Think before adding an argument that turns this off: one accidental press
then starts an agent that asks nothing, with your opening prompt. The import preview shows the full command of
each of these keys.

```json
{ "key": 4, "plugin": "coding-agent",
  "settings": { "agent": "claude", "folder": "~/repos/app", "prompt": "Review my uncommitted changes" } }
```

`start` is `""`, `"continue"` or `"pick"`. `worktree` is `true` or `false`. The other settings are `model`, `args`,
`terminal` (the program, such as `"ghostty"`) and, with `"agent": "custom"`, `command`.

### Command status

Use a trusted, read-only command. It runs automatically with your user permissions while the key
is visible. The plugin splits arguments like [Run a command](#apps-and-commands). Press Enter or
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

### Weather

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

### Monitor

Change your screen's brightness, contrast, volume or input from the deck, instead of hunting for the buttons
behind it.

Works with Dell and other monitors that speak DDC/CI, over the video cable. In a Dell's own menu, DDC/CI must be on.
Choose one display or all detected displays. The editor previews live readings. For a level, **Day and evening**
alternates between two percentages.

If Linux restricts access to the monitor, the editor offers **Allow access**. Linux asks for a
password through `pkexec`. This installs `/etc/udev/rules.d/60-blooddeck-monitor.rules` to let
the active local user access the graphics card's I²C lines. To undo it, remove that file and
restart. The [device rules](#device-access-and-plugin-tools) also include this permission.

If there are no `/dev/i2c-*` devices, load the `i2c-dev` module. The key says **Can't** for
features the monitor doesn't offer. The two USB-C input numbers are Dell's and may differ on
other monitors. Picture-by-picture and the USB switch aren't covered.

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
A sensor key lights up amber when it detects motion or an open contact. You can change both the alert and clear colours.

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

### OBS Studio and Home Assistant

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

### Discord

Mute or deafen yourself in a Discord call. The key follows changes you make in Discord.
You'll need to register a Discord app before signing in.

1. Give a key the Discord plugin and press **Make a Discord app**. On the app's OAuth2 page, add the
   redirect `http://localhost` and copy the client ID. Either turn on Public Client or copy the
   secret too.
2. Paste the client ID and, if needed, the secret into the key editor and save.
3. With Discord running, press the key when it says "Sign in" and approve in Discord.

If you distribute a build, you can register a Public Client and put its ID in `BUILT_IN` in
[`discord.blood`](src/plugins/discord.blood). Never put a secret there. Until Discord approves the
app, its documentation allows only invited testers, up to 50.

The form shows connection and sign-in errors. **Retry** reconnects. **Sign out** forgets the saved
token on this computer and keeps the app registration. Press the key to sign in again.

What you paste and the sign-in are kept in `discord.json` and `discord-token.json` beside
`config.json`, unencrypted but readable only by you. To sign in, `curl` contacts discord.com.
The rest goes through Discord's local socket, including when Discord is a Flatpak. Discord lets
one program at a time control the voice settings and restores them when blooddeck quits.

### Writing one

You can write a plugin in any language. The [plugin guide](docs/writing-plugins.md) walks through
[a die that rolls when pressed](examples/dice.py), explains how to [report live state for key colours](docs/writing-plugins.md#key-colours-and-live-state)
and shows how to bundle a plugin with the app. There's also a [counter written in Blood](examples/counter.blood).

## Decks

blooddeck detects the model when you plug it in. You can unplug and reconnect it while the app
is running. With several decks connected, the app uses the first it finds.

Keys outside the current layout stay in the config. They don't start automatic command checks,
weather requests or other visible-key polling. Running timers keep their place and a multi-action
can still refer to a hidden key. Plugging in a larger deck makes the extra keys available again.

| Stream Deck models | Keys | Layout |
|---|---:|---|
| Pedal | 3 | 3 pedals, no screens |
| Mini, Mini MK.2, Mini Discord Edition, Module 6 | 6 | 3 × 2 |
| Neo, + | 8 | 4 × 2 |
| Original, V2, MK.2, MK.2 Scissor Keys, Module 15, Module 15 Scissor Keys | 15 | 5 × 3 |
| XL, XL V2, Module 32 | 32 | 8 × 4 |
| + XL | 36 | 9 × 4 |

**Only the MK.2 has been tried on real hardware.** The other models follow the
`elgato-streamdeck` crate. If you have one, [say how it works](https://github.com/gcaton/blooddeck/issues/new?template=deck.yml). The [model tests](tests/e2e/test_models.py) simulate the original
Stream Deck, Mini, XL, + and Pedal. Dials, touch strips and the Neo's extra screen aren't supported.

Run `just` for the command menu or `just --list --group deck` for the native command-line tools.
These talk directly to the connected deck. Quit the window app first.

| Command | What it does |
|---|---|
| `just info` | Show the model, device path and firmware |
| `just brightness 60` | Set the hardware brightness to 60% without changing the saved preference |
| `just draw 0` | Draw a drop on the top-left key |
| `just watch 10` | Draw all keys and show presses and releases for ten seconds. The default is 30 seconds |

## Config

Choose **Settings → Open the config folder** to find `config.json`. The app creates an example
on first launch. The Flatpak and native builds keep separate files.

| Build | Default location |
|---|---|
| Flatpak | `~/.var/app/io.github.gcaton.blooddeck/config/blooddeck/config.json` |
| Native | `~/.config/blooddeck/config.json`, or `$XDG_CONFIG_HOME/blooddeck/config.json` if set |

You can [export and import a deck](#move-a-deck-to-another-pc) between builds or computers.
If you edit the file by hand, the running app checks it about once a second. An external edit
clears the undo history. If the file has a mistake, the app explains the problem, keeps the last
working setup and waits for you to fix the file before saving again. At startup, an invalid file
prevents the app from opening. See [When it quits](#when-it-quits) for the error.

When you have an unsaved key edit, the editor brings in changes to other fields from the file.
If the same field changed in both places, choose **Use file** to drop the draft or **Save my edit**
to keep your changes alongside the other updates. A removed key or a different plugin in its
place leaves only **Use file**. You can copy anything you want to keep out of the draft first.

### Example config

This deck opens on **Calls** with a green or red microphone key. **Work** has a clock and a
still Ocean background. The second key switches between the two profiles. The microphone uses
[`wpctl`](#audio-and-playback) on the host.

```json
{
  "startup_profile": "Calls",
  "theme": { "palette": "aurora", "effect": "sweep", "interval": 15, "edges": true },
  "profiles": [
    {
      "name": "Calls",
      "keys": [
        { "key": 0, "plugin": "microphone", "color_on": "#1f6136", "color_off": "#7d1f30" },
        { "key": 1, "label": "Work", "profile": "Work" }
      ]
    },
    {
      "name": "Work",
      "theme": { "palette": "ocean" },
      "keys": [
        { "key": 0, "plugin": "clock", "settings": { "style": "digital", "hours": 24 } },
        { "key": 1, "label": "Calls", "profile": "Calls" }
      ]
    }
  ],
  "plugins": [{ "name": "microphone" }, { "name": "clock" }]
}
```

### Keys and actions

Include at least one profile, with a `name` and a `keys` array. Number keys from 0, left to right,
top to bottom. Each position can appear once per profile. Positions up to 35 are kept even on a
smaller deck. Each key can have a `label`, an `icon`, a background `color` and one press action.

| Field | Example | Does |
|---|---|---|
| `run` | `["xdg-open", "."]` | Starts a program (no shell) |
| `profile` | `"more"` | Opens the named profile |
| `profile_step` | `"next"` or `"previous"` | Moves one profile in order, wrapping at the ends |
| `hotkey` | `"ctrl+shift+t"` | Types a key combination |
| `sequence` | `[{"profile":"Setup","key":1},{"profile":"Setup","key":4}]` | Runs the actions of those keys in order |

For a [plugin](#plugins), put its name in the key's `plugin` field and list it once in the
top-level `plugins` array. Each key can have its own `settings` object. Display keys such as a
clock can also have a press action. Hotkeys need write access to `/dev/uinput` and send key
positions using a US layout.

For `icon`, use a [built-in icon](src/looks/glyphs.blood) such as `blooddeck:mic-off`, an installed
app's icon name such as `firefox`, or a PNG, JPEG, WebP or SVG file. Relative paths start at the
config folder and `~/` starts at your home folder. **More icons** lists pictures in the config
folder and its `icons/` subfolder alongside built-in and app icons.

### Colours and themes in JSON

Use `#rrggbb` for a key's `color`. On a plugin key, `color_on` and `color_off` override it while
the plugin reports that state. An unknown state uses `color`. If that's unset, the profile supplies
the background. A Hue motion or open contact alert defaults to amber. These fields sit alongside
`plugin`. The meter's separate `settings.color` accepts `levels` (automatic), `plain` (match text),
`red`, `orange`, `yellow`, `green`, `teal`, `blue` or `purple`.

The top-level `theme` applies to every profile without its own `theme`. A profile theme is a
complete choice. Missing fields use the defaults below, so `"theme": {}` keeps that profile
on Classic and Still even if the deck theme changes.

| Theme field | Choices | Default |
|---|---|---|
| `palette` | `classic`, `aurora`, `sunset`, `ocean`, `forest`, `spectrum` | `classic` |
| `effect` | `still`, `sweep`, `ripple`, `wave`, [`music`](#music-animation) | `still` |
| `style` | How `music` looks: `bars`, `mirror`, `pads`, `pulse`, `scope` or `waterfall`. Versions before styles refuse a config with this field, so the app leaves it out for bars | `bars` |
| `interval` | `6`, `15` or `30` seconds between starts. Not used by `music` | `15` |
| `edges` | `true` lights the edges of keys with their own colours during an animation. Not used by `music` | `false` |

### Deck preferences

- `brightness` sets a level from 0 to 100. Omit it to keep the deck's current brightness until the first wake.
- `dim_after_minutes` sets the idle delay from 1 to 1440 minutes. Zero or omission disables it.
  `"off_when_locked": true` independently enables [blanking on lock](#settings-and-the-tray).
- `startup_profile` names the profile to open at launch and after importing a deck. It follows
  a rename. Use `"resume_last_profile": true` with no named startup profile for **Last used**.
  Omitting both or deleting the chosen profile restores the first profile as the default.
- `"quit_on_close": true` makes closing the window quit even with a tray icon.

The [window](#the-window) writes the file in a standard layout. It rejects unknown fields in the
config, profiles and keys so a misspelt field won't be lost on the next save.

## Limits

- Plugin messages have a 64 KiB limit per line. Bundled plugins accept large profiles in parts.
  If an individual key is too large, or an external plugin can't accept a split list, the app
  stops sending presses to that plugin on this profile. Shorten its settings or split the keys
  between profiles.
- On Wayland, the Flatpak uses XWayland, as does the native app on GNOME when XWayland is
  available. The window can look soft with fractional display scaling.
- Labels use Sofia Sans. Characters missing from that font appear as boxes.
- SVG icons that rely on radial gradients, masks or filters can draw incompletely. Use a PNG
  for those. A changed picture file shows after the next config change.

## When it quits

If the window disappears, try opening blooddeck again. A normal launch asks the running
copy to show its window. A second `--hidden` launch leaves it alone. If an older build
reports `blooddeck is already running`, choose **Show window** or **Quit** in the tray.

The app writes startup errors and its reason for quitting to the terminal. If it started at
login, look for those messages with `journalctl --user | grep blooddeck`. If it reports a
`config.json` error, fix the [file for that build](#config) and start the app again.

## Tests

Use the [native build prerequisites](#native-build). Build test binaries outside the checkout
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
| [`docs/`](docs/) | Plugin guide and screenshots |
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
