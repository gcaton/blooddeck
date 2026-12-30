"""Adding, renaming and deleting profiles in the window."""
import time

from harness import Session, Window, until

NAME, ADD, DELETE = (100, 99), (121, 141), (187, 141)

with Session() as s:
    names = lambda: [p["name"] for p in s.load()["profiles"]]
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "label": "Go", "profile": "more"}]},
                         {"name": "more", "keys": [{"key": 1, "label": "M", "run": ["true"]}]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(0.5)

    w.click_manage()
    w.shot("form.png")
    w.clear()
    w.type("games")
    w.in_side(*ADD)
    s.check("a profile is added after the one showing", until(lambda: names() == ["main", "games", "more"]), names())
    s.check("and has no keys", s.load()["profiles"][1]["keys"] == [])
    time.sleep(0.3)
    w.click_key(4)
    w.type("play")
    w.press("Return")
    s.check("it is showing, so its keys can be edited", until(lambda: s.entry(4, 1) is not None), s.load())
    w.click_manage()
    w.press("Return")
    time.sleep(0.4)
    w.shot("same.png")
    s.check("Enter with the same name changes nothing", names() == ["main", "games", "more"])
    w.clear()
    w.type("more")
    w.press("Return")
    time.sleep(0.4)
    s.check("a name in use is refused", names() == ["main", "games", "more"], names())
    w.clear()
    w.type("fun")
    w.press("Return")
    s.check("Enter renames", until(lambda: names() == ["main", "fun", "more"]), names())
    s.check("its keys stay", s.entry(4, 1) == {"key": 4, "label": "play"})

    time.sleep(0.3)
    w.in_side(*DELETE)
    time.sleep(0.4)
    w.shot("sure.png")
    s.check("one press of Delete only asks", names() == ["main", "fun", "more"], names())
    w.in_side(*DELETE)
    s.check("a second press deletes", until(lambda: names() == ["main", "more"]), names())

    time.sleep(0.3)
    deck.tap(0)  # the first profile shows now, and this key switches to "more"
    w.click_manage()
    w.in_side(*DELETE)
    w.in_side(*DELETE)
    time.sleep(0.4)
    w.shot("used.png")
    s.check("a profile a key switches to can't be deleted", names() == ["main", "more"], names())
    w.in_side(*NAME)
    w.clear()
    w.type("extra")
    w.press("Return")
    s.check("renaming updates keys that switch to it", until(lambda: s.entry(0).get("profile") == "extra") and names() == ["main", "extra"], s.load())
    s.check("still running", app.alive(), app.process.poll())
