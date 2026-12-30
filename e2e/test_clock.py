"""The clock's looks and dates."""
import time

from harness import Session, Window, until

# In the form of a clock key, in a window tall enough for it.
ANALOG, RING, DATE = (169, 515), (68, 610), (207, 699)

with Session() as s:
    key = lambda n, **settings: {"key": n, "plugin": "clock", "settings": settings}
    s.save({"profiles": [{"name": "main", "keys": [key(0, hours=12), key(1, style="analog", seconds=True), key(2, style="nonsense")]}],
            "plugins": [{"name": "clock"}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(1.5)
    seen = set()
    end = time.time() + 5
    while time.time() < end:
        seen.add(deck.images[1])
        time.sleep(0.05)
    s.check("the second hand moves every second", 5 <= len(seen) <= 7, len(seen))
    s.check("an unknown look still shows the time", deck.images[2] != deck.images[14])

    w.resize(1000, 900)
    w.click_key(0)
    time.sleep(0.4)
    old = deck.images[0]
    w.in_side(*ANALOG)
    s.check("one click picks a look", until(lambda: s.entry(0)["settings"].get("style") == "analog"), s.entry(0))
    s.check("and keeps the hours", s.entry(0)["settings"]["hours"] == 12, s.entry(0))
    s.check("the deck shows it at once", until(lambda: deck.images[0] != old, 2))
    time.sleep(0.3)
    old = deck.images[0]
    w.in_side(*DATE)
    s.check("one click adds a date", until(lambda: s.entry(0)["settings"].get("date") == "%d %b"), s.entry(0))
    s.check("which shows too", until(lambda: deck.images[0] != old, 2))
    w.in_side(*RING)
    s.check("the date stays with another look", until(lambda: s.entry(0)["settings"]["style"] == "ring") and s.entry(0)["settings"]["date"] == "%d %b", s.entry(0))
    time.sleep(0.4)
    w.shot("form.png")
    s.check("little work with a second hand", (busy := app.ticks(4)) < 40, f"{busy} ticks in 4 s")
    s.check("no complaints", app.alive() and "can't" not in app.log.read_text(), app.log.read_text())
