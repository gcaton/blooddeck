# Writing a plugin

A plugin is a program that the app starts and talks to over a Unix socket, in JSON, one object per line.
You can write it in any language. [The Python example](../examples/dice.py) rolls a die when you
press its key. There's also a [counter written in Blood](../examples/counter.blood).

## Your own, step by step

1. **Connect.** The socket's path is in the environment variable `BLOODDECK_SOCKET`.

   ```python
   import json, os, socket

   host = socket.socket(socket.AF_UNIX)
   host.connect(os.environ["BLOODDECK_SOCKET"])

   def send(**message):
       host.sendall(json.dumps(message).encode() + b"\n")
   ```

2. **Say who you are**, before anything else, with the name you will use in the config.

   ```python
   send(event="hello", name="dice")
   ```

3. **Read messages until the connection closes**, then exit. `appear` tells which keys are yours now, and
   `key_down` that one was pressed.

   ```python
   for line in host.makefile("r"):
       message = json.loads(line)
       if message["event"] == "appear":
           for key in message.get("keys", []):
               send(event="set_label", key=key["key"], label="Roll")
       elif message["event"] == "key_down":
           send(event="set_label", key=message["key"], label="6")
   ```

4. **List it in [your build's config.json](config.md)** and give it a key. `run` is the program and
   its arguments, without a shell. Custom plugins run on the host even with the Flatpak, so use host paths.
   The app picks this up within about a second.

   ```json
   "plugins": [{ "name": "dice", "run": ["python3", "/home/you/blooddeck/examples/dice.py"] }]
   ```
   ```json
   { "key": 2, "plugin": "dice", "settings": { "sides": 6 } }
   ```

   You can also put it on a key from **Your plugins** in the library. The editor accepts a JSON object in **Settings**.
   Press Enter to save. The plugin receives the same object on the next `appear`.

5. **Draw**, if a label isn't enough. Send an SVG as the icon and it fills the whole key:

   ```python
   send(event="set_icon", key=2, icon="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 72 72'>"
                                      "<circle cx='36' cy='36' r='30' fill='currentColor'/></svg>")
   ```

   Text, clip paths, masks and filters don't work in it. Draw letters as paths, or use the label with an icon.

6. **Look for mistakes.** What the plugin prints to its error output shows up with the app's: in the terminal, or
   `journalctl --user | grep blooddeck`. Start the app from a terminal while you work on it.

## Messages

Plugins always start with `hello`. The launcher also uses this socket for a single
`show_window` request before registration. That request ends the connection and is
reserved for the launcher.

Declare each plugin name once in the configuration. A blank or duplicate name is a config
error, and so is one starting with `visual:`, which is kept for the app. Put as many keys as you need under the same plugin name.

| From the plugin | Meaning |
|---|---|
| `{"event":"hello","name":"counter"}` | Must come first; the name from the config |
| `{"event":"set_label","key":2,"label":"5"}` | Change a key's label |
| `{"event":"set_reading","key":2,"reading":{"name":"Mic","value":"Muted","percent":0,"on":false}}` | Report the state used for the key's on/off colours |
| `{"event":"set_settings","key":2,"settings":{"step":6}}` | Replace a key's settings in the config; `{}` removes them |
| `{"event":"set_icon","key":2,"icon":"/tmp/a.png"}` | Change a key's icon, a file or app name as in the config; the file is read again each time, `""` brings back the config's icon |
| `{"event":"set_icon","key":2,"icon":"<svg …>"}` | Fill the whole key with an SVG, which also hides the label; `currentColor` becomes white or black to suit the key's colour. A line can be up to 64 KiB |

| From the app | Meaning |
|---|---|
| `{"event":"appear","keys":[{"key":2,"settings":{"step":5},"label":"Mine"}]}` | The plugin's keys on the deck now, with the user's own label if there is one; sent at the start, on a profile switch and when the config changes |
| `{"event":"key_down","key":2}`, `{"event":"key_up","key":2}` | A key was pressed or released |

An `appear` replaces the whole visible list. When there are no visible keys it includes `"keys":[]`.
The list includes only keys that fit the current deck layout. Connecting a different model sends
a new list to affected plugins. Keys outside the layout keep their IDs in `active`.
Accept a missing list too for compatibility with older hosts. A new connection receives its own
initial list. An unrelated plugin connecting doesn't cause another `appear`. Only a connection
that received `key_down` gets the matching release. If its view changes during a hold, the default
protocol sends `key_up` before the new list. The physical release won't go to the replacement key.
All presses and releases in the same deck report use the original view, including when a
multi-action reaches a profile switch while that report is being processed.
The host handles both named switches (`profile`) and relative ones (`profile_step` set to `"next"`
or `"previous"`). A display plugin can have either press action. The plugin keeps control of its
display. The host supplies the direction arrow and profile count only on standalone navigation keys.
An edit to another key can repeat the same view. Command Status cancels an in-flight check
on input, keeps the last result and immediately retries it if the new view still needs it.

Each line in either direction can contain up to 65,536 bytes of JSON before the newline.
Add `"parts":true` to `hello` to accept larger views. The host still sends a single `appear`
when it fits. Otherwise it sends one `appear_part` per key, each with a one-element `keys`
array. The next `appear` has an empty array and carries the usual `active` list and any
plugin-wide settings. Apply the collected keys together at that point. The Blood example
uses `Peer.from_host` to do this. If the stream breaks, stop playback, release held inputs
and exit. Never keep acting on the previous view.

If the view needs parts and the plugin did not opt in, or a single part cannot fit, the
app reports the problem and sends an empty view. Presses resume on the next usable view.

Under an icon, a label can have two or three lines. Separate them with `\n` in JSON, as in
`"label":"Down 40 MB/s\nUp 153 kB/s"`. All lines shrink together to fit the longest one.
An SVG that fills the key still hides the label.
The editor takes an app's icon only for a dedicated launcher. If a plugin key also opens an app
when pressed, the plugin keeps control of its display.

A key's `settings` in the config can be any JSON object. For example, a counter might use this key.

```json
{ "key": 2, "plugin": "counter", "settings": { "step": 5 } }
```

A plugin can save settings too. The app writes them to `config.json` within about a second, in the
standard layout, and never over an edit it hasn't read or can't use. It sends no `appear` for them.
If someone edits the file while a key form is open, the form merges independent changes.
For an external plugin, the raw settings JSON counts as one field. Replacing its executable
invalidates a pending draft even if the plugin name is unchanged.

**Settings → Export** includes the plugin's `run` command and key settings in readable JSON.
Keep secrets in separate files like the bundled service plugins. Those files, external programs
and running plugin state stay on the original PC. Imported keys receive fresh context IDs, even
when the same plugin already had a key in the same position. Handle missing local accounts and
devices gracefully so the user can reconnect them.

### Keeping state across profiles

A key number identifies a position on the current profile. For a timer, a delayed reply or an action
that runs while held, opt into stable identities. The following messages show a timer moving from
key 2 to key 7, with an intervening profile on which neither timer is visible.

```json
{"event":"hello","name":"my-timer","contexts":true}
{"event":"appear","keys":[{"key":2,"context":19,"settings":{}}],"active":[19,22]}
{"event":"key_down","key":2}
{"event":"key_cancel","key":2}
{"event":"appear","keys":[],"active":[19,22]}
{"event":"appear","keys":[{"key":7,"context":19,"settings":{}}],"active":[19,22]}
```

- Read the current `context` from `appear.keys`. It belongs to that action for this host session.
  Use the visible mapping when a press starts. Save the ID with any slow work.
- Echo the ID in `set_settings`, `set_label`, `set_icon` and `set_reading`. A delayed settings reply
  such as `{"event":"set_settings","key":2,"context":19,"settings":{"seconds":40}}` follows
  the moved action. A visual reply for the wrong position or profile is ignored. Replies without
  an ID still refer to the current position. The Blood counter example uses `addressed` for this.
- `active` lists all configured IDs for this plugin, including hidden ones. An absent `active` means
  none on a host supporting contexts. Drop state for removed IDs. Never put these IDs in the config.
- End a hold on `key_cancel` or disconnect without taking an ordinary release action. For example,
  mute the input that was opened on press, even if the default input has changed. A cancelled hold
  mustn't run a reset or sleep action. The app sends `key_cancel` only to clients opting in.
  Turning keys off on screen lock also cancels holds. While locked, the host ignores physical
  presses and keeps the latest plugin updates ready to draw on unlock. Idle dimming leaves the
  key mapping and presses intact.

### Lifetime and trust

A plugin that exits or fails to launch is tried again after 1 second, then 2, 4 and so on up to
60 seconds. The delay resets after the plugin runs for at least a minute.
Bad JSON, or not reading its messages, ends the connection and restarts the plugin. Removing
it from the config, or quitting the app, stops it and everything it started.

Closing the window to the tray keeps the plugin session running. On quit the host clears the
physical keys itself. Treat a disconnect as the end of any holds, even without a final `key_cancel`.

**Settings → Plugin health** tracks the connection separately from successful key updates.
Add an optional short `problem` string to `set_reading` or a standalone `set_label` to report a
failure, for example `{"event":"set_label","key":2,"label":"Offline","problem":"No server reply."}`.
A successful update on the same key clears it. If a key sends readings, put the diagnosis on
the reading. A decorative label does not clear a failed reading. Keep private data out of diagnostics.
The host can retry a stopped process early. It never resends a press to do so.

Import preview lists every external plugin's `run` program, even if no key uses it.
It shows the arguments on request. A custom program named `command-status` is listed as
an external plugin. The preview only interprets checks for the bundled implementation.
It lists the command of each bundled coding agent key as run on a press.
It also reports automatic Bing wallpaper changes and the shortest automatic interval
and largest scheduled payload for bundled speed tests.
Confirmation replaces the installed plugin list and key settings. The host first saves
the exact previous config in `backups/`. Keep machine-local state such as the last active profile,
downloaded wallpapers and credentials separate from settings that travel with a deck.

The host checks that key updates belong to the named plugin. Any program of yours can connect under
any name. Only install trusted plugins and configs. Plugins run with your full user rights, and a
plugin named like a bundled one replaces it. Keep credentials outside `config.json` and the socket.
The service plugins use user-only files that keep the trusted destination with the credential.

### Key colours and live state

For a toggle, send a `set_reading` when the key appears and whenever its actual state changes, including changes
made outside blooddeck. Include `name`, `value` and `percent` (use 0 if there is no amount). The optional boolean
`on` is independent of the label, icon and amount. For a microphone, `true` means the mic is on and `false` means
muted. If the state becomes unknown, send a new reading without `on`. Echo `context` when using contexts.

The host chooses the background from the key's `color_on` or `color_off`, then `color`, then the profile or
deck theme. These are key fields outside `settings`. Leave the SVG background transparent and use
`currentColor` for ink that should follow the background. To choose a different pair, use the exact form
`light-dark(#2b5876,#8fc1e3)` in a stroke or fill. The first colour is for light keys and the second for
dark keys. Sending the reading before a new icon lets the host draw it with the right ink straight away.
A state change alone also updates existing artwork.
The host runs surface animations itself. A plugin doesn't need a frame timer or any theme messages.

### Messages used by bundled plugins

- The microphone sends `mute_pending` if it cannot confirm that the original input is muted after
  Hold to Talk. It checks the node's identity before each attempt and reads back the mute state
  after a successful write. The host keeps a warning across profile changes until `mute_restored`
  confirms recovery.
  Track outstanding mutes independently of the visible keys and verify the original input before retrying.
  Only `press: "mute"` and `press: "unmute"` support `invoke`. Resolve the input once and
  confirm the resulting mute flag on that input before replying with success.
- `set_devices` replaces the list of discovered choices for this plugin. Give each device a stable
  `id` and a display `title`. One list can populate several pickers such as two audio outputs.
  To update just one of several different pickers, include the setting's `name`, as Hue does
  with `light`, `grouped_light`, `scene` and `sensor`. A picker can only use its own plugin's lists.
  Hue devices can include a `supports` list naming their actions or readings. For example, a
  plug offers `["toggle","on","off"]`. Discovery changes the editor choices without rewriting
  the saved action or the target ID.
- Weather uses `{"event":"search_places","key":2,"ticket":17,"label":"Brisbane"}` only
  when the user submits a query. The plugin URL-encodes the query for Open-Meteo and
  replies with `places`, the same `ticket` and `key`, and up to six `devices`. Each `id` is
  a validated, rounded latitude and longitude pair. The `title` includes the region and
  country. An empty list can include a `problem`. The editor drops stale replies and saves
  `location` and `place` only on selection. Forecasts are cached by coordinates. The
  `metric` values `temperature`, `feels`, `condition`, `humidity`, `wind`, `gusts`, `chance`,
  `precipitation` and `uv` all come from the same response for `shows` set to `""` (now),
  `today` or `tomorrow`. The editor credits [GeoNames](https://www.geonames.org/) for locations and
  [Open-Meteo](https://open-meteo.com/) for forecasts. See `src/plugins/places.blood` and `src/plugins/weather.blood`.
- `set_reading` supplies preview data to the editor. For example,
  `{"event":"set_reading","key":2,"context":19,"reading":{"name":"Desk","value":"40%","percent":40}}`.
  Optional `detail` holds status text. Network uses it to explain the current scale,
  Internet speed test for the server, payload, time, latency and both speeds, and Bing wallpaper
  for the actual resolution and photo credits.
  For a single direction, `accent` selects the automatic meter colour. A user's colour choice
  takes precedence. When showing both directions, `rates` contains download followed by upload. Each has an `amount`,
  a `unit` such as `kB` and a `history` of percentages on the shared scale, newest last.
  The fields of `Reading` are in `src/looks/meters.blood`.
- `set_frame` carries the numbers a [full-profile visual](#adding-a-full-profile-visual) draws, for example
  `{"event":"set_frame","values":[40,75,10,52,80,31]}`. Each is a whole number from 0 to 100 whose meaning is up
  to the visual. The app ignores a frame with the wrong count for the deck and style, or from anything but the current visual's
  helper. An optional `problem` appears in the theme form until a frame comes without one.
  The helper has no keys. Its `appear` has the deck's size and the theme's `style` in `settings`, such as
  `{"columns":5,"rows":3,"style":"bars"}`, while its frames can be seen, and no `settings` when it should stop. The app may send the same view again, and then
  keeps the last frame. It forgets it when `settings` change or go away, and when the helper disconnects. The helper can't
  tell which happened, so after every `appear` with `settings`, send one full frame even if nothing changed. After that, send only changes.
- Multi-action keys use `invoke` and `complete` internally. A step can refer to a hidden key.
  The host handles an optional `delay_ms` of up to 60000 before sending the request. A delay
  between steps starts after the previous completion and does not consume the next reply timeout.
  Use the supplied `settings` instead of looking up the visible key at that position. Send
  `{"event":"complete","ticket":17}` after finishing ticket 17, or include a non-empty `label` with
  the failure reason. The host accepts only the pending ticket from the selected connection.
  On a macro or OBS timeout or when blanking the keys on lock, the host sends `cancel` with
  the outstanding ticket. Stop outstanding work and release any held inputs.
  The bundled macro plugin also receives `cancel` without a ticket when the deck is unplugged or
  blanked on lock. This stops playback started directly by a key, including repeats waiting for a
  second press. A multi-action step still needs its own ticket to cancel it.
  OBS supports `scene` with a selected scene, `start-recording`
  and `stop-recording`. It checks current state, sends at most one change and matches the request ID
  on the confirmation. A lost connection drops the action, even if OBS reconnects.
  Only bundled actions explicitly allowed by `Config.can_use` can be steps.
- The service editor sends `retry` to reconnect and `sign_out` to forget a local pairing or token.
  For Hue, `pair` carries an optional local IPv4 address in `label`. The plugin pairs after a
  physical button press and sends only the paired address in `reading.bridge`. Keep the application
  key out of the plugin protocol, process arguments and deck configuration.
  The built-in Desktop controls plugin receives the configured brightness in `appear.settings`.
  Only the host changes deck brightness. Temporary idle or lock levels never enter `appear`.
- Internet speed test (`speed-test`) runs one test for all visible keys. Recompute the shortest
  positive `minutes` interval on `appear`. Use that key's `size` (`quick` for 10 MB down
  and 2 MB up, or `extended` for four 25 MB downloads and one 25 MB upload). A `key_down` tests early
  with the pressed key's size. On `retry`, reuse the failed size if a visible key still
  offers it. The latency request has no body. Validate each transfer's byte count and
  duration. Divide the total download bytes by the sum of all download times. If a
  request fails, report its stage and any HTTP error in `problem` and `reading.detail`
  and leave the history unchanged. Keep only
  the three-letter data centre code from the first download's `CF-Ray` header when available.
  See `src/plugins/speedtest.blood` for watching the socket while exchanging data with
  a child process, including cancelling a test when the keys disappear.
- Coding agent (`coding-agent`) opens a terminal that outlives the plugin. `src/plugins/agents.blood` lists each
  agent's options and builds the host scripts. To add an agent, check its real flags and add it to `all` there.
  A session keeps its state in `$XDG_RUNTIME_DIR/blooddeck-agents/ID.PID`, where `ID` is a hash of the agent,
  folder and custom command. The file holds `running`, `working`, `needs` or `done`, and goes when the session ends.
  `BLOODDECK_AGENT_STATE` has its path in the session, so another agent's hooks can write to it as well.
  The plugin sends `set_devices` with `name` set to `agent` or `terminal`. A device whose `id` is already one of the
  option's picks changes that pick's title.
- Bing wallpaper (`bing-wallpaper`) defaults to manual use. When a schedule is enabled,
  the host sends `appear.settings` even with no visible keys. The first scheduled key in
  profile and key order supplies a normalised `region`, `schedule` (`rotate` or `daily`)
  and a positive `minutes` interval or optional local `after` value such as `"07:30"`.
  Removing these settings stops the timer. Repeated views preserve progress. A rotation
  uses the same cycle as a press. A daily change fetches a fresh archive and selects its
  newest wallpaper, once per local date. Keep the last success in the local cache so a
  restart neither repeats the daily change nor resets the interval.
  A `key_down` advances the cycle for the key's `region` (empty for automatic, or `custom`
  with a `market` code). The plugin checks the physical display modes, tries UHD for
  displays above Full HD and reports the actual JPEG dimensions in `reading.detail`.
  It sends an absolute path to a separate 192 × 108 JPEG with `set_icon`. The host
  draws these bundled previews across the key above the label. Ordinary file icons keep
  their square layout. See `src/plugins/rotation.blood`, `src/plugins/displays.blood`
  and `src/plugins/wallpaper.blood`.

## Adding one to the app

Bundled plugins are part of the app's program, show in the library, and have options in the form.

Profile templates in `src/app/templates.blood` use ordinary library entries. A template key names
a bundled plugin by its matching library ID and can supply a settings preset. Put the most useful
controls first. The preview and the saved profile reserve the last key for Back and omit controls
that don't fit. An external replacement for a required plugin blocks that template.

1. **`src/plugins/catalog.blood`**: add an `Entry` to `all` with its name, what it does, `options`, and `presses: true` if it
   does something when pressed. Otherwise the user can say what a press does. Add an `Item` to `listed` for the library, with its title,
   group, usual label and settings to start with, and `extra: true` if it has to be installed first. The form draws the options by itself:
   - `setting("unit", "Unit", [pick("\"\"", "Celsius"), pick("\"f\"", "Fahrenheit")])` is a choice. The first is
     the usual one. A pick's value is JSON.
   - `Setting { name: "step", caption: "Step", start: 1 }` is a number to type.
   - `Setting { name: "host", caption: "Host name", words: true }` is a text field.
   - `looks([...])` adds the looks for an amount and a foreground colour palette. `example` has the amount to show before there is one.
   - For a switch, name the two states in `Editor.states` in `src/forms/editor.blood` for the actions that have them.
     Set `Reading.on` or use `blooddeck.meters.switch(name, value, on)` if there is no amount.
   - `sensor("Fan", [...], "fans")` adds what the computer has. To add another kind, extend `SOURCES` and `look_around`.
   - For devices that take time to find, set the option's `source` to the bundled plugin's name and include at least
     one initial pick. Send `{"event":"set_devices","devices":[{"id":"lamp.local","title":"Desk"}]}` to replace
     the discovered choices. The form keeps the selected ID and anything being typed. A reading's optional
     `detail` appears beneath the picker. See `keylight.blood` and `bundled.blood`.
2. **Use an icon from `LIST` in `src/looks/glyphs.blood`** for the item's `icon`. The library loads just those
   names. To add an icon, give it a name in `LIST` and draw its shapes in lines on a 24 by 24 grid.
3. **What it does:**
   - Shows an amount: add it to `measures` and `Meter.update` in `src/plugins/measuring.blood`. Its method ends with
     `m.put(name, value, label, amount, full)`, or `m.miss(name, why)`. All looks then work.
   - Anything else: `Plugin.face` in `src/plugins/bundled.blood` gives what a key shows, `Plugin.press` and `Plugin.release` what
     a press does, `Plugin.wait` how soon to look again.
   - For a loop of its own, like `macros` or `discord`, write a `serve` and call it from `run` in `bundled.blood`.
     A loop that shares the socket setup can branch after the greeting like `speed-test`. If it owns
     children that need cleanup on disconnect, check `finish_child` in `src/app/host.blood` as well.
   - For a sequence step, add it to `Config.can_use` in `src/app/steps.blood` only after it handles
     `invoke` and reports success or failure. Keep slow work in the plugin process.
4. **Tests**: unit tests beside the file, as `NAME_tests.blood`. The present ones already check that every plugin in the
   catalog has an icon. In `tests/e2e/`, `test_gauges.py` runs plugins in the real app with a pretend deck.
5. Add it to the [plugin catalogue](plugins.md#plugin-catalogue). If it needs another host tool, add the check and package
   names to the plugin section of `packaging/prereqs.py` so `just prereqs --plugins` can install it.
   Credit any data providers where their data appears. Include required notices for data, code
   and artwork in [Credits and licences](../THIRD-PARTY-NOTICES.md) and [`LICENSES/`](../LICENSES/).
   Run `just test` and `just e2e`.

## Adding a full-profile visual

A visual is an animation that moves with numbers from a helper process, such as Music. This is for visuals that
ship with the app: a plugin from the config can't supply one. The app starts and stops the helper, tells it the deck's
size, drops late frames, limits drawing time and draws icons and labels on top.

1. **`src/looks/visuals.blood`**: add a `Visual` to `all`. `effect` is its ID in the theme, `helper` its process name,
   which must start with `visual:`, `title` names the helper and `tip` is shown in the theme form.
2. **Draw it** in a file of its own, like `src/looks/bars.blood`. `Visual.count`, `Visual.tile`, `Visual.cells` and
   `Visual.pixels` in `visuals.blood` choose only by the style of Music today, so make each look at `v.effect` first. Work the
   layout out from the model's `columns`, `rows` and `pixels`, never from fixed key numbers.
   - `count` is how many values a frame has on that deck, or 0 if it can't show any. The helper then never gets `settings`.
   - `tile` is what takes long to work out and never changes for a key, such as how far each pixel is from the middle. Most need none.
   - `cells` is everything one key's picture depends on. The key is redrawn only when this or its background changes.
     Return an empty list for a key that keeps its usual look, and for every key when `values` is empty.
   - `pixels` turns those cells into RGBA, `side()` pixels square. `base` is the key's usual background.
3. **Write the helper**, like `serve` in `src/plugins/listener.blood`, and start it from `run` in
   `src/plugins/bundled.blood`. That starts `blooddeck.listener` for every visual today, so make it choose by `name`.
   - Send `hello` with the helper's name, then follow the rules for `set_frame` [above](#messages-used-by-bundled-plugins).
     Send at most 20 frames a second.
   - Never block on the data source alone: keep reading the socket, and wait with a time limit. Stop work when an
     `appear` has no `settings`.
   - Stop any children yourself, both when the socket closes and on a stop signal. The app only closes the socket of a
     connected helper, and signals one that hasn't connected.
   - If the source fails, send a `problem` and try again after a pause. Exiting makes the app restart the helper.
4. **`EFFECTS` in `src/looks/themes.blood`**: add the same ID and a title, and raise the array's length. The theme form
   then offers it, with `tip` in place of the interval, edges and **Play now**.

### Adding a style to Music

Music has several styles, which share its helper and the notice in the import preview. To add one:

1. Add it to `STYLES` in `src/looks/visuals.blood` and raise the array's length. The theme form then offers it and the config accepts it.
2. Give it a painter in `src/looks/` and choose it by name in `values_in`, `Visual.cells` and `Visual.pixels`. They are never
   asked about the bottom row. If it needs something worked out once for each key, as `pulse` does, add it to `Visual.tile`. `bars.canvas`, `bars.fill` and `Palette.heat` do the common parts.
3. Turn sound into its numbers in `Shaper.frame` in `src/plugins/shaping.blood`. If silence isn't all zeros, say so in `rest`.

| Style | Values, with `C` columns and `R` rows above the bottom one | Count |
|---|---|---|
| `bars`, `mirror` | Every bar's level, then every bar's peak | C × 6 |
| `pads` | The level of each key, from the lowest notes at the bottom left, to the right and then up | C × R |
| `pulse` | How far each of four rings has spread and how bright it is, one ring after the other | 8 |
| `scope` | How hard the last beat still kicks, then four lines 100 ms apart, the newest first. Each has heights from left to right, where 50 is the middle | C × 64 + 1 |
| `waterfall` | How far the lines have slid to their next place, then the level of every band in each line, from the newest line down. Three lines more than fit, to slide in and out | C × 3 × (R × 12 + 3) + 1 |

A frame for one style must not fit another that gives its values a different meaning. `shaping_tests.blood` checks that for every deck.

### Finishing a visual

If it uses anything private, say so in the import preview, as `Review.listens` in `src/app/import_review.blood` does
for Music. For a template, set `theme` in `src/app/templates.blood`, and `bottom: true` to put its controls in the
bottom row. Test the drawing on every deck shape, as in `bars_tests.blood`. `test_visuals.py` in `tests/e2e/` stands in
for a helper, and `test_music.py` runs the real one with a stand-in source.
