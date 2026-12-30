"""Dragging keys and plugins onto keys."""
import time

from harness import Session, Window, until

SEARCH, FIRST = (100, 97), (150, 145)

with Session() as s:
    labels = lambda: {k["key"]: k.get("label") for k in s.load()["profiles"][0]["keys"]}
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "label": "a", "run": ["true"]}, {"key": 1, "label": "b", "color": "#ff0000"}]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(0.3)
    place = lambda key: w.key_place(key)[:2]

    w.drag(place(1), place(13), "key.png")
    s.check("a key moves to an empty place", until(lambda: labels() == {0: "a", 13: "b"}), labels())
    s.check("and the deck shows it", until(lambda: deck.middle(12) != deck.middle(13)), deck.middle(13))
    w.drag(place(0), place(13))
    s.check("two keys trade places", until(lambda: labels() == {13: "a", 0: "b"}), labels())
    w.drag(place(0), (300, 5))
    w.drag(place(0), (w.width - 50, 300))
    time.sleep(0.3)
    s.check("dropped beside the keys, nothing happens", labels() == {13: "a", 0: "b"}, labels())

    w.click_key(0)
    w.type("c")
    w.press("Return")
    s.check("a click still opens the form", until(lambda: labels()[0] in ("bc", "cb", "c")), labels())
    old = labels()[0]
    w.type("typed")
    w.drag(place(0), place(5))
    s.check("what was typed is saved before the key moves", until(lambda: "typed" in (labels().get(5) or "")), labels())
    w.press("Escape")
    time.sleep(0.3)

    w.in_side(*SEARCH)
    w.type("counter")
    time.sleep(0.3)
    row = round(w.width - w.side() + FIRST[0]), FIRST[1]
    w.drag(row, place(7), "plugin.png")
    s.check("a plugin can be dropped on a key", until(lambda: (s.entry(7) or {}).get("plugin") == "counter"), s.load())
    s.check("which installs it", s.load()["plugins"] == [{"name": "counter"}], s.load())
    w.in_side(-43, 34)  # Close
    w.in_side(*SEARCH)
    w.type("clock")
    time.sleep(0.3)
    w.drag(row, place(13))
    time.sleep(0.4)
    w.shot("refused.png")
    s.check("but not on one that does something", s.entry(13) == {"key": 13, "label": "a", "run": ["true"]}, s.entry(13))
    s.check("still running", app.alive())
