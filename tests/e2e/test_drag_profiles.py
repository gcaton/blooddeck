"""Dragging keys, and things from the library, to other profiles."""
import time

from harness import Session, Window, until

HOLD = 0.8  # longer than it takes a profile to open
card = "deck/strip/profile{}".format

with Session() as s:
    def labels(profile):
        return {k["key"]: k.get("label") for k in s.load()["profiles"][profile]["keys"]}
    moved = {"label": "a", "color": "#ff0000", "run": ["true"]}
    start = {"profiles": [{"name": "main", "keys": [{"key": 0, **moved}, {"key": 1, "label": "b", "run": ["true"]}, {"key": 2, "plugin": "cpu"}]},
                          {"name": "more", "keys": [{"key": 1, "label": "m", "run": ["true"]}, {"key": 2, "plugin": "memory"}]},
                          {"name": "full", "keys": [{"key": k, "label": f"f{k}", "run": ["true"]} for k in range(15)]}],
             "plugins": [{"name": "cpu"}, {"name": "memory"}]}
    s.save(start)
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(0.5)
    key = lambda k: w.key_place(k)[:2]
    main, more, full = (w.middle(card(i)) for i in range(3))
    away = (300, 5)
    first = deck.images[0]

    w.drag(key(0), key(7), "opened.png", via=[(more, HOLD)])
    s.check("a key held over a profile can be dropped on a key there", until(lambda: labels(1).get(7) == "a") and 0 not in labels(0), s.load())
    s.check("with all that is on it", s.entry(7, 1) == {"key": 7, **moved}, s.entry(7, 1))
    s.check("that profile stays on the deck", until(lambda: deck.middle(7) != deck.middle(8)), deck.middle(7))
    w.press("z", w.CONTROL)
    s.check("one undo takes it back", until(lambda: s.load()["profiles"] == start["profiles"]), s.load())

    w.click_on(card(0))
    until(lambda: deck.images[0] == first)
    w.drag(key(0), key(1), via=[(more, HOLD)])
    s.check("a key in use trades places", until(lambda: labels(1).get(1) == "a" and labels(0).get(0) == "m"), s.load())
    w.press("z", w.CONTROL)
    until(lambda: labels(0).get(0) == "a")

    w.click_on(card(0))
    until(lambda: deck.images[0] == first)
    w.drag(key(0), more)
    s.check("let go on a card, it takes the same place", until(lambda: labels(1).get(0) == "a") and 0 not in labels(0), s.load())
    time.sleep(0.3)
    w.drag(key(1), more, "card.png")
    s.check("or the first free one, and the first profile stays", until(lambda: labels(1).get(3) == "b") and 1 not in labels(0), s.load())
    w.press("z", w.CONTROL)
    w.press("z", w.CONTROL)
    s.check("both can be undone", until(lambda: s.load()["profiles"] == start["profiles"]), s.load())
    s.check("and show again", until(lambda: deck.images[0] == first))

    before = s.load()
    w.drag(key(0), full)
    time.sleep(0.3)
    s.check("a full profile takes nothing", s.load() == before, s.load())
    w.shot("full.png")
    w.drag(key(0), main)
    w.drag(key(0), away, via=[(more, HOLD)])
    time.sleep(0.3)
    s.check("nor is anything moved when dropped elsewhere", s.load() == before, s.load())
    s.check("and the first profile comes back", until(lambda: deck.images[0] == first))
    w.drag(key(0), key(0), via=[(more, HOLD), (main, HOLD)])
    time.sleep(0.3)
    s.check("there and back again changes nothing", s.load() == before, s.load())

    w.drag(key(2), key(4), "plugin.png", via=[(more, HOLD + 1)])
    s.check("a plugin's key moves too", until(lambda: (s.entry(4, 1) or {}).get("plugin") == "cpu"), s.load())
    s.check("the other plugin's key stays", s.entry(2, 1).get("plugin") == "memory", s.load())
    w.press("z", w.CONTROL)
    until(lambda: s.load()["profiles"] == start["profiles"])

    w.click_on(card(0))
    until(lambda: deck.images[0] == first)
    w.click_key(1)
    w.fill("side/form/name/label", "typed")
    w.drag(key(1), key(9), via=[(more, HOLD)])
    s.check("what was typed is saved before the key moves", until(lambda: labels(1).get(9) == "typed"), s.load())
    w.press("Escape")
    time.sleep(0.3)

    w.click_on(card(0))
    time.sleep(0.3)
    w.drag(w.middle(w.item("clock")), key(12), via=[(more, HOLD)])
    s.check("something from the library can go on a key of another profile", until(lambda: (s.entry(12, 1) or {}).get("plugin") == "clock"), s.load())
    w.press("Escape")
    time.sleep(0.3)
    w.click_on(card(0))
    time.sleep(0.3)
    w.drag(w.middle(w.item("date")), more)
    s.check("or on its card", until(lambda: (s.entry(0, 1) or {}).get("plugin") == "date"), s.load())

    s.save({"profiles": [{"name": f"p{i}", "keys": [{"key": 0, "label": f"k{i}", "run": ["true"]}]} for i in range(12)]})
    time.sleep(2)
    w.click_on(card(0))
    time.sleep(0.3)
    w.drag(key(0), key(6), "arrow.png", via=[(w.middle("deck/strip/next"), 1.7)])
    s.check("an arrow turns on for as long as it is held", until(lambda: 6 in labels(3) and 0 not in labels(0)), s.load())
    s.check("still running", app.alive())
