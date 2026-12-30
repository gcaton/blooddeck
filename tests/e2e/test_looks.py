"""Key colours and icons."""
import time

from PIL import Image

from harness import Session, Window, until

SWATCH = "side/form/colors/swatches/color{}"
ICON = "side/form/icons/row0/icon0"
BROWSE, SEARCH = "side/form/icons/browse", "side/head/search"
near = lambda a, b: all(abs(x - y) < 14 for x, y in zip(a, b))

with Session() as s:
    apps = s.folder / "data/icons/hicolor/256x256/apps"
    apps.mkdir(parents=True)
    Image.new("RGBA", (256, 256), (0, 255, 0, 255)).save(apps / "org.example.Green.png")
    (s.folder / "data/applications").mkdir()
    (s.folder / "data/applications/green.desktop").write_text("[Desktop Entry]\nName=Qqgreen\nIcon=org.example.Green\n")
    (s.config.parent / "icons").mkdir()
    Image.new("RGBA", (64, 64), (0, 0, 255, 255)).save(s.config.parent / "icons/qqblue.png")
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "label": "A", "run": ["true"]}, {"key": 6, "color": "#ffcc00"}]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(0.5)

    s.check("any colour in the config shows", near(deck.middle(6), (255, 0xcc, 0)), deck.middle(6))
    w.click_key(6)
    w.click_on(SWATCH.format(6))
    s.check("one click colours a key", until(lambda: (s.entry(6) or {}).get("color") == "#27458f"), s.entry(6))
    s.check("the deck shows it", until(lambda: near(deck.middle(6), (0x27, 0x45, 0x8f))), deck.middle(6))
    deck.hold(6)
    s.check("a held key gets lighter", until(lambda: deck.middle(6)[0] > 60 and deck.middle(6)[2] > 160), deck.middle(6))
    deck.hold()

    w.click_key(0)
    w.click_on(ICON)
    s.check("one click picks a common icon", until(lambda: s.entry(0).get("icon") == "blooddeck:folder"), s.entry(0))
    w.click_on(BROWSE)
    w.fill(SEARCH, "qqgreen")
    time.sleep(0.5)
    w.shot("browse.png")
    w.click_on("side/form/Apps/row0/tile0")
    s.check("an app's icon is found by the app's name and picked", until(lambda: s.entry(0).get("icon") == "org.example.Green"), s.entry(0))
    s.check("the rest of the key is kept", s.entry(0) == {"key": 0, "label": "A", "icon": "org.example.Green", "run": ["true"]}, s.entry(0))
    s.check("the deck shows it", until(lambda: deck.middle(0)[1] > 200), deck.middle(0))
    w.click_on(BROWSE)
    w.fill(SEARCH, "qqblue")
    time.sleep(0.5)
    w.click_on("side/form/Your pictures/row0/tile0")
    s.check("pictures in the config folder are offered", until(lambda: s.entry(0)["icon"] == "icons/qqblue.png"), s.entry(0))
    s.check("and show", until(lambda: deck.middle(0)[2] > 200), deck.middle(0))
    w.click_on(BROWSE)
    time.sleep(1)
    s.check("the open browser settles", (busy := app.ticks(2)) < 30, f"{busy} ticks in 2 s")
    w.click_on("side/head/heading/back")
    time.sleep(0.3)
    w.shot("closed.png")
    w.rename("back")
    s.check("Back goes back to the key", until(lambda: s.entry(0).get("label") == "back"), s.entry(0))
