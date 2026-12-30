"""The clock's looks and dates."""
import time

from harness import Session, Window, until

LOOKS = ["digital", "stacked", "segments", "analog", "numerals", "ring", "words", "binary", "icon"]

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

    w.click_key(0)
    time.sleep(0.4)
    old = deck.images[0]
    w.look(LOOKS.index("analog"))
    s.check("one click picks a look", until(lambda: s.entry(0)["settings"].get("style") == "analog"), s.entry(0))
    s.check("and keeps the hours", s.entry(0)["settings"]["hours"] == 12, s.entry(0))
    s.check("the deck shows it at once", until(lambda: deck.images[0] != old, 2))
    time.sleep(0.3)
    old = deck.images[0]
    w.pick("side/form/option1", 3)
    s.check("one click adds a date", until(lambda: s.entry(0)["settings"].get("date")), s.entry(0))
    date = s.entry(0)["settings"].get("date")
    s.check("which shows too", until(lambda: deck.images[0] != old, 2))
    w.look(LOOKS.index("ring"))
    s.check("the date stays with another look", until(lambda: s.entry(0)["settings"]["style"] == "ring") and s.entry(0)["settings"]["date"] == date, s.entry(0))
    time.sleep(0.4)
    w.shot("form.png")
    s.check("little work with a second hand", (busy := app.ticks(4)) < 40, f"{busy} ticks in 4 s")
    s.check("no complaints", app.alive() and "can't" not in app.log.read_text(), app.log.read_text())
