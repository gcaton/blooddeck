"""Select a desktop launcher and follow or override its icon."""
import time

from PIL import Image

from harness import Session, Window, until

PRESS = "side/form/press"
TARGET = PRESS + "/line/target"
PICK = PRESS + "/apps/pick"
ICONS = "side/form/icons"
USE_APP = ICONS + "/heading/app-icon"

with Session() as s:
    entries = s.folder / "data/applications"
    entries.mkdir()
    icons = s.folder / "data/icons/hicolor/256x256/apps"
    icons.mkdir(parents=True)
    Image.new("RGB", (256, 256), "lime").save(icons / "demo-green.png")
    game = s.folder / "game.png"
    Image.new("RGB", (64, 64), "red").save(game)
    for i in range(12):
        icon = {10: "Icon=demo-missing", 11: "Icon=demo-green"}.get(i, "")
        (entries / f"org.demo.Editor{i:02}.desktop").write_text(
            f"[Desktop Entry]\nType=Application\nName=Qqeditor {min(i, 10):02}\nExec=true\n{icon}\n")
    exported = s.folder / "exported.desktop"
    exported.write_text(f"[Desktop Entry]\nType=Application\nName=My game\nExec=true\nIcon={game}\n")
    (entries / "games").mkdir()
    (entries / "games/org.demo.Play.desktop").symlink_to(exported)
    launched = s.folder / "launched"
    launch = s.folder / "gtk-launch"
    launch.write_text('#!/bin/sh\nprintf "%s" "$1" > "$LAUNCHED"\n')
    launch.chmod(0o755)
    s.env.update(LAUNCHED=str(launched), PATH=f"{s.folder}:{s.env['PATH']}")
    second = ["gtk-launch", "org.demo.Editor11"]
    s.save({"profiles": [{"name": "main", "keys": [
        {"key": 1, "label": "Old", "icon": "blooddeck:app", "run": second},
        {"key": 2, "label": "Plain", "run": second},
    ]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(0.5)
    w.take("app")
    w.shot("apps.png")
    s.check("the unfiltered list runs past the first five launchers", w.place(PICK + "11") is not None)
    w.fill(TARGET, "qqeditor")
    s.check("a broad search can still be scrolled to the end", w.place(PICK + "11") and not w.place(PICK + "12"))
    w.click_on(PICK + "11")
    s.check("the last of two identically named launchers is saved", until(lambda: s.entry(0).get("run") == second), s.entry(0))
    s.check("the selected app supplies its own icon", s.entry(0).get("icon") == "demo-green", s.entry(0))
    s.check("the deck shows the green app icon", until(lambda: deck.middle(0)[1] > 200 and deck.middle(0)[0] < 60), deck.middle(0))
    s.check("the icon is selected in the form", w.place(ICONS + "/row1/icon11/picture") and not w.place(USE_APP))
    w.shot("app-icon.png")
    w.click_key(0)
    w.click_key(0)
    w.rename("Work")
    s.check("changing the label keeps the chosen launcher and icon", s.entry(0)["run"] == second and s.entry(0)["icon"] == "demo-green", s.entry(0))
    deck.tap(0)
    s.check("pressing the key launches that exact ID", until(lambda: launched.exists() and launched.read_text() == second[1]))
    w.click_on(PRESS + "/browse-apps")
    s.check("browse again without clearing the saved app", w.place(PICK + "11") and s.entry(0)["run"] == second)
    w.fill(TARGET, "demo.editor07")
    w.click_on(PICK + "0")
    s.check("desktop IDs find apps too", until(lambda: s.entry(0).get("run") == ["gtk-launch", "org.demo.Editor07"]), s.entry(0))
    s.check("an app without an icon gets the default", s.entry(0).get("icon") == "blooddeck:app", s.entry(0))
    w.fill(TARGET, "games-org.demo.play.desktop")
    # Typing can still be reaching the window. Inspect both rows in the same frame.
    def one_match():
        first, second_row = w.places(PICK + "0", PICK + "1")
        return first and not second_row

    s.check("a full desktop ID finds a nested exported launcher", until(one_match))
    w.press("Return")
    s.check("a unique desktop ID can be entered directly", until(lambda: s.entry(0).get("run") == ["gtk-launch", "games-org.demo.Play"]), s.entry(0))
    s.check("typing picks up the app's picture file", s.entry(0).get("icon") == str(game) and until(lambda: deck.middle(0)[0] > 200 and deck.middle(0)[1] < 60), s.entry(0))
    w.click_on(ICONS + "/row0/icon0")
    s.check("a manual icon replaces the app icon", until(lambda: s.entry(0).get("icon") == "blooddeck:folder"), s.entry(0))
    w.click_key(0)
    w.click_key(0)
    w.fill(TARGET, "demo.editor11")
    w.click_on(PICK + "0")
    s.check("switching apps keeps that choice", until(lambda: s.entry(0).get("run") == second and s.entry(0).get("icon") == "blooddeck:folder"), s.entry(0))
    w.shot("override.png")
    w.click_on(USE_APP)
    s.check("Use app icon restores the app picture", until(lambda: s.entry(0).get("icon") == "demo-green" and deck.middle(0)[1] > 200 and deck.middle(0)[0] < 60), s.entry(0))
    w.fill(TARGET, "demo.editor10")
    w.click_on(PICK + "0")
    s.check("a missing picture falls back to the default", until(lambda: s.entry(0).get("icon") == "blooddeck:app"), s.entry(0))
    w.click_key(0)
    w.click_key(0)
    s.check("a missing picture is not offered as a replacement", not w.place(USE_APP))
    w.fill(TARGET, "demo.editor11")
    w.click_on(PICK + "0")
    s.check("the fallback still follows the next app", until(lambda: s.entry(0).get("icon") == "demo-green"), s.entry(0))

    for key in (1, 2):
        before = s.entry(key)
        w.click_key(key)
        s.check("opening an existing launcher leaves it alone", s.entry(key) == before and w.place(USE_APP))
        w.click_on(USE_APP)
        s.check("an existing launcher can adopt its app icon", until(lambda: s.entry(key) == {**before, "icon": "demo-green"}), s.entry(key))
        w.click_on("deck/top/undo-cell/undo")
        s.check("Undo restores the old picture choice", until(lambda: s.entry(key) == before), s.entry(key))
