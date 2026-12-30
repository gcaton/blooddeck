"""Plugins that show an amount, their options, and the example in Python."""
import pathlib
import time

from harness import Session, Window, until

DICE = pathlib.Path(__file__).parents[2] / "examples/dice.py"
key = lambda n, plugin, **settings: {"key": n, "plugin": plugin, "settings": settings}
NAMES = ["cpu", "memory", "temperature", "temperatures", "gpu", "fan", "disk", "network", "battery", "timer", "counter"]

with Session() as s:
    s.save({"profiles": [{"name": "main", "keys": [
        *[key(i, n, style="fill") for i, n in enumerate(NAMES)],
        key(11, "cpu", style="chart"), key(12, "timer", style="ring", minutes=1), key(13, "counter", hold="zero", count=5), key(14, "dice", sides=1)]}],
        "plugins": [*({"name": n} for n in NAMES), {"name": "dice", "run": ["python3", str(DICE)]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(2.5)
    chart = deck.images[11]
    s.check("a chart moves on", until(lambda: deck.images[11] != chart, 5))
    s.check("every plugin keeps running", "stopped" not in app.log.read_text() and all(s.processes(f"--plugin {n}") for n in NAMES), app.log.read_text())

    before = deck.images[12]
    deck.tap(12)
    s.check("a timer shows what is left", until(lambda: deck.images[12] != before, 3))

    deck.tap(13)
    s.check("a counter counts", until(lambda: s.entry(13)["settings"]["count"] == 6), s.entry(13))
    deck.hold(13)
    time.sleep(1)
    deck.hold()
    s.check("holding it goes back to zero", until(lambda: s.entry(13)["settings"]["count"] == 0), s.entry(13))

    old = deck.images[14]
    deck.tap(14)
    time.sleep(0.5)
    s.check("the example in Python runs", s.processes("dice.py") and max(deck.middle(14)) > 200 and app.alive(), deck.middle(14))

    w.resize(1000, 1000)
    w.click_key(1)
    time.sleep(0.4)
    w.in_side(68, 515)
    s.check("one click picks a look", until(lambda: s.entry(1)["settings"].get("style") == "chart"), s.entry(1))
    time.sleep(0.3)
    w.shot("memory.png")
    w.click_key(2)
    time.sleep(0.4)
    w.shot("temperature.png")
    s.check("little work while idle", (busy := app.ticks(4)) < 60, f"{busy} ticks in 4 s")
