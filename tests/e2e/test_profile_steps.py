"""Relative profile keys in the library, editor and deck reports."""
import time

from harness import Session, Window, until

with Session() as s:
    pair = [{"key": 0, "profile_step": "previous"}, {"key": 1, "profile_step": "next"}]
    s.save({"profiles": [
        {"name": "Home", "keys": []},
        {"name": "Studio", "keys": pair + [{"key": 2, "sequence": [{"profile": "Calls", "key": 1}]}]},
        {"name": "Calls", "keys": pair},
    ]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.drawn) == 15)

    def arrows():
        return deck.images[0], deck.images[1]

    blank = arrows()
    for key, direction in enumerate(("previous", "next")):
        w.click_key(key)
        w.take(direction + "-profile")
        s.check(f"{direction} is ready without a named target", until(lambda: s.entry(key) == pair[key]), s.load())

    assert until(lambda: all(pic != old for pic, old in zip(arrows(), blank)))
    first = arrows()
    s.check("the two arrows have distinct images", first[0] != first[1])
    s.check("the editor shows the destination without a text field",
            w.place("side/form/press/destination") and not w.place("side/form/press/line/target"))
    w.press_does(6)
    s.check("changing direction also changes the default arrow",
            until(lambda: s.entry(1).get("profile_step") == "previous" and arrows()[1] == first[0]))
    w.press_does(7)
    s.check("choosing next again restores its arrow", until(lambda: s.entry(1) == pair[1] and arrows() == first))
    w.press_does(4)
    w.click_on("side/form/press/profiles/pick2")
    s.check("changing to a named switch restores its usual appearance",
            until(lambda: s.entry(1) == {"key": 1, "profile": "Calls", "icon": "blooddeck:pages", "label": "More"}))
    w.press_does(7)
    s.check("changing back removes the named target and restores progress", until(lambda: s.entry(1) == pair[1] and arrows() == first))
    w.rename("Forward")
    s.check("a label can replace the position", until(lambda: s.entry(1).get("label") == "Forward" and arrows() != first))
    w.rename("")
    s.check("clearing the label restores the position", until(lambda: s.entry(1) == pair[1] and arrows() == first))

    before = s.config.read_bytes()
    deck.tap(1)
    assert until(lambda: all(a != b for a, b in zip(arrows(), first)))
    second = arrows()
    w.click_key(1)
    time.sleep(0.2)
    w.shot("profile-progress.png")
    deck.tap(2)
    s.check("a hidden next step advances from the active profile",
            until(lambda: all(a not in (b, c) for a, b, c in zip(arrows(), first, second))))
    last = arrows()
    deck.tap(1)
    s.check("next wraps to the first profile", until(lambda: arrows() == first))
    deck.tap(0)
    s.check("previous wraps to the last profile", until(lambda: arrows() == last))
    deck.tap(0)
    s.check("both progress labels follow a backward step", until(lambda: arrows() == second))
    deck.hold(0, 1)
    time.sleep(0.15)
    deck.hold()
    s.check("the first relative switch wins a simultaneous press", until(lambda: arrows() == first))
    s.check("no navigation writes progress into the config", before == s.config.read_bytes())
