"""Settings and about: brightness, start at login, links, and what the app says about itself."""
import pathlib
import re
import time

from harness import Session, Window, until

def versions():
    """The version in each place that has one."""
    top = pathlib.Path(__file__).parents[2]
    places = {"package.blood": r'version: "([^"]+)"', "src/app/about.blood": r'VERSION: str = "([^"]+)"',
              "packaging/io.github.gcaton.blooddeck.metainfo.xml": r'<release version="([^"]+)"'}
    return {place: re.search(pattern, (top / place).read_text())[1] for place, pattern in places.items()}


with Session() as s:
    s.check("every file has the same version", len(set(versions().values())) == 1, versions())
    # Stands in for the real one, which would open a browser.
    tools, opened = s.folder / "tools", s.folder / "opened"
    tools.mkdir()
    (tools / "xdg-open").write_text(f'#!/bin/sh\necho "$1" >> {opened}\n')
    (tools / "xdg-open").chmod(0o755)
    s.env["PATH"] = f"{tools}:{s.env['PATH']}"
    keys = [{"key": 0, "label": "a"}]
    s.save({"profiles": [{"name": "main", "keys": keys}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    s.check("nothing is saved unasked", "brightness" not in s.load())

    w.click_on("deck/top/settings")
    time.sleep(0.3)
    w.click_on("side/form/model/brightness")
    s.check("a brightness that is picked is saved", until(lambda: 40 <= s.load().get("brightness", 0) <= 60), s.load())
    s.check("and nothing else changes", s.load()["profiles"][0]["keys"] == keys, s.load())
    w.shot("settings.png")

    entry = s.folder / "config/autostart/blooddeck.desktop"
    s.check("it doesn't start at login by itself", not entry.exists())
    w.click_on("side/form/login/segments/pick1")
    s.check("it starts at login once asked", until(entry.exists))
    w.click_on("side/form/login/segments/pick0")
    s.check("until asked not to", until(lambda: not entry.exists()))

    text = lambda: opened.read_text().split() if opened.exists() else []
    w.click_on("side/form/folder")
    s.check("the config folder opens", until(lambda: text() == [str(s.config.parent)]), text())
    w.click_on("side/form/about/links/source")
    s.check("the source code opens", until(lambda: len(text()) == 2 and text()[1].startswith("https://")), text())
    w.shot("later.png")

    w.close()
    s.check("the window closes to the tray", until(lambda: not w.find()))
    s.desktop.tray_pick(3)
    s.check("the tray opens it on the settings", until(w.find))
    time.sleep(0.4)
    w = Window(s, app)
    w.shot("tray.png")
    w.click_on("side/form/about/links/source")
    s.check("which are showing", until(lambda: len(text()) == 3), text())
    s.check("still running", app.alive())
