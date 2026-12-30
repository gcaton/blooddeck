"""Only private stand-ins for systemd and the notification settings."""
import io
import time
from pathlib import Path

from PIL import Image

from harness import Session, Window, until


def is_green(deck, key):
    r, g, b = Image.open(io.BytesIO(deck.images[key])).convert("RGB").getpixel((4, 4))
    return g > 90 and g > 2 * max(r, b)


with Session() as s:
    tools = s.folder / "tools"
    tools.mkdir()
    enabled = tools / "banners"
    enabled.write_text("true\n")
    log = tools / "calls"
    log.touch()
    pid = tools / "pid"
    for name, command in {
        "gsettings": """
[ "$2 $3" = 'org.gnome.desktop.notifications show-banners' ] || exit 2
if [ "$1" = get ]; then /bin/cat "$TOOLS/banners"; else echo "$4" > "$TOOLS/banners"; fi
""",
        "systemd-inhibit": """
[ "$1" = '--what=idle:sleep' ] || exit 2
echo $$ > "$TOOLS/pid"
exec /bin/cat
""",
    }.items():
        f = tools / name
        f.write_text('#!/bin/sh\necho "$*" >> "$TOOLS/calls"\n' + command)
        f.chmod(0o755)
    s.env.update(TOOLS=str(tools), PATH=f"{tools}:{s.env['PATH']}")
    s.save(dict(profiles=[dict(name="main", keys=[
        dict(key=0, plugin="desktop", color_on="#0d7830", settings=dict(does="quiet")),
        dict(key=1, plugin="desktop", color_on="#0d7830", settings=dict(does="awake")),
        dict(key=2, plugin="desktop", color_off="#0d7830", settings=dict(does="brightness", way="pair", percent=65, evening=20)),
        dict(key=3, profile="away")]), dict(name="away", keys=[dict(key=3, profile="main")])],
        plugins=[dict(name="desktop")]))
    deck, app = s.plug_in(), s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.drawn) == 15 and "get org.gnome" in log.read_text())
    time.sleep(.4)
    s.check("no desktop writes on start", not pid.exists() and "set org.gnome" not in log.read_text())
    before = deck.images[0]
    deck.tap(0)
    s.check("turn off banners", until(lambda: enabled.read_text().strip() == "false" and deck.images[0] != before))
    s.check("quiet has its own colour", until(lambda: is_green(deck, 0)))
    enabled.write_text("true\n")
    s.check("follow a change on the desktop", until(lambda: deck.images[0] == before))
    deck.tap(2)
    s.check("day brightness saved", until(lambda: s.load().get("brightness") == 65))
    s.check("the day key uses the default colour", not is_green(deck, 2))
    deck.tap(2)
    s.check("evening brightness saved", until(lambda: s.load().get("brightness") == 20))
    s.check("evening uses the second colour", until(lambda: is_green(deck, 2)))
    deck.tap(1)
    assert until(pid.exists)
    running = lambda: Path("/proc", pid.read_text().strip()).exists()
    s.check("sleep inhibition stays in place", running())
    s.check("keep awake shows the current state", until(lambda: is_green(deck, 1)))
    deck.tap(1)
    s.check("another press releases it", until(lambda: not running()))
    s.check("keep awake returns to the default colour", until(lambda: not is_green(deck, 1)))
    previous = pid.read_text()
    deck.tap(1)
    s.check("it starts again", until(lambda: pid.read_text() != previous and running()))
    deck.tap(3)
    s.check("a hidden control leaves no inhibitor behind", until(lambda: not running()))
    time.sleep(.3)
    old = log.read_text()
    time.sleep(2.2)
    s.check("no polling on a hidden profile", log.read_text() == old)
    deck.tap(3)
    deck.tap(1)
    s.check("control works on return", until(running))
    s.desktop.tray_quit()
    s.check("quitting releases the lock", until(lambda: not app.alive() and not running()))
