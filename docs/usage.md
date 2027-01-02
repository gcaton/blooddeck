# Using blooddeck

[Installation](../README.md#getting-started) · [Profiles](#profiles) · [Multi-action keys](#multi-action-keys) ·
[Themes](#key-colours-and-themes) · [Music](#music-animation) · [Settings](#settings-and-the-tray) ·
[Command-line tools](#command-line-tools) · [Limits](#limits)

## The window

The deck is on the left, with your profiles below it and the **Library** on the right.
You can start without a deck plugged in. The window starts with a 15-key MK.2 layout and
adjusts to your model when you plug it in. **Click a key in the window to edit it. Press the
physical key to run it.**

You can unplug and reconnect a [deck](../README.md#decks) while blooddeck is running.
Keys outside the current layout stay in the config. They don't start automatic command checks,
weather requests or other visible-key polling. Running timers keep their place and a multi-action
can still refer to a hidden key. Plugging in a larger deck makes the extra keys available again.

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

![Editing a Processor key with ten previews of the current reading](images/edit-key.png)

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

## Profiles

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

### Profile templates

With no key selected and the library search empty, open **Library → Profile templates** to preview
a layout for the current deck.

| Template | Keys on a 15-key deck |
| --- | --- |
| **Meeting** | Separate microphone mute and unmute, volume controls, output switching, clock, 30-minute timer and stopwatch |
| **Streaming** | Start and stop recording in OBS, stream status, microphone controls, stopwatch, clock, CPU, memory and network |
| **System Monitor** | CPU, memory, download and upload, disk usage, processor temperature, GPU, fan and clock |
| **Productivity** | 25-minute focus timer with 5-minute breaks, stopwatch, task counter, clock, date, Do not disturb and playback |
| **Music** | The [Music animation](#music-animation), with previous, play/pause, next and speaker mute in the bottom row |

Smaller layouts keep the first controls that fit, except for Music, which has its own set for
[each size of deck](#music-animation). The last key is always **Back** to the profile
you started from. Adding the profile opens it and enables its bundled plugins. It keeps existing
profiles and the startup setting. A name already in use gets a number, such as **Meeting 2**.
Edit the keys as usual, or use **Undo** to take back the whole addition in one go.

[Audio controls](plugins.md#audio-and-playback) use `wpctl`. Streaming uses your saved
[OBS connection](plugins.md#obs-studio-and-home-assistant), which you can set up on any OBS key.
Opening the profile doesn't start recording or streaming. Sensor availability varies by computer.
If an external plugin replaces a required bundled one, the preview explains the conflict.

![Previewing the Meeting template and its Back key on a 15-key deck](images/templates.png)

### Moving keys

Drag one key onto another to swap them. To move a key to a different profile, hold it over the
profile card until it opens, then drop it where you want it. You can also drop it straight onto
the card to use the same position if free, or the first empty key. The arrows beside the cards
work during a drag, including when dragging from the library.

![The Files key being dragged from the Home profile onto an empty key in the Calls profile](images/drag.png)

## Multi-action keys

A multi-action key runs several actions in order. The **Meeting** key below mutes the microphone,
selects a USB headset, waits half a second, opens the video call app and switches to the Calls profile.

![Four steps on the Meeting key with a 500 ms delay before the video call app opens](images/multi-action.png)

Choose **Multi-action** in the library or under **When pressed** on a display key. Pick existing keys
in order, including keys on other profiles. Each step shows its action, source profile and key number.
**Earlier**, **Later** and **Remove** change the list. Open **Run immediately** to add a wait
before that step, from 100 milliseconds to a minute. The wait starts when the previous action
finishes. The deck stays responsive. In [`config.json`](config.md#keys-and-actions), the third step above is
`{"profile":"Calls","key":2,"delay_ms":500}`. Key numbers start at zero in the file.
Omit `delay_ms` for no wait.

Use **Mute microphone** and a specific headset so a second press keeps the same audio settings.
You can also insert a [Key Light preset](plugins.md#key-light) before the profile switch.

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

## Key colours and themes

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

![Choosing a muted colour for a microphone key while the mic is on](images/key-colours.png)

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

![A ripple crossing the Studio profile, with the Aurora palette and a six-second interval](images/theme.png)

## Music animation

In **Library → Profile templates**, select **Music**, then **Add Music**. This creates a profile
with the Spectrum palette and [playback controls](plugins.md#audio-and-playback) on the bottom row.
To use the animation on an existing profile, click its active card and choose **Music** under
**Animation**. The same option is available in **Settings → Deck theme**.

![The Music profile with Spectrum and Music selected in the profile editor](images/music-eq.png)

### Music styles

With **Music** chosen, pick a **Style** below it. Changing the style leaves the keys alone.

| Style | What it shows |
|---|---|
| **Bars** | An equaliser with bass on the left and treble on the right. A single segment marks each bar's recent peak |
| **Mirror** | The same bars, growing up and down from the middle |
| **Pads** | Each key glows with its own range of notes, from the lowest at the bottom left to the highest at the top right |
| **Pulse** | A ring spreads from the middle on each beat. It needs music with a clear beat in the bass |
| **Scope** | The sound wave as a glowing line that leaves a fading trail and flares on each beat. It rests in the middle when it's silent |
| **Waterfall** | The last few seconds of sound moving down, with bass on the left and treble on the right |

Every style uses the palette's colours and every row except the bottom one. Icons and labels appear over it. The `+` marks on empty keys appear only in
the window. A key with its own colour, or one being held, stays still. **Play now**, the interval
and the choice for keys with their own colours don't apply.

The [template](#profile-templates) starts with Bars and reserves the last key for **Back**.

| Deck | Bars | Rows of bars | Controls before Back |
|---|---|---|---|
| 6 keys, 3 × 2 | 9 | 1 | Play/pause, next |
| Neo and +, 4 × 2 | 12 | 1 | Previous, play/pause, next |
| 15 keys, 5 × 3 | 15 | 2 | Previous, play/pause, next, speaker mute |
| 32 keys, 8 × 4 | 24 | 3 | The same, then volume down and up |
| + XL, 9 × 4 | 27 | 3 | The same as with 32 keys |

**Mirror** has as many bars. Decks with one row above the controls show simpler pictures: **Pulse** moves
out to both sides and **Waterfall** holds about a second of sound.

Every style adapts to another size of deck, but the controls keep the key positions of the deck you added
them on. After changing to another size, add the template again. The Pedal has no screens, so it shows
no animation and isn't offered the template.

The animation follows whatever plays through the default output, including when you change it. It needs
`pw-record` on the host, from `pipewire-utils` on Fedora or `pipewire-bin` on Debian and Ubuntu.
From a checkout, use `just prereqs --plugins` or `just prereqs native --plugins` to install it.
If it's missing or can't start, the animation rests. The theme form shows the error and the app
tries again every five seconds.

blooddeck listens only while the current profile shows the animation, on the deck or in the open window. It
stops on other profiles and while the keys are off on lock. The sound is never saved.

## Settings and the tray

Open **Settings** from the window or tray to check the connected model and firmware, adjust brightness,
choose a startup profile, open the [config folder](config.md) or check the app version. You can also
[export and import a deck](config.md#move-a-deck-to-another-pc) and check [plugin health](plugins.md#plugin-health).
**Credits and licences** opens the [third-party notices](../THIRD-PARTY-NOTICES.md).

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

## Command-line tools

Run `just` for the command menu or `just --list --group deck` for the native command-line tools.
These talk directly to the connected deck. Quit the window app first.

| Command | What it does |
|---|---|
| `just info` | Show the model, device path and firmware |
| `just brightness 60` | Set the hardware brightness to 60% without changing the saved preference |
| `just draw 0` | Draw a drop on the top-left key |
| `just watch 10` | Draw all keys and show presses and releases for ten seconds. The default is 30 seconds |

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
`config.json` error, fix the [file for that build](config.md) and start the app again.
