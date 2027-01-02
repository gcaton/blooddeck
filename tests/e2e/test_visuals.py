"""A profile filled by a visual. The test joins the socket in place of the helper, so no sound is involved."""
import contextlib
import io
import json
import os
import signal
import socket
import subprocess
import sys
import time

from PIL import Image

from harness import MK2, Model, Session, Window, until

XL = Model("006c", 8, 4, 96, "modern")
TRAIL, CREST = bytes.fromhex("315bea"), bytes.fromhex("bc81cf")  # the spectrum palette


class Helper:
    """Says it is the music helper."""

    def __init__(self, session):
        path = session.folder / "run/test.sock"
        self.socket = socket.socket(socket.AF_UNIX)
        assert until(lambda: self.socket.connect_ex(str(path)) == 0), "the app has no socket"
        self.socket.setblocking(False)
        self.data = b""
        self.views = []
        self.closed = False
        self.send(dict(event="hello", name="visual:music", contexts=True, parts=True))

    def send(self, *messages):
        self.socket.setblocking(True)
        self.socket.sendall(b"".join(json.dumps(m).encode() + b"\n" for m in messages))
        self.socket.setblocking(False)

    def frame(self, *values, **more):
        self.send(*(dict(event="set_frame", values=v, **more) for v in values))

    def told(self):
        """The settings of every view so far, None for a view without any."""
        try:
            while data := self.socket.recv(65536):
                self.data += data
            self.closed = True
        except BlockingIOError:
            pass
        *lines, self.data = self.data.split(b"\n")
        self.views += [m.get("settings") for m in map(json.loads, lines) if m["event"] == "appear"]
        return self.views


def replace_helper(s):
    """Moves the app's socket to where only this test looks, so that the real helper can't connect."""
    path = s.folder / "run/blooddeck.sock"
    assert until(path.exists), "the app has no socket"
    path.rename(path.with_name("test.sock"))
    # It may have been quicker than us.
    for pid in s.processes("--plugin visual:music"):
        with contextlib.suppress(ProcessLookupError):
            os.kill(pid, signal.SIGKILL)


def segment(session, picture, key):
    """Whether the lowest segment of the middle bar has the colour that belongs there."""
    m = session.model
    rows = m.rows - 1
    f = (rows - 1 - key // m.columns) * 6 / (rows * 6 - 1)
    want = [a + (b - a) * f for a, b in zip(TRAIL, CREST)]
    # These decks take their pictures upside down.
    pixel = Image.open(io.BytesIO(picture)).convert("RGB").getpixel((m.pixels // 2, m.pixels // 18))
    return max(abs(a - b) for a, b in zip(pixel, want)) < 24


def corner(picture):
    return Image.open(io.BytesIO(picture)).convert("RGB").getpixel((1, 1))


def darkened(picture, plain):
    """Whether a key has a quarter of the light it has without a frame."""
    return max(abs(a - b / 4) for a, b in zip(corner(picture), corner(plain))) < 8


def config(last):
    """Profile Music moves and Still doesn't. The last key goes from one to the other."""
    return dict(profiles=[
        dict(name="Music", theme=dict(palette="spectrum", effect="music"), keys=[
            dict(key=1, label="Over"), dict(key=last, label="Still", profile="Still")]),
        dict(name="Still", theme=dict(palette="aurora", effect="still"), keys=[dict(key=last, label="Music", profile="Music")]),
    ], plugins=[])


def settled(deck):
    """Waits until no more pictures arrive and returns how often each key was drawn."""
    while True:
        before = deck.drawn.copy()
        time.sleep(0.4)
        if deck.drawn == before:
            return before


def bars(s):
    s.save(config(14))
    deck = s.plug_in()
    app = s.start()
    replace_helper(s)
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15)
    helper = Helper(s)
    s.check("the helper is told the size of the deck", until(helper.told) == [dict(columns=5, rows=3, style="bars")], helper.views)
    rest = settled(deck)
    plain = dict(deck.images)
    helper.frame([0] * 30)
    dark = settled(deck)
    s.check("a frame of nothing darkens the keys with bars", all(darkened(deck.images[k], plain[k]) for k in range(10)))
    s.check("and lights none", not any(segment(s, deck.images[k], k) for k in range(10)))
    s.check("and leaves the bottom row alone", all(deck.images[k] == plain[k] and dark[k] == rest[k] for k in range(10, 15)))
    helper.frame([0] * 30)
    s.check("another one draws nothing", settled(deck) == dark)
    rest = dark
    helper.frame([100] * 30)
    s.check("a frame changes the keys with bars", until(lambda: all(deck.drawn[k] > rest[k] for k in range(10))))
    full = settled(deck)
    s.check("and still leaves the bottom row alone", all(full[k] == rest[k] for k in range(10, 15)), full - rest)
    s.check("the bars have their colours", all(segment(s, deck.images[k], k) for k in range(10)))
    pictures = dict(deck.images)
    helper.frame([100] * 30)
    s.check("the same frame again draws nothing", settled(deck) == full)
    helper.frame([100] * 29, [101] * 30, [])
    s.check("neither does a frame that is wrong", settled(deck) == full)

    helper.frame(*([i % 101] * 30 for i in range(199)), [100] * 30)
    settled(deck)
    s.check("after many frames the last one is on the deck", deck.images == pictures)
    s.check("no view was sent in the meantime", helper.told() == [dict(columns=5, rows=3, style="bars")], helper.views)

    levels = [100, 88, 70, 92, 60, 48, 75, 55, 40, 58, 35, 22, 45, 18, 0]
    helper.frame(levels + [min(100, n + 9) for n in levels])
    settled(deck)
    w.shot("bars.png")

    # A window that was closed shows bars that moved without it, although they are steady now.
    helper.frame([0] * 30)
    settled(deck)
    w.close()
    assert until(lambda: w.find() is None)
    helper.frame([100] * 30)
    settled(deck)
    s.desktop.tray_click()
    assert until(w.find)
    w = Window(s, app)
    x, y, side = w.key_place(5)

    def shows_bars():
        w.shot("again.png")
        with Image.open(s.folder / "again.png") as picture:
            pixel = picture.convert("RGB").getpixel((x, round(y + side / 2 - side / 18)))
        return max(abs(a - b) for a, b in zip(pixel, TRAIL)) < 40
    s.check("a window that comes back shows the bars", until(shows_bars))

    helper.frame(*([i % 101] * 30 for i in range(200)))
    deck.tap(14)
    s.check("a press during many frames switches profile", until(lambda: helper.told()[-1] is None), helper.views)
    still = settled(deck)
    s.check("the other profile has no bars", not any(segment(s, deck.images[k], k) for k in range(10)))
    helper.frame([100] * 30)
    s.check("a late frame draws nothing", settled(deck) == still)
    deck.tap(14)
    s.check("coming back asks for frames again", until(lambda: helper.told()[-1] == dict(columns=5, rows=3, style="bars")), helper.views)
    s.check("and starts without the old bars", settled(deck) and all(deck.images[k] == plain[k] for k in range(10)))
    helper.frame([100] * 30)
    s.check("until a frame arrives", until(lambda: all(segment(s, deck.images[k], k) for k in range(10))))

    helper.socket.close()
    s.check("losing the helper clears the bars", until(lambda: all(deck.images[k] == plain[k] for k in range(10))))
    helper = Helper(s)
    s.check("a new one is told what to do", until(helper.told) == [dict(columns=5, rows=3, style="bars")], helper.views)
    themed = s.load()
    themed["profiles"][0]["theme"]["effect"] = "still"
    s.save(themed)
    s.check("nothing using the animation ends the helper", until(lambda: helper.told() and helper.closed))
    s.check("the app is well", app.alive())


def kept(s):
    """This helper doesn't answer a view, so a frame that the app forgets stays gone."""
    theme = dict(palette="spectrum", effect="music")
    s.save(dict(profiles=[
        dict(name="Music", theme=theme, keys=[dict(key=1, label="Over"), dict(key=14, label="More", profile="More")]),
        dict(name="More", theme=theme, keys=[dict(key=14, label="Back", profile="Music")]),
    ], plugins=[]))
    deck = s.plug_in()
    s.start()
    replace_helper(s)
    assert until(lambda: len(deck.images) == 15)
    helper = Helper(s)
    assert until(helper.told)
    helper.frame([100] * 30)
    assert until(lambda: all(segment(s, deck.images[k], k) for k in range(10)))
    before = settled(deck)

    def drawn():
        after = settled(deck)
        return {k: after[k] - before[k] for k in after if after[k] != before[k]}
    edited = s.load()
    edited["profiles"][0]["keys"][1]["label"] = "Other"
    s.save(edited)
    assert until(lambda: deck.drawn[14] > before[14])
    s.check("a label edit doesn't touch the bars", drawn().keys() == {14} and len(helper.told()) > 1, drawn())
    edited["profiles"][0]["keys"][0]["label"] = "Under"
    before = settled(deck)
    s.save(edited)
    assert until(lambda: deck.drawn[1] > before[1])
    s.check("one on a bar key draws only that key, with its bars", drawn() == {1: 1} and segment(s, deck.images[1], 1), drawn())
    for name in ("another music profile", "and back"):
        before = settled(deck)
        deck.tap(14)
        assert until(lambda: deck.drawn[14] > before[14])
        # Key 1 has a label on one of them.
        s.check(f"{name} goes on with the same bars", drawn().keys() <= {1, 14} and drawn().get(1, 1) == 1, drawn())
        s.check("on every key", all(segment(s, deck.images[k], k) for k in range(10)))


def large(s):
    s.save(config(31))
    app = s.start()
    replace_helper(s)
    Window(s, app)
    helper = Helper(s)
    s.check("without a deck the window's size counts", until(helper.told) == [dict(columns=5, rows=3, style="bars")], helper.views)
    helper.frame([100] * 30)
    deck = s.plug_in()
    s.check("another deck brings a new size", until(lambda: helper.told()[-1] == dict(columns=8, rows=4, style="bars")), helper.views)
    assert until(lambda: len(deck.images) == 32)
    rest = settled(deck)
    helper.frame([100] * 30)
    s.check("a frame for the old size draws nothing", settled(deck) == rest and not segment(s, deck.images[0], 0))

    # A slow deck takes far longer than 25 ms for all its bars.
    deck.pause = 0.02
    helper.frame([100] * 48)
    s.check("every bar key ends up right", until(lambda: all(segment(s, deck.images[k], k) for k in range(24))))
    helper.frame([0] * 48)
    s.check("and goes out again", until(lambda: not any(segment(s, deck.images[k], k) for k in range(24))))
    settled(deck)
    for n in range(4):
        helper.frame([100 * ((i + n) % 2) for i in range(48)])
        time.sleep(0.06)
        start = len(deck.order)
        deck.hold(30)
        until(lambda: 30 in deck.order[start:])
        behind = (deck.order[start:] + [30]).index(30)
        # Some pictures are already on their way in the pty.
        s.check("a press doesn't wait for all the bars", 30 in deck.order[start:] and behind <= 12, behind)
        deck.hold()
        settled(deck)


TESTS = dict(bars=(bars, MK2), kept=(kept, MK2), large=(large, XL))
if len(sys.argv) == 1:
    running = [subprocess.Popen([sys.executable, __file__, name]) for name in TESTS]
    sys.exit(max(p.wait() for p in running))
test, model = TESTS[sys.argv[1]]
with Session(model) as s:
    test(s)
