"""Moving and clearing keys, leaving a form with changes in it, and picking a profile from the list."""
import time

from harness import Session, Window, until

SAVE, TRY, MOVE, CLEAR = (47, 610), (103, 610), (157, 610), (221, 610)

with Session() as s:
    labels = lambda at=0: {k["key"]: k.get("label") for k in s.load()["profiles"][at]["keys"]}
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "label": "a"}, {"key": 1, "label": "b", "color": "#ff0000"}]},
                         {"name": "more", "keys": [{"key": 7, "label": "m"}]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(0.3)

    w.click_key(0)
    w.in_side(*MOVE)
    time.sleep(0.2)
    w.shot("move.png")
    w.click_key(1)
    s.check("two keys trade places", until(lambda: labels() == {0: "b", 1: "a"}), labels())
    s.check("with their colours", s.entry(0).get("color") == "#ff0000", s.load())
    s.check("and the deck shows it", until(lambda: deck.middle(4) != deck.middle(0) and deck.middle(0)[0] > 200), deck.middle(0))
    w.in_side(*MOVE)
    w.click_key(9)
    s.check("a key moves to an empty place", until(lambda: labels() == {0: "b", 9: "a"}), labels())
    w.click_key(4)
    s.check("only once", labels() == {0: "b", 9: "a"}, labels())

    w.type("typed")
    w.click_key(0)
    s.check("what was typed is saved when another key is clicked", until(lambda: labels().get(4) == "typed"), labels())
    w.clear()
    w.type("dropped")
    w.press("Escape")
    w.click_key(0)
    s.check("Escape drops it", labels()[0] == "b", labels())

    w.in_side(*CLEAR)
    time.sleep(0.2)
    w.shot("clear.png")
    s.check("one press of Clear only asks", labels()[0] == "b", labels())
    w.in_side(*CLEAR)
    s.check("a second press clears", until(lambda: 0 not in labels()), labels())

    w.click_manage()
    time.sleep(0.2)
    w.shot("profiles.png")
    w.in_side(100, 247)
    time.sleep(0.3)
    w.shot("second.png")
    w.click_key(7)
    w.clear()
    w.type("n")
    w.press("Return")
    s.check("a profile can be picked from the list", until(lambda: labels(1) == {7: "n"}), s.load())
    s.check("still running", app.alive())
