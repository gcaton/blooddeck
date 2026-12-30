# Writing a plugin

A plugin is a program that the app starts and talks to over a Unix socket, in JSON, one object per line.
Any language will do. `examples/dice.py` is a complete one: a die that rolls when you press its key.
`examples/counter.blood` is one in Blood.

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
           for key in message["keys"]:
               send(event="set_label", key=key["key"], label="Roll")
       elif message["event"] == "key_down":
           send(event="set_label", key=message["key"], label="6")
   ```

4. **List it in `~/.config/blooddeck/config.json`** and give it a key. `run` is the program and its arguments,
   without a shell, so use full paths. The app picks this up within about a second.

   ```json
   "plugins": [{ "name": "dice", "run": ["python3", "/home/you/blooddeck/examples/dice.py"] }]
   ```
   ```json
   { "key": 2, "plugin": "dice", "settings": { "sides": 6 } }
   ```

   You can also put it on a key in the window, where the library has it under Your plugins. Its `settings` are only in the file.

5. **Draw**, if a label isn't enough. Send an SVG as the icon and it fills the whole key:

   ```python
   send(event="set_icon", key=2, icon="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 72 72'>"
                                      "<circle cx='36' cy='36' r='30' fill='currentColor'/></svg>")
   ```

   Text, clip paths, masks and filters don't work in it. Draw letters as paths, or use the label with an icon.

6. **Look for mistakes.** What the plugin prints to its error output shows up with the app's: in the terminal, or
   `journalctl --user | grep blooddeck`. Start the app from a terminal while you work on it.

## Messages

| From the plugin | Meaning |
|---|---|
| `{"event":"hello","name":"counter"}` | Must come first; the name from the config |
| `{"event":"set_label","key":2,"label":"5"}` | Change a key's label |
| `{"event":"set_settings","key":2,"settings":{"step":6}}` | Replace a key's settings in the config; `{}` removes them |
| `{"event":"set_icon","key":2,"icon":"/tmp/a.png"}` | Change a key's icon, a file or app name as in the config; the file is read again each time, `""` brings back the config's icon |
| `{"event":"set_icon","key":2,"icon":"<svg …>"}` | Fill the whole key with an SVG, which also hides the label; `currentColor` becomes white or black to suit the key's colour. A line can be up to 64 KiB |

| From the app | Meaning |
|---|---|
| `{"event":"appear","keys":[{"key":2,"settings":{"step":5},"label":"Mine"}]}` | The plugin's keys on the deck now, with the user's own label if there is one; sent at the start, on a profile switch and when the config changes |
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
A plugin named like a bundled one replaces that.

## Adding one to the app

Bundled plugins are part of the app's program, show in the library, and have options in the form.

1. **`src/plugins/catalog.blood`**: add an `Entry` to `all` with its name, what it does, `options`, and `presses: true` if it
   does something when pressed. Otherwise the user can say what a press does. Add an `Item` to `listed` for the library, with its title,
   group, usual label and settings to start with, and `extra: true` if it has to be installed first. The form draws the options by itself:
   - `setting("unit", "Unit", [pick("\"\"", "Celsius"), pick("\"f\"", "Fahrenheit")])` is a choice. The first is
     the usual one. A pick's value is JSON.
   - `Setting { name: "step", caption: "Step", start: 1 }` is a number to type.
   - `Setting { name: "host", caption: "Host name", words: true }` is a text field.
   - `looks([...])` adds the looks for an amount, and their colours. `example` has the amount to show before there is one.
   - `sensor("Fan", [...], "fans")` adds what the computer has. To add another kind, extend `SOURCES` and `look_around`.
   - For devices that take time to find, set the option's `source` to the bundled plugin's name and include at least
     one initial pick. Send `{"event":"set_devices","devices":[{"id":"lamp.local","title":"Desk"}]}` to replace
     the discovered choices. The form keeps the selected ID and anything being typed. A reading's optional
     `detail` appears beneath the picker. See `keylight.blood` and `bundled.blood`.
2. **`src/looks/glyphs.blood`**: add an icon with the same name to `LIST` and its shapes, on a 24 by 24 grid, drawn in lines.
3. **What it does:**
   - Shows an amount: add it to `measures` and `Meter.update` in `src/plugins/measuring.blood`. Its method ends with
     `m.put(name, value, label, amount, full)`, or `m.miss(name, why)`. All looks then work.
   - Anything else: `Plugin.face` in `src/plugins/bundled.blood` gives what a key shows, `Plugin.press` and `Plugin.release` what
     a press does, `Plugin.wait` how soon to look again.
   - Needs a loop of its own, like `macros` or `discord`: write a `serve` and call it from `run` in `bundled.blood`.
4. **Tests**: unit tests beside the file, as `NAME_tests.blood`. The present ones already check that every plugin in the
   catalog has an icon. In `tests/e2e/`, `test_gauges.py` runs plugins in the real app with a pretend deck.
5. Add it to the table in `README.md`, then run `just test` and `just e2e`.
