"""Plugins: settings, icons, crashes, bad behaviour and shutdown."""
import io
import json
import os
import signal
import time

from PIL import Image

from harness import COUNTER, PLUGIN, Session, until

with Session() as s:
    log = lambda name: s.folder / f"{name}.log"
    script = lambda mode: ["python3", str(PLUGIN), mode, str(log(mode))]
    red, green, orange = s.folder / "red.png", s.folder / "green.png", s.config.with_name("orange.png")
    for path, colour in ((red, (255, 0, 0)), (green, (0, 255, 0)), (orange, (255, 128, 0))):
        Image.new("RGB", (64, 64), colour).save(path)
    config = {
        "profiles": [{"name": "main", "keys": [
            {"key": 0, "label": "C", "plugin": "counter", "settings": {"step": 5}},
            {"key": 1, "plugin": "icon", "icon": "orange.png", "settings": {"a": [1]}, "color_on": "#ffffff", "color_off": "#240015"},
            {"key": 2, "plugin": "garbage"},
            {"key": 3, "label": "no"}]}],
        "plugins": [
            {"name": "counter", "run": [str(COUNTER)]},
            {"name": "icon", "run": script("icon")},
            {"name": "garbage", "run": script("garbage")},
            {"name": "crash", "run": ["sh", "-c", f"date +%s.%N >> {log('crash')}; exit 1"]},
            {"name": "gone", "run": ["/nope/x"]}]}
    s.save(config)
    deck = s.plug_in()
    app = s.start("--hidden")

    def ask(**message):
        """Has the icon plugin send `message`."""
        s.folder.joinpath("icon.log.do").write_text(json.dumps(message))
        deck.tap(1)
        time.sleep(0.3)

    close_to = lambda key, colour: max(abs(a - b) for a, b in zip(deck.middle(key), colour)) < 30
    until(lambda: log("icon").exists() and "appear" in log("icon").read_text())
    time.sleep(1)
    s.check("settings are passed on", '"keys":[{"key":1,"settings":{"a":[1]}}]' in log("icon").read_text())
    s.check("the config's icon shows first", close_to(1, (255, 128, 0)), deck.middle(1))
    ask(event="set_icon", key=1, icon=str(red))
    s.check("a plugin's icon shows", close_to(1, (255, 0, 0)), deck.middle(1))
    Image.new("RGB", (64, 64), (0, 0, 255)).save(red)
    ask(event="set_icon", key=1, icon=str(red))
    s.check("a changed file is read again", close_to(1, (0, 0, 255)), deck.middle(1))
    before = deck.images[3]
    ask(event="set_icon", key=3, icon=str(green))
    s.check("another key is refused", deck.images[3] == before)
    ask(event="set_icon", key=1, icon="")
    s.check("an empty name brings back the config's icon", close_to(1, (255, 128, 0)), deck.middle(1))
    ask(event="set_icon", key=1, icon="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 9 9'><rect width='9' height='9' fill='currentColor'/></svg>")
    corner = Image.open(io.BytesIO(deck.images[1])).convert("RGB").getpixel((3, 3))
    s.check("a drawing fills the key, in white on a dark one", min(corner) > 215, corner)
    ask(event="set_icon", key=1, icon="<svg oops")
    s.check("a broken drawing changes nothing", close_to(1, (245, 245, 245)) and app.alive(), deck.middle(1))
    ask(event="set_reading", key=1, reading=dict(name="Power", value="On", percent=0, on=True))
    s.check("a state message alone retints an existing drawing", close_to(1, (24, 24, 27)), deck.middle(1))
    ask(event="set_reading", key=1, reading=dict(name="Power", value="Off", percent=0, on=False))
    s.check("an external plugin can report both states", close_to(1, (245, 245, 245)), deck.middle(1))
    ask(event="set_icon", key=1, icon=str(green))

    deck.tap(0)
    counted = deck.images[0]
    old = s.processes(str(COUNTER))[0]
    os.kill(old, signal.SIGKILL)
    new = until(lambda: [p for p in s.processes(str(COUNTER)) if p != old])
    s.check("a killed plugin is started again", len(new) == 1)
    s.check("and shows its saved count", until(lambda: deck.images[0] == counted))
    s.check("which is in the config", s.entry(0)["settings"] == {"step": 5, "count": 5}, s.entry(0))
    os.kill(min(s.processes("plugin.py icon")), signal.SIGKILL)
    s.check("a dead plugin's icon goes away", until(lambda: close_to(1, (255, 128, 0)), 2), deck.middle(1))
    times = lambda name: [float(line.split()[-1]) for line in log(name).read_text().splitlines()]
    s.check("a misbehaving plugin is replaced", until(lambda: len(times("garbage")) >= 2) and len(s.processes("plugin.py garbage")) <= 2)
    until(lambda: len(times("crash")) >= 4, 15)
    t = times("crash")
    gaps = [round(b - a, 1) for a, b in zip(t, t[1:])]
    s.check("waits grow after each crash", 1 <= gaps[0] and 2 <= gaps[1] and 4 <= gaps[2], gaps)

    config["plugins"] = config["plugins"][:1]
    config["profiles"][0]["keys"] = config["profiles"][0]["keys"][:1]
    s.save(config)
    s.check("removed plugins stop, with what they started", until(lambda: not s.processes("plugin.py")), s.processes("plugin.py"))
    s.check("no zombies", until(lambda: not app.zombies()), app.zombies())
    s.check("little work while idle", (busy := app.ticks(4)) < 20, f"{busy} ticks in 4 s")
    s.desktop.tray_quit()
    s.check("Quit in the tray ends the app", app.exit_code() == 0, app.process.poll())
    s.check("and its plugins", until(lambda: not s.processes(str(COUNTER))))
    s.check("the log says why", "Quit was chosen in the tray menu" in app.log.read_text())
