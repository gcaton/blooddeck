"""Settings and about: brightness, start at login, links, and what the app says about itself."""
import pathlib
import re
import time
import xml.etree.ElementTree as ET

from harness import GLib, Session, Window, until

top = pathlib.Path(__file__).parents[2]
packaging = top / "packaging"
metadata = ET.parse(packaging / "io.github.gcaton.blooddeck.metainfo.xml")


def versions():
    """The version in each place that has one."""
    return {
        "package.blood": re.search(r'version: "([^"]+)"', (top / "package.blood").read_text())[1],
        "about.blood": re.search(r'VERSION: str = "([^"]+)"', (top / "src/app/about.blood").read_text())[1],
        "metainfo": metadata.find("releases/release").get("version"),
    }


with Session() as s:
    version = versions()
    s.check("every file has the same version", len(set(version.values())) == 1, version)
    # Check the release links before the tag exists, without needing GitHub.
    images = metadata.findall("screenshots/screenshot")
    s.check("the listing has a default screenshot", images and images[0].get("type") == "default")
    for shot in images:
        url = shot.findtext("image")
        name = pathlib.Path(url).name
        s.check(f"{name} has a caption and ships in this release", shot.findtext("caption") and
                url == f"https://raw.githubusercontent.com/gcaton/blooddeck/v{version['metainfo']}/packaging/{name}" and
                (packaging / name).is_file())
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
    launcher = packaging / metadata.findtext("launchable")
    wm_class = w.xprop("-id", hex(w.id), "WM_CLASS").split('"')[-2]
    s.check("the launcher matches the mapped X window", f"StartupWMClass={wm_class}" in launcher.read_text().splitlines(), wm_class)

    assert until(lambda: s.desktop.tray_items)
    props, = s.desktop._call(s.desktop.tray_items[-1], "/StatusNotifierItem", "org.freedesktop.DBus.Properties",
                             "GetAll", GLib.Variant("(s)", ("org.kde.StatusNotifierItem",))).unpack()
    s.check("the tray uses the launcher icon", props["IconName"] == "io.github.gcaton.blooddeck")
    sizes = [w for w, h, pixels in props["IconPixmap"] if w == h and len(pixels) == w * h * 4]
    s.check("the tray also has pixels for uninstalled builds", sizes == [16, 22, 24, 32, 48, 64], sizes)
    for prop in ("IconName", "IconPixmap"):
        value, = s.desktop._call(s.desktop.tray_items[-1], "/StatusNotifierItem", "org.freedesktop.DBus.Properties",
                                 "Get", GLib.Variant("(ss)", ("org.kde.StatusNotifierItem", prop))).unpack()
        s.check("the tray can also request just " + prop, value == props[prop])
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
    s.check("autostart uses the same icon", f'Icon={props["IconName"]}' in entry.read_text().splitlines())
    w.click_on("side/form/login/segments/pick0")
    s.check("until asked not to", until(lambda: not entry.exists()))

    text = lambda: opened.read_text().split() if opened.exists() else []
    w.click_on("side/form/folder")
    s.check("the config folder opens", until(lambda: text() == [str(s.config.parent)]), text())
    w.click_on("side/form/about/links/source")
    source = "https://github.com/gcaton/blooddeck"
    s.check("the source code opens", until(lambda: text()[1:] == [source]), text())
    w.click_on("side/form/about/credits")
    credits = "THIRD-PARTY-NOTICES.md"
    s.check("credits open the notices in this repository", (top / credits).is_file() and
            until(lambda: text()[2:] == [f"{source}/blob/main/{credits}"]), text())
    w.shot("later.png")

    w.close()
    s.check("the window closes to the tray", until(lambda: not w.find()))
    s.desktop.tray_pick(3)
    s.check("the tray opens it on the settings", until(w.find))
    time.sleep(0.4)
    w = Window(s, app)
    w.shot("tray.png")
    w.click_on("side/form/about/links/source")
    s.check("which are showing", until(lambda: text()[3:] == [source]), text())
    s.check("still running", app.alive())
