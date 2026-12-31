"""The deck: drawing, key actions, unplugging, live reload, and one plugin coming and going."""
import time

from harness import COUNTER, KEYS, Session, until


def config(s, touched, label="Touch", plugins=True):
    keys = [{"key": 0, "label": label, "run": ["touch", str(s.folder / touched)]}]
    if plugins:
        keys.append({"key": 2, "label": "...", "plugin": "counter"})
    return {"profiles": [{"name": "main", "keys": keys}], "plugins": [{"name": "counter", "run": [str(COUNTER)]}] if plugins else []}


with Session() as s:
    made = lambda name: until((s.folder / name).exists, 3)
    s.save(config(s, "one"))
    app = s.start("--hidden")
    until(lambda: s.desktop.tray_items)
    time.sleep(1)
    s.check("starts with no deck", app.alive())
    deck = s.plug_in()
    s.check("all keys drawn when the deck appears", until(lambda: len(deck.drawn) == KEYS), dict(deck.drawn))
    deck.tap(0)
    s.check("a key runs its command", made("one"))
    files = app.open_files()
    before = deck.drawn[2]
    deck.tap(2)
    s.check("a plugin's key redraws", until(lambda: deck.drawn[2] > before))

    deck.hold(2)
    time.sleep(0.3)
    for i in range(3):
        deck.unplug()
        time.sleep(0.3)
        busy = app.ticks(1)
        deck = s.plug_in()
        s.check(f"replug {i + 1} redraws every key", until(lambda: len(deck.drawn) == KEYS), f"{busy} ticks while unplugged")
        s.check("idle while unplugged", busy < 15, busy)
    time.sleep(1)
    s.check("no files left open", until(lambda: app.open_files() == files), app.open_files() - files)
    deck.drawn.clear()
    time.sleep(2.2)
    s.check("nothing is drawn while idle", not deck.drawn, dict(deck.drawn))

    s.save(config(s, "two", label="Two"))
    s.check("a changed config redraws", until(lambda: deck.drawn[0]))
    time.sleep(0.3)
    deck.tap(0)
    s.check("the new action is used", made("two"))
    s.save('{"profiles":[')
    time.sleep(1.8)
    (s.folder / "two").unlink()
    deck.tap(0)
    s.check("a broken config leaves the old one running", made("two"))
    s.config.unlink()
    time.sleep(1.5)
    s.check("a missing config is survived, not replaced", app.alive() and not s.config.exists())

    counters = lambda: len(s.processes(str(COUNTER)))
    for i in range(3):
        s.save(config(s, "three", plugins=False))
        gone = until(lambda: counters() == 0)
        s.save(config(s, "three"))
        s.check(f"round {i + 1}: a removed plugin stops and starts again", gone and until(lambda: counters() == 1), app.process.poll())
    time.sleep(1)
    s.check("little work while idle", (busy := app.ticks(4)) < 20, f"{busy} ticks in 4 s")
    s.check("still running", app.alive(), app.process.poll())

with Session() as s:
    bad = config(s, "wrong", plugins=False)
    started = s.folder / "started"
    bad["plugins"] = [dict(name="duplicate", run=["/usr/bin/touch", str(started)])] * 2
    s.save(bad)
    app = s.start("--hidden")
    s.check("duplicate plugin names stop startup before either executable runs",
            app.exit_code() == 1 and "plugin duplicate is listed twice" in app.log.read_text() and not started.exists())
    s.save(config(s, "right", plugins=False))
    deck = s.plug_in()
    app = s.start("--hidden")
    assert until(lambda: len(deck.images) == KEYS)
    bad = config(s, "wrong", plugins=False)
    bad["profiles"].append(dict(name="main", keys=[]))
    s.save(bad)
    time.sleep(1.5)
    deck.tap(0)
    s.check("duplicate profiles on reload leave the previous action live",
            until((s.folder / "right").exists) and not (s.folder / "wrong").exists() and s.load() == bad)
