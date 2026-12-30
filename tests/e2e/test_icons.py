"""Icons from picture files and installed apps."""
import subprocess
import time

from PIL import Image

from harness import APP, KEYS, Session, until


def config(first):
    keys = [{"key": 0, "label": "App", "icon": first}, {"key": 1, "icon": "org.example.Green"}, {"key": 3, "label": "Wide", "icon": "wide.png"},
            {"key": 4, "label": "A long label here", "icon": "org.example.Red"}, {"key": 5, "label": "Plain"}, {"key": 6, "label": "Broken", "icon": "nope"}]
    return {"profiles": [{"name": "main", "keys": keys}]}


with Session() as s:
    apps = s.folder / "data/icons/hicolor/256x256/apps"
    apps.mkdir(parents=True)
    Image.new("RGBA", (256, 256), (255, 0, 0, 255)).save(apps / "org.example.Red.png")
    Image.new("RGBA", (256, 256), (0, 255, 0, 255)).save(apps / "org.example.Green.png")
    Image.new("RGBA", (200, 100), (0, 0, 255, 255)).save(s.config.with_name("wide.png"))
    s.save(config("org.example.Red"))
    deck = s.plug_in()
    app = s.start("--hidden")
    s.check("every key is drawn", until(lambda: len(deck.images) == KEYS), sorted(deck.images))
    r, g, b = deck.middle(1)
    s.check("an app's icon is found by name", g > 200 and r < 60 and b < 60, (r, g, b))
    plain, broken = deck.images[5], deck.images[6]
    s.check("a missing icon leaves the label", broken != plain and app.alive())
    before = deck.images[0]
    s.save(config("wide.png"))
    s.check("changing an icon redraws", until(lambda: deck.images[0] != before))

    resident = lambda: int(open(f"/proc/{app.pid}/statm").read().split()[1]) * 4 // 1024
    memory, files = resident(), sum(app.open_files().values())
    for i in range(6):
        drawn = deck.drawn[0]
        s.save(config(["org.example.Red", "wide.png"][i % 2]))
        until(lambda: deck.drawn[0] > drawn)
    time.sleep(0.5)
    s.check("reloading leaks nothing", app.alive() and resident() < memory + 20 and sum(app.open_files().values()) <= files, f"{memory} -> {resident()} MB")
    app.process.terminate()
    s.check("stops on SIGTERM", app.exit_code() == 0, app.process.poll())
    picture = s.folder / "window.png"
    # With a tray icon, the end of rendering would hide the window instead of quitting.
    env = {k: v for k, v in s.env.items() if k != "DBUS_SESSION_BUS_ADDRESS"}
    done = subprocess.run([APP, "--headless-render", picture, "--frames", "8"], env=env, timeout=20, capture_output=True, text=True)
    s.check("the window draws them too", done.returncode == 0 and picture.exists(), done.stderr)
