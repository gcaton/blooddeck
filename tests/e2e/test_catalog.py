"""The library: finding things, putting them on keys, the plugins to add, and resizing the window."""
import io
import time

from PIL import Image

from harness import Session, Window, until

SEARCH = "side/head/search"

with Session() as s:
    plugins = lambda: [p["name"] for p in s.load().get("plugins", [])]
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "label": "A", "run": ["true"]}]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(0.5)

    w.fill(SEARCH, "busy processor")
    time.sleep(0.3)
    w.shot("found.png")
    w.take("cpu")
    s.check("one click puts what was found on the first free key", until(lambda: (s.entry(1) or {}).get("plugin") == "cpu"), s.load())
    s.check("without a program in the config", s.load()["plugins"] == [{"name": "cpu"}], s.load())
    s.check("it runs", until(lambda: s.processes("--plugin cpu")))
    s.check("and its form opens", w.place("side/form/looks") is not None)
    w.click_on("side/actions/buttons/clear")
    s.check("a key is cleared at once", until(lambda: s.entry(1) is None), s.load())
    s.check("a plugin no key uses leaves", until(lambda: plugins() == [] and not s.processes("--plugin cpu")), s.load())
    w.click_on("deck/top/undo-cell/undo")
    s.check("Undo brings both back", until(lambda: (s.entry(1) or {}).get("plugin") == "cpu" and plugins() == ["cpu"]), s.load())
    w.press("Escape")
    time.sleep(0.2)

    s.check("the library starts short", w.place("side/form/plugin-counter/install") is None)
    w.click_on("side/form/more")
    w.shot("more.png")
    w.click_on("side/form/plugin-counter/install")
    s.check("one click installs a plugin", until(lambda: "counter" in plugins()), s.load())
    w.click_key(6)
    w.shot("key.png")
    blank = deck.images[6]
    w.take("counter")
    s.check("and another puts it on the key that is chosen", until(lambda: (s.entry(6) or {}).get("plugin") == "counter"), s.load())
    s.check("the deck shows it", until(lambda: deck.images[6] != blank))
    time.sleep(0.3)
    s.check("with its number", sum(p > (200, 200, 200) for p in Image.open(io.BytesIO(deck.images[6])).convert("RGB").getdata()) > 100)
    w.fill("side/form/option2", "5")
    w.press("Return")
    s.check("its number is saved", until(lambda: s.entry(6)["settings"].get("step") == 5), s.entry(6))
    w.shot("used.png")
    time.sleep(0.3)
    deck.tap(6)
    deck.tap(6)
    s.check("and it counts by that", until(lambda: s.entry(6)["settings"].get("count") == 10), s.entry(6))

    w.press("Escape")
    time.sleep(0.2)
    if not w.place("side/form/plugin-counter/remove"):
        w.click_on("side/form/more")
    w.click_on("side/form/plugin-counter/remove")
    time.sleep(0.4)
    w.shot("refused.png")
    s.check("a plugin that a key uses is not removed", "counter" in plugins(), s.load())

    w.resize(1500, 900)
    s.check("the window grows", (w.width, w.height) == (1500, 900), (w.width, w.height))
    w.click_key(14)
    w.take("app")
    w.rename("far")
    s.check("and its keys with it", until(lambda: (s.entry(14) or {}).get("label") == "far"), s.entry(14))
    w.resize(300, 200)
    s.check("it stops shrinking while everything fits", (w.width, w.height) == (900, 600), (w.width, w.height))
    w.shot("small.png")
    w.click_key(10)
    w.take("app")
    w.rename("low")
    s.check("keys work there too", until(lambda: (s.entry(10) or {}).get("label") == "low"), s.entry(10))

    s.desktop.tray_quit()
    s.check("quitting stops the plugins", app.exit_code() == 0 and until(lambda: not s.processes("--plugin")))
