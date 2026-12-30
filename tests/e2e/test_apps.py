"""Browse past the first few launchers and save the selected desktop ID."""
import time

from harness import Session, Window, until

PRESS = "side/form/press"
TARGET = PRESS + "/line/target"
PICK = PRESS + "/apps/pick"

with Session() as s:
    entries = s.folder / "data/applications"
    entries.mkdir()
    for i in range(12):
        (entries / f"org.demo.Editor{i:02}.desktop").write_text(
            f"[Desktop Entry]\nType=Application\nName=Qqeditor {min(i, 10):02}\nExec=true\n")
    exported = s.folder / "exported.desktop"
    exported.write_text("[Desktop Entry]\nType=Application\nName=My game\nExec=true\n")
    (entries / "games").mkdir()
    (entries / "games/org.demo.Play.desktop").symlink_to(exported)
    launched = s.folder / "launched"
    launch = s.folder / "gtk-launch"
    launch.write_text('#!/bin/sh\nprintf "%s" "$1" > "$LAUNCHED"\n')
    launch.chmod(0o755)
    s.env.update(LAUNCHED=str(launched), PATH=f"{s.folder}:{s.env['PATH']}")
    s.save({"profiles": [{"name": "main", "keys": []}]})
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
    second = ["gtk-launch", "org.demo.Editor11"]
    s.check("the last of two identically named launchers is saved", until(lambda: s.entry(0).get("run") == second), s.entry(0))
    w.click_key(0)
    w.click_key(0)
    w.rename("Work")
    s.check("changing the label keeps the chosen launcher", s.entry(0)["run"] == second, s.entry(0))
    deck.tap(0)
    s.check("pressing the key launches that exact ID", until(lambda: launched.exists() and launched.read_text() == second[1]))
    w.click_on(PRESS + "/browse-apps")
    s.check("browse again without clearing the saved app", w.place(PICK + "11") and s.entry(0)["run"] == second)
    w.fill(TARGET, "demo.editor07")
    w.click_on(PICK + "0")
    s.check("desktop IDs find apps too", until(lambda: s.entry(0).get("run") == ["gtk-launch", "org.demo.Editor07"]), s.entry(0))
    w.fill(TARGET, "games-org.demo.play.desktop")
    s.check("a full desktop ID finds a nested exported launcher", w.place(PICK + "0") and not w.place(PICK + "1"))
    w.press("Return")
    s.check("a unique desktop ID can be entered directly", until(lambda: s.entry(0).get("run") == ["gtk-launch", "games-org.demo.Play"]), s.entry(0))
