"""Finding, installing and using the plugins that come with the app, and resizing the window."""
import io
import time

from PIL import Image

from harness import Session, Window, until

# In the side panel: the search field and the first plugin found, without and with a key open.
SEARCH, FIRST = (100, 97), (-45, 145)
KEY_SEARCH, KEY_FIRST = (100, 327), (-37, 375)
OPTION, SAVE = (100, 393), (47, 610)

with Session() as s:
    plugins = lambda: [p["name"] for p in s.load().get("plugins", [])]
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "label": "A", "run": ["true"]}]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(0.5)

    w.in_side(*SEARCH)
    w.type("processor")
    time.sleep(0.3)
    w.shot("found.png")
    w.in_side(*FIRST)
    s.check("one click installs the plugin found", until(lambda: plugins() == ["cpu"]), s.load())
    s.check("without a program in the config", s.load()["plugins"] == [{"name": "cpu"}], s.load())
    s.check("it runs", until(lambda: s.processes("--plugin cpu")))
    w.shot("installed.png")
    w.in_side(*FIRST)
    s.check("the same place removes it", until(lambda: plugins() == []), s.load())
    s.check("it stops", until(lambda: not s.processes("--plugin cpu")))

    w.click_key(6)  # which also clears the search
    w.in_side(*KEY_SEARCH)
    w.type("counter")
    time.sleep(0.3)
    w.shot("key.png")
    blank = deck.images[6]
    w.in_side(*KEY_FIRST)
    s.check("one click gives the key a plugin that wasn't installed", until(lambda: (s.entry(6) or {}).get("plugin") == "counter") and plugins() == ["counter"], s.load())
    s.check("the deck shows it", until(lambda: deck.images[6] != blank))
    time.sleep(0.3)
    w.shot("used.png")
    s.check("with its icon", sum(p > (200, 200, 200) for p in Image.open(io.BytesIO(deck.images[6])).convert("RGB").getdata()) > 200)
    w.in_side(*OPTION)
    w.clear()
    w.type("5")
    w.in_side(*SAVE)
    s.check("its number is saved", until(lambda: s.entry(6)["settings"] == {"step": 5}), s.entry(6))
    time.sleep(0.3)
    deck.tap(6)
    deck.tap(6)
    s.check("and it counts by that", until(lambda: s.entry(6)["settings"].get("count") == 10), s.entry(6))

    w.click_key(6)
    w.in_side(-43, 34)  # Close
    w.in_side(*SEARCH)
    w.type("counter")
    time.sleep(0.3)
    w.in_side(*FIRST)
    time.sleep(0.4)
    w.shot("refused.png")
    s.check("a plugin that a key uses is not removed", plugins() == ["counter"], s.load())

    w.resize(1500, 900)
    s.check("the window grows", (w.width, w.height) == (1500, 900), (w.width, w.height))
    w.click_key(14)
    w.type("far")
    w.press("Return")
    s.check("and its keys with it", until(lambda: (s.entry(14) or {}).get("label") == "far"), s.entry(14))
    w.resize(300, 200)
    s.check("it stops shrinking while everything fits", (w.width, w.height) == (780, 460), (w.width, w.height))
    w.shot("small.png")
    w.click_key(10)
    w.type("low")
    w.press("Return")
    s.check("keys work there too", until(lambda: (s.entry(10) or {}).get("label") == "low"), s.entry(10))

    s.desktop.tray_quit()
    s.check("quitting stops the plugins", app.exit_code() == 0 and until(lambda: not s.processes("--plugin")))
