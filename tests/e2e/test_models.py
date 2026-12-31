"""Decks other than the MK.2: their size, pictures and keys. No real ones were at hand to compare with."""
import io
import subprocess
import sys
import time

from PIL import Image

from harness import Model, Session, Window, until

MODELS = {
    "XL": Model("006c", 8, 4, 96, "modern"),
    "Plus": Model("0084", 4, 2, 120, "modern"),
    "Mini": Model("0063", 3, 2, 80, "mini"),
    "Original": Model("0060", 5, 3, 72, "original"),
    "Pedal": Model("0086", 3, 1, 0, "modern"),
}

if len(sys.argv) == 1:
    running = [subprocess.Popen([sys.executable, __file__, name]) for name in MODELS]
    sys.exit(max(p.wait() for p in running))

name = sys.argv[1]
model = MODELS[name]
count = model.columns * model.rows
with Session(model) as s:
    ran = s.folder / "ran"
    last = count - 1
    # The first key is red. One key is on no deck this size, and has to survive an edit.
    s.save({"quit_on_close": True, "profiles": [{"name": "main", "keys": [
        {"key": 0, "color": "#ff0000"}, {"key": last, "label": "L", "run": ["touch", str(ran)]},
        {"key": 35, "label": "far"}]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    if model.pixels:
        s.check(f"{name}: every key is drawn", until(lambda: len(deck.drawn) == count), len(deck.drawn))
        picture = Image.open(io.BytesIO(deck.images[0]))
        kind = "JPEG" if model.wire == "modern" else "BMP"
        s.check(f"{name}: pictures have its size and format", (picture.size, picture.format) == ((model.pixels,) * 2, kind), (picture.size, picture.format))
        r, g, b = deck.middle(0)
        s.check(f"{name}: the first key has its colour", r > 200 and g < 60 and b < 60, (r, g, b))
    else:
        time.sleep(1.5)
        s.check(f"{name}: nothing is drawn on a deck with no screen", not deck.drawn)
    deck.tap(last)
    s.check(f"{name}: the last key works", until(ran.exists))
    time.sleep(0.3)
    w.shot("window.png")
    w.click_key(last)
    w.rename("new")
    s.check(f"{name}: the last key can be edited in the window", until(lambda: s.entry(last)["label"] == "new"), s.load())
    s.check(f"{name}: keys it doesn't have are kept", s.entry(35) == {"key": 35, "label": "far"})
    # Reload an animated theme, including on the decks that take BMPs.
    before = deck.drawn.copy()
    themed = s.load()
    themed["theme"] = {"palette": "ocean", "effect": "ripple" if model.rows > 2 else "wave"}
    s.save(themed)
    if model.pixels:
        s.check(f"{name}: moving light reaches the last key", until(lambda: deck.drawn[last] > before[last] + 3), deck.drawn)
        w.shot("effect.png")
        s.check(f"{name}: colour overrides survive the effect", deck.middle(0)[0] > 200)
    else:
        time.sleep(1.5)
        s.check(f"{name}: themes don't try to draw on the pedal", app.alive() and not deck.drawn)
    w.close()
    assert app.exit_code() == 0
    if model.pixels:
        s.check(f"{name}: quitting during an animation clears every key", until(deck.blank, 1))
    else:
        s.check(f"{name}: quitting sends no pictures", not deck.drawn)

if name == "XL":
    # Without a device the window starts at 15 keys. Only the XL can show
    # keys 30 and 31, and neither layout can show the 36th key.
    with Session(model) as s:
        tools = s.folder / "tools"
        tools.mkdir()
        curl = tools / "curl"
        curl.write_text('#!/bin/sh\necho called >> "$CALLS"\nexit 1\n')
        curl.chmod(0o755)
        calls = s.folder / "requests"
        s.env.update(PATH=str(tools), CALLS=str(calls))
        def status(n):
            return dict(key=n, plugin="command-status", settings=dict(command=f"/usr/bin/touch {s.folder / str(n)}"))
        keys = [status(14), status(30), dict(key=31, plugin="weather", settings=dict(location="0,0")), status(35)]
        s.save(dict(profiles=[dict(name="A", keys=keys)], plugins=[dict(name="weather"), dict(name="command-status")]))
        app = s.start("--hidden")
        assert until(lambda: (s.folder / "14").exists() and s.processes("--plugin weather")), app.log.read_text()
        time.sleep(.5)
        s.check("checks and weather outside the 15-key layout stay idle",
                not calls.exists() and not (s.folder / "30").exists() and not (s.folder / "35").exists())
        deck = s.plug_in()
        s.check("connecting an XL starts only the newly visible checks and weather",
                until(lambda: len(deck.images) == count and calls.exists() and (s.folder / "30").exists())
                and not (s.folder / "35").exists())
