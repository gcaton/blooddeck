"""Bing, GNOME and KDE are all private stand-ins. No real wallpaper changes."""
import io
import json
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

from PIL import Image

from harness import Session, Window, until

PLUGIN = "bing-wallpaper"
ORIGIN = "https://www.bing.com"
FEED = ORIGIN + "/HPImageArchive.aspx?format=js&idx=0&n=8"


with Session() as s:
    tools = s.folder / "tools"
    tools.mkdir()
    calls = tools / "calls"
    calls.touch()
    # All host commands are intercepted, including after a restart.
    for name in ("curl", "gsettings", "plasma-apply-wallpaperimage", "busctl", "kscreen-doctor", "xrandr"):
        tool = tools / name
        tool.write_text('''#!/usr/bin/python3
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlparse

tool = Path(sys.argv[0])
folder = tool.parent
args = sys.argv[1:]
with (folder / "calls").open("a") as log:
    print(json.dumps([tool.name, *args]), file=log)
if tool.name == "curl":
    if (folder / "stall").exists():
        import signal
        (folder / "waiting").touch()
        signal.pause()
    assert args[0] == "-q" and "--max-filesize" in args and "=https" in args
    assert "--location" not in args and "-L" not in args and "%{http_code}" in args
    url = urlparse(args[-1])
    assert url.netloc == "www.bing.com" and url.scheme == "https"
    q = parse_qs(url.query)
    if url.path == "/HPImageArchive.aspx":
        data = (folder / q.get("mkt", ["auto"])[0]).read_bytes()
    else:
        assert url.path == "/th" and list(q) == ["id"]
        filename = folder / q["id"][0]
        if not filename.exists():
            sys.exit(22)
        data = filename.read_bytes()
    sys.stdout.buffer.write(data + b"200")
elif tool.name == "busctl":
    assert args[-4:] == ["org.gnome.Mutter.DisplayConfig", "/org/gnome/Mutter/DisplayConfig",
                         "org.gnome.Mutter.DisplayConfig", "GetCurrentState"]
    width, height = (5120, 2160) if (folder / "large").exists() else (1920, 1080)
    modes = [["id", width, height, 60, 1.25, [], {"is-current":{"type":"b", "data":True}}]]
    print(json.dumps({"data":[0, [[[], modes, {}]], [], {}]}))
elif tool.name == "kscreen-doctor":
    assert args == ["-j"]
    print(json.dumps({"outputs":[{"currentModeId":"1","enabled":True,"scale":2,
                                  "modes":[{"id":"1","size":{"width":3840,"height":2160}}]}]}))
elif tool.name == "xrandr":
    sys.exit(1)
elif tool.name == "gsettings":
    assert args[1] == "org.gnome.desktop.background"
    if args[0] == "list-keys":
        print("picture-uri\\npicture-uri-dark")
    elif (folder / "fail").exists():
        sys.exit(3)
''')
        tool.chmod(0o755)
    data = s.folder / "data #1"
    data.mkdir()
    s.env.update(PATH=f"{tools}:{s.env['PATH']}", XDG_DATA_HOME=str(data))
    album = data / "blooddeck/wallpapers"
    history = album / "recent.json"
    first, second, other = ["OHR." + name + "_1920x1080.jpg" for name in ("Koala_EN-AU1", "Reef_EN-AU2", "Coast_ROW3")]
    for name, color in [(first, "red"), (second, "green"), (other, "blue")]:
        Image.new("RGB", (1920, 1080), color).save(tools / name, progressive=name == second)

    def uhd(name):
        return name.replace("_1920x1080.jpg", "_UHD.jpg")

    Image.new("RGB", (3840, 2160), "green").save(tools / uhd(second))
    (tools / uhd(first)).write_bytes((tools / first).read_bytes())  # wrong size despite a successful request

    def entry(name):
        return dict(url="/th?id=" + name + "&rf=LaDigue.jpg&pid=hp", wp=True, copyright="A beach (© Photographer)")

    (tools / "en-AU").write_text(json.dumps(dict(images=[
        dict(url="https://example.com/bad", wp=True), dict(entry(other), wp=False),
        entry(first), entry(first), entry(second)])))
    (tools / "auto").write_text(json.dumps(dict(images=[entry(other)])))
    (tools / "nl-NL").write_text(json.dumps(dict(images=[entry("OHR.Bad.jpg")])))
    (tools / "OHR.Bad.jpg").write_text("not a picture")

    def runs(cmd):
        return [a[1:] for line in calls.read_text().splitlines() if (a := json.loads(line))[0] == cmd]

    def current():
        return json.loads(history.read_text())[0]["id"] if history.exists() else ""

    s.save(dict(profiles=[dict(name="main", keys=[
        dict(key=0, plugin=PLUGIN), dict(key=1, plugin=PLUGIN),
        dict(key=2, plugin=PLUGIN, settings=dict(region="custom", market="nl-NL")),
        dict(key=3, plugin=PLUGIN, settings=dict(region="en-AU&n=12")),
    ])], plugins=[dict(name=PLUGIN)]))
    deck, app = s.plug_in(), s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15)
    w.click_key(0)
    w.pick("side/form/option0", 1)
    s.check("the editor saves the selected region", until(lambda: s.entry(0).get("settings", {}).get("region") == "en-AU"))
    deck.tap(3)
    s.check("appearance, region edits and invalid settings never contact Bing", not calls.read_text())
    initial = deck.images[0]
    deck.tap(0)
    s.check("first press gets the requested region and first eligible image",
            until(lambda: current() == first) and [a[-1] for a in runs("curl")] == [FEED + "&mkt=en-AU", ORIGIN + "/th?id=" + first])
    assert until(lambda: len(runs("gsettings")) == 3)
    light, dark = runs("gsettings")[1:]
    path = Path(unquote(urlparse(light[-1]).path))
    s.check("GNOME light and dark settings get the same escaped URI to a private full-size JPEG",
            light[2] == "picture-uri" and dark[2] == "picture-uri-dark" and dark[-1] == light[-1] and
            "%20%231" in light[-1] and path.parent == album and not path.stat().st_mode & 0o077 and
            path.read_bytes() == (tools / first).read_bytes())
    s.check("the key gets a thumbnail and the editor shows its credit",
            until(lambda: deck.images[0] != initial and w.place("side/form/credit")))
    key = "deck/middle/plate/grid/row0/cell0/key0"

    def wide_photo():
        cell, image, caption = w.places(key, key + "/face/icon", key + "/face/label")
        if not image or not caption or abs(image[2] - cell[2]) > 1:
            return False
        picture = Image.open(io.BytesIO(deck.images[0])).convert("RGB").transpose(Image.Transpose.ROTATE_180)
        return (abs(image[3] - cell[2] * 9 / 16) < 1 and image[1] + image[3] < caption[1]
                and all(picture.getpixel((x, y))[0] > 200 for x in (3, 68) for y in (5, 35))
                and picture.getpixel((4, 54))[0] < 150
                and any(min(picture.getpixel((x, y))) > 170 for x in range(16, 56) for y in range(46, 68)))

    s.check("the landscape spans the window and deck key with the counter below", until(wide_photo))
    w.shot("wallpaper.png")
    before = deck.images[0]
    (tools / "large").touch()
    deck.tap(1)
    s.check("automatic omits the market and keeps a separate cycle",
            until(lambda: current() == other) and runs("curl")[-3][-1] == FEED and deck.images[0] == before)
    s.check("switching to a 5K display requests UHD, then falls back when unavailable",
            [a[-1] for a in runs("curl")[-2:]] == [ORIGIN + "/th?id=" + uhd(other), ORIGIN + "/th?id=" + other])
    (tools / "large").unlink()
    deck.tap(2)
    s.check("a broken JPEG cannot replace the desktop", until(lambda: len(runs("curl")) == 7)
            and current() == other and len(runs("gsettings")) == 6)
    (tools / "fail").touch()
    deck.tap(0)
    s.check("a failed desktop command does not advance", until(lambda: len(runs("gsettings")) == 8) and current() == other)
    (tools / "fail").unlink()
    deck.tap(0)
    s.check("the next press retries the same older photo", until(lambda: current() == second) and
            runs("curl")[-1][-1] == runs("curl")[-2][-1] == ORIGIN + "/th?id=" + second)
    downloaded = runs("curl")
    deck.tap(0)
    s.check("wraparound reuses the cached full photo and feed", until(lambda: current() == first)
            and runs("curl") == downloaded and runs("gsettings")[-1] == dark)
    w.pick("side/form/option0", 16)
    w.fill("side/form/option1", "nl-NL")
    w.press("Return")
    s.check("Other accepts a custom market without downloading on edit",
            until(lambda: s.entry(0)["settings"].get("market") == "nl-NL") and runs("curl") == downloaded)
    w.pick("side/form/option0", 1)
    assert until(lambda: s.entry(0)["settings"].get("region") == "en-AU")
    s.desktop.tray_quit()
    assert app.exit_code() == 0
    s.env["XDG_CURRENT_DESKTOP"] = "KDE"
    seen = deck.drawn[0]
    app = s.start("--hidden")
    # The app draws the bare key first, then the regional caption from the plugin.
    assert until(lambda: deck.drawn[0] >= seen + 2)
    deck.tap(0)
    s.check("Plasma continues the cycle and upgrades an old HD cache entry after a restart",
            until(lambda: current() == second) and Path(runs("plasma-apply-wallpaperimage")[-1][0]).read_bytes() == (tools / uhd(second)).read_bytes()
            and [a[-1] for a in runs("curl")[len(downloaded):]] == [FEED + "&mkt=en-AU", ORIGIN + "/th?id=" + uhd(second)]
            and len(json.loads(history.read_text())) == 3 and not runs("xrandr"))
    deck.tap(0)
    s.check("a mislabelled UHD response leaves the cached original in use",
            until(lambda: current() == first) and runs("curl")[-1][-1] == ORIGIN + "/th?id=" + uhd(first)
            and Path(runs("plasma-apply-wallpaperimage")[-1][0]) == path)
    downloaded = runs("curl")
    deck.tap(0)
    s.check("cycling back to an upgraded wallpaper reuses the UHD file",
            until(lambda: current() == second) and runs("curl") == downloaded)
    (tools / "stall").touch()
    deck.tap(1)
    assert until((tools / "waiting").exists)
    s.desktop.tray_quit()
    s.check("quitting during a download stops curl and leaves the wallpaper alone",
            app.exit_code() == 0 and until(lambda: not s.processes(str(tools / "curl")), 2) and current() == second)
    (tools / "stall").unlink()
    s.env["XDG_CURRENT_DESKTOP"] = "GNOME"
    app = s.start()
    w = Window(s, app)
    w.click_key(0)
    w.pick("side/form/option2", 2)
    s.check("daily mode fetches a fresh feed and sets its newest eligible wallpaper",
            until(lambda: current() == first) and s.entry(0)["settings"]["schedule"] == "daily"
            and runs("curl")[-1][-1] == FEED + "&mkt=en-AU" and json.loads(history.read_text())[0]["day"] > 0)
    deck.tap(0)
    s.check("manual advance still works with daily mode", until(lambda: current() == second))
    s.desktop.tray_quit()
    assert app.exit_code() == 0
    before = calls.read_text()
    app = s.start()
    w = Window(s, app)
    w.click_key(0)
    s.check("restarting on the same day restores the preview and honours the manual choice",
            until(lambda: w.place("side/form/credit")) and calls.read_text() == before and current() == second)
    w.pick("side/form/option2", 1)
    w.fill("side/form/option3", "1")
    w.press("Return")
    assert until(lambda: s.entry(0)["settings"].get("minutes") == 1)
    s.desktop.tray_quit()
    assert app.exit_code() == 0
    config = s.load()
    config["profiles"].insert(0, dict(name="empty", keys=[]))
    s.save(config)
    recent = json.loads(history.read_text())
    recent[0]["at"] = int(time.time()) - 56
    history.write_text(json.dumps(recent))
    app = s.start("--hidden")
    assert until(lambda: s.processes("--plugin bing-wallpaper"))
    s.check("the interval survives a restart and rotates even on a profile without a Bing key",
            calls.read_text() == before and until(lambda: current() == first, 8)
            and len(calls.read_text().splitlines()) == len(before.splitlines()) + 5)
