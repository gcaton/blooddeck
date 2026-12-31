"""Editing keys in the window, where every change is saved by itself."""
import time

from harness import Session, Window, until

LABEL, TARGET, COMMAND = "side/form/name/label", "side/form/press/line/target", "side/form/press/command"
UNDO = "deck/top/undo-cell/undo"

with Session() as s:
    one, two = s.folder / "one", s.folder / "two"
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "label": "Touch", "run": ["touch", str(one)]}]},
                         {"name": "more", "keys": [{"key": 0, "label": "M"}]}], "plugins": []})
    s.config.chmod(0o600)
    (s.folder / "data/applications").mkdir()
    (s.folder / "data/applications/org.qq.Editor.desktop").write_text("[Desktop Entry]\nType=Application\nName=Qqeditor\nExec=true\n")
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(0.5)

    w.click_key(0)
    w.shot("form.png")
    s.check("clicking a key doesn't run it", not one.exists())
    s.check("but shows its form", w.place(LABEL) is not None)
    drawn = deck.drawn[0]
    w.fill(LABEL, "hello")
    s.check("a label is saved without asking", until(lambda: s.entry(0)["label"] == "hello"), s.entry(0))
    s.check("the command is kept", s.entry(0)["run"] == ["touch", str(one)])
    s.check("the deck shows it", until(lambda: deck.drawn[0] > drawn))
    w.click_on(UNDO)
    s.check("Undo takes back all that was typed", until(lambda: s.entry(0)["label"] == "Touch"), s.entry(0))
    w.rename("hello")
    w.click_key(0)
    s.check("a second click on a key closes its form", w.place(LABEL) is None and w.place("side/head/search") is not None)

    w.click_key(7)
    w.take("app")
    s.check("a key is filled from the library", until(lambda: s.entry(7) is not None), s.entry(7))
    s.check("keys stay in order", [k["key"] for k in s.load()["profiles"][0]["keys"]] == [0, 7])
    before = s.entry(7)
    w.fill(TARGET, "qqed")
    time.sleep(0.6)
    w.shot("app.png")
    s.check("half an app's name changes nothing", s.entry(7) == before, s.entry(7))
    w.click_on("side/form/press/apps/pick0")
    s.check("an app can be picked by name", until(lambda: "org.qq.Editor" in str(s.entry(7).get("run"))), s.entry(7))
    w.click_on("side/actions/buttons/clear")
    s.check("Clear key empties it", until(lambda: s.entry(7) is None))

    w.click_key(3)
    w.click_key(3)
    w.click_key(3)
    w.take("app")
    until(lambda: s.entry(3))
    time.sleep(1.2)
    changed = s.load()
    changed["profiles"][0]["keys"].append({"key": 9, "label": "ext"})
    s.save(changed)
    w.rename("mine")
    time.sleep(0.2)
    # The app may have reloaded in between, and then saving is right. Losing the edit never is.
    s.check("an edit made elsewhere is never lost", s.entry(9) is not None)
    time.sleep(1.5)
    w.rename("mine")
    s.check("saving again keeps both", until(lambda: s.entry(3).get("label") == "mine") and s.entry(9) is not None, s.load())
    good = s.config.read_text()
    s.save(good[:-9])
    time.sleep(1.5)
    w.rename("lost")
    time.sleep(0.3)
    s.check("a broken file is not overwritten", s.config.read_text() == good[:-9])
    s.save(good)
    time.sleep(1.5)
    s.check("permissions are kept", s.config.stat().st_mode & 0o777 == 0o600)
    real = s.folder / "real.json"
    s.config.rename(real)
    s.config.symlink_to(real)
    w.rename("link")
    s.check("a link stays a link", until(lambda: s.entry(3)["label"] == "link") and s.config.is_symlink())

    w.click_key(4)
    w.take("app")
    w.press_does(2)
    w.fill(COMMAND, f'sh -c "touch {two}"')
    s.check("a quoted command is taken", until(lambda: (s.entry(4) or {}).get("run") == ["sh", "-c", f"touch {two}"]), s.entry(4))
    time.sleep(0.3)
    deck.tap(4)
    s.check("and a press runs it", until(two.exists))
    w.press_does(3)
    w.fill(TARGET, "ctrl+zz")
    before = s.config.read_text()
    w.press("Return")
    time.sleep(0.4)
    w.shot("refused.png")
    s.check("an unknown hotkey is refused", s.config.read_text() == before and "ctrl+zz" not in before)
    w.click_key(0)
    s.check("a form with a mistake isn't lost to a click on another key", w.place(TARGET) is not None)
    w.fill(TARGET, "ctrl+z")
    w.press("Return")
    s.check("a known one is saved", until(lambda: s.entry(4).get("hotkey", "").lower() == "ctrl+z" and "run" not in s.entry(4)), s.entry(4))
    w.press_does(4)  # which opens the list
    w.click_on("side/form/press/profiles/pick1")
    s.check("a profile is picked from a list", until(lambda: s.entry(4).get("profile") == "more" and "hotkey" not in s.entry(4)), s.entry(4))

    w.click_on("deck/strip/profile1")
    w.click_key(0)
    w.rename("other")
    s.check("a key on another profile is edited", until(lambda: s.entry(0, 1)["label"] == "other") and s.entry(0)["label"] == "hello")
    s.check("little work with the form open", (busy := app.ticks(4)) < 40, f"{busy} ticks in 4 s")
    s.check("still running", app.alive(), app.process.poll())
    shown = deck.images[0]
    w.fill(LABEL, "first")
    assert until(lambda: s.entry(0, 1)["label"] == "first" and deck.images[0] != shown)
    changed = s.load()
    changed["profiles"][1]["keys"][0]["label"] = "external"
    shown = deck.images[0]
    s.save(changed)
    assert until(lambda: deck.images[0] != shown)
    w.fill(LABEL, "next")
    assert until(lambda: s.entry(0, 1)["label"] == "next")
    w.click_on(UNDO)
    s.check("typing in the same field after a reload starts a new undo", s.entry(0, 1)["label"] == "external")
    w.fill(LABEL, "last")
    s.desktop.tray_quit()
    s.check("quitting before autosave keeps the final label", app.exit_code() == 0 and s.entry(0, 1)["label"] == "last")

# Command Status keeps an interval draft until Enter, giving the one-second
# reload time to bring in another program's edit before the draft is saved.
with Session() as s:
    key = dict(key=0, plugin="command-status", settings=dict(command="echo original", interval=30))
    layout = dict(profiles=[dict(name="A", keys=[key])], plugins=[dict(name="command-status")])
    s.save(layout)
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15 and deck.images[0] != deck.images[14])
    w.click_key(0)
    interval = "side/form/option2"
    buttons = "side/actions/buttons"
    w.fill(interval, "20")
    marker = s.folder / "external"
    command = f"/usr/bin/touch {marker}"
    key["settings"]["command"] = command
    s.save(layout)
    assert until(marker.exists)
    w.press("Return")
    settings = lambda: s.entry(0)["settings"]
    s.check("an interval draft preserves a reloaded command", until(lambda: settings()["interval"] == 20)
            and settings()["command"] == command, settings())
    for choice, expected in (("draft", 25), ("file", 45)):
        w.fill(interval, "25" if choice == "draft" else "35")
        changed = s.load()
        changed["profiles"][0]["keys"][0]["settings"]["interval"] = 40 if choice == "draft" else 45
        s.save(changed)
        assert until(lambda: w.place(f"{buttons}/{choice}"))
        w.press("Return")
        time.sleep(.3)
        s.check("Enter cannot overwrite a conflicting file edit", settings()["interval"] in (40, 45))
        w.click_on(f"{buttons}/{choice}")
        s.check(f"conflict choice {choice} is honoured", until(lambda: settings()["interval"] == expected
                and w.place(f"{buttons}/done") is not None), settings())
    w.fill(interval, "15")
    s.save(dict(profiles=[dict(name="A", keys=[])]))
    assert until(lambda: w.place(f"{buttons}/file"))
    w.press("Return")
    s.check("a removed key cannot be recreated by the draft", w.place(f"{buttons}/draft") is None and s.entry(0) is None)
    w.click_on(f"{buttons}/file")
    s.check("using the file leaves the deleted key empty", until(lambda: w.place(interval) is None) and s.entry(0) is None)
