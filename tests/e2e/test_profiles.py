"""Adding, showing, renaming and deleting profiles in the window."""
import time

from harness import Session, Window, until

NEW, NAME, RENAME, DELETE = "deck/strip/new", "side/form/name", "side/form/buttons/rename", "side/form/buttons/delete"
card = "deck/strip/profile{}".format

with Session() as s:
    names = lambda: [p["name"] for p in s.load()["profiles"]]
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "label": "Go", "profile": "more"}]},
                         {"name": "more", "keys": [{"key": 1, "label": "M", "run": ["true"]}]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(0.5)

    w.click_on(NEW)
    s.check("one click adds a profile", until(lambda: names() == ["main", "more", "profile 3"]), names())
    s.check("with no keys", s.load()["profiles"][2]["keys"] == [])
    time.sleep(0.3)
    w.shot("new.png")
    w.click_key(4)
    w.take("app")
    w.rename("play")
    s.check("it is showing, so its keys can be edited", until(lambda: (s.entry(4, 2) or {}).get("label") == "play"), s.load())

    w.click_on(card(2))
    w.shot("form.png")
    w.click_on(RENAME)
    time.sleep(0.4)
    s.check("the same name changes nothing", names() == ["main", "more", "profile 3"])
    w.fill(NAME, "more")
    w.press("Return")
    time.sleep(0.4)
    w.shot("same.png")
    s.check("a name in use is refused", names() == ["main", "more", "profile 3"], names())
    w.fill(NAME, "fun")
    w.press("Return")
    s.check("Enter renames", until(lambda: names() == ["main", "more", "fun"]), names())
    s.check("its keys stay", s.entry(4, 2)["label"] == "play")

    time.sleep(0.3)
    w.click_on(DELETE)
    time.sleep(0.3)
    if "fun" in names():
        w.click_on(DELETE)
    s.check("Delete profile deletes", until(lambda: names() == ["main", "more"]), names())
    w.click_on("deck/top/undo-cell/undo")
    s.check("which can be undone", until(lambda: names() == ["main", "more", "fun"]), names())
    time.sleep(0.3)

    w.click_on(card(1))
    w.click_on(card(1))
    w.click_on(DELETE)
    w.click_on(DELETE)
    time.sleep(0.4)
    w.shot("used.png")
    s.check("a profile a key switches to can't be deleted", names() == ["main", "more", "fun"], names())
    w.fill(NAME, "extra")
    w.press("Return")
    s.check("renaming updates keys that switch to it", until(lambda: s.entry(0).get("profile") == "extra") and names() == ["main", "extra", "fun"], s.load())

    shown = deck.images[1]
    w.click_on(card(0))
    s.check("a click on a profile shows it on the deck", until(lambda: deck.images[1] != shown))
    deck.tap(0)
    s.check("and so does a key", until(lambda: deck.images[1] == shown))
    s.check("still running", app.alive(), app.process.poll())
