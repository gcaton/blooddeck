"""Dragging keys, and things from the library, onto keys."""
import time

from harness import Session, Window, until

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
    s.check("with their colours", s.entry(0).get("color") == "#ff0000", s.load())
    w.drag(place(0), (300, 5))
    w.drag(place(0), (w.width - 50, 300))
    time.sleep(0.3)
    s.check("dropped beside the keys, nothing happens", labels() == {13: "a", 0: "b"}, labels())

    w.click_key(0)
    s.check("a click opens the form", w.place("side/form/name/label") is not None)
    w.fill("side/form/name/label", "typed")
    w.drag(place(0), place(5))
    s.check("what was typed is saved before the key moves", until(lambda: labels().get(5) == "typed"), labels())
    w.press("Escape")
    time.sleep(0.3)

    w.drag(w.middle(w.item("clock")), place(7), "item.png")
    s.check("something from the library can be dropped on a key", until(lambda: (s.entry(7) or {}).get("plugin") == "clock"), s.load())
    s.check("and nowhere else", len(labels()) == 3, labels())
    w.press("Escape")
    time.sleep(0.3)
    w.drag(w.middle(w.item("date")), place(13))
    s.check("on a key in use it takes its place", until(lambda: s.entry(13).get("plugin") == "date" and "run" not in s.entry(13)), s.entry(13))
    w.press("z", w.CONTROL)
    s.check("which can be undone", until(lambda: s.entry(13) == {"key": 13, "label": "a", "run": ["true"]}), s.entry(13))
    s.check("still running", app.alive())
