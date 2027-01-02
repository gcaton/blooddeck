# Configuration

Choose **Settings → Open the config folder** to find `config.json`. The app creates an example
on first launch. The Flatpak and native builds keep separate files.

| Build | Default location |
|---|---|
| Flatpak | `~/.var/app/io.github.gcaton.blooddeck/config/blooddeck/config.json` |
| Native | `~/.config/blooddeck/config.json`, or `$XDG_CONFIG_HOME/blooddeck/config.json` if set |

You can [export and import a deck](#move-a-deck-to-another-pc) between builds or computers.

## Editing the file

If you edit the file by hand, the running app checks it about once a second. An external edit
clears the undo history. If the file has a mistake, the app explains the problem, keeps the last
working setup and waits for you to fix the file before saving again. At startup, an invalid file
prevents the app from opening. See [When it quits](usage.md#when-it-quits) for the error.

When you have an unsaved key edit, the editor brings in changes to other fields from the file.
If the same field changed in both places, choose **Use file** to drop the draft or **Save my edit**
to keep your changes alongside the other updates. A removed key or a different plugin in its
place leaves only **Use file**. You can copy anything you want to keep out of the draft first.

## Example config

This deck opens on **Calls** with a green or red microphone key. **Work** has a clock and a
still Ocean background. The second key switches between the two profiles. The microphone uses
[`wpctl`](plugins.md#audio-and-playback) on the host.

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

## Keys and actions

Include at least one profile, with a `name` and a `keys` array. Number keys from 0, left to right,
top to bottom. Each position can appear once per profile. Positions up to 35 are kept even on a
smaller deck. Each key can have a `label`, an `icon`, a background `color` and one press action.

| Field | Example | Does |
|---|---|---|
| `run` | `["xdg-open", "."]` | Starts a program (no shell) |
| `profile` | `"more"` | Opens the named profile |
| `profile_step` | `"next"` or `"previous"` | Moves one profile in order, wrapping at the ends |
| `hotkey` | `"ctrl+shift+t"` | Types a key combination |
| `sequence` | `[{"profile":"Setup","key":1},{"profile":"Setup","key":4}]` | Runs the actions of those keys in order as a [multi-action](usage.md#multi-action-keys) |

For a [plugin](plugins.md#plugin-catalogue), put its name in the key's `plugin` field and list it once in the
top-level `plugins` array. Each key can have its own `settings` object. Display keys such as a
clock can also have a press action. Hotkeys need write access to `/dev/uinput` and send key
positions using a US layout.

For `icon`, use a [built-in icon](../src/looks/glyphs.blood) such as `blooddeck:mic-off`, an installed
app's icon name such as `firefox`, or a PNG, JPEG, WebP or SVG file. Relative paths start at the
config folder and `~/` starts at your home folder. **More icons** lists pictures in the config
folder and its `icons/` subfolder alongside built-in and app icons.

## Colours and themes in JSON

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
| `effect` | `still`, `sweep`, `ripple`, `wave`, [`music`](usage.md#music-animation) | `still` |
| `style` | How `music` looks: `bars`, `mirror`, `pads`, `pulse`, `scope` or `waterfall`. Versions before styles refuse a config with this field, so the app leaves it out for bars | `bars` |
| `interval` | `6`, `15` or `30` seconds between starts. Not used by `music` | `15` |
| `edges` | `true` lights the edges of keys with their own colours during an animation. Not used by `music` | `false` |

## Deck preferences

- `brightness` sets a level from 0 to 100. Omit it to keep the deck's current brightness until the first wake.
- `dim_after_minutes` sets the idle delay from 1 to 1440 minutes. Zero or omission disables it.
  `"off_when_locked": true` independently enables [blanking on lock](usage.md#settings-and-the-tray).
- `startup_profile` names the profile to open at launch and after importing a deck. It follows
  a rename. Use `"resume_last_profile": true` with no named startup profile for **Last used**.
  Omitting both or deleting the chosen profile restores the first profile as the default.
- `"quit_on_close": true` makes closing the window quit even with a tray icon.

The [window](usage.md#the-window) writes the file in a standard layout. It rejects unknown fields in the
config, profiles and keys so a misspelt field won't be lost on the next save.

## Move a deck to another PC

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

### Import preview

The preview flags automatic wallpaper changes and scheduled speed tests, including their
shortest interval and largest transfer size. It also says if a theme listens to the computer's sound.

It lists external plugin programs, automatic status checks, and the commands, hotkeys and macros
triggered by a press or multi-action. Typed keys can run commands too, for example in a terminal.
The preview shows which programs can start immediately on this deck, groups identical checks by
profile and shows the effective interval and timeout. Key numbers start at 1 in the window.

Use **Show full command** to see the exact program and arguments as a JSON array, and **Show all steps**
for what a macro types. Only open them where private arguments and text are safe to display.
Changing pages hides the arguments again.
Previewing starts none of these programs. Bundled plugins can also use host tools and saved connections.

### What the export includes

The file includes all profiles, key positions, actions, looks, colours, themes, plugin settings and deck preferences.
It contains readable text, including commands and any private data you put into key settings. Keep it safe.
The app leaves its separate account files and start-at-login setting on each PC. Pair Hue and sign back
into services on the new PC. Check any commands, paths or devices specific to the old computer.

Export bundles the pictures used by keys from your config folder, including `icons/`. Import restores
them with unique names in `icons/`. Without pictures the export is a plain config. Installed apps,
their icons and external plugin programs need to be installed on the new machine. Copy pictures outside
the config folder or reached through links separately. Settings reports any pictures it skipped.
The limits are 4 MiB of config, 256 pictures of up to 8 MiB each and 32 MiB for the whole JSON file.
