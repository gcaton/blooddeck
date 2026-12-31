"""The bars follow the sound that plays. A stand-in for pw-record plays a tone, so nothing is really recorded."""
import io
import json
import os
import signal
import subprocess
import time

from PIL import Image

from harness import Screen, Session, Window, until

TRAIL = bytes.fromhex("315bea")  # the spectrum palette, at the foot of the bars
RECORDER = r"""#!/usr/bin/python3
import array, json, math, os, pathlib, sys, time
tools = pathlib.Path(__file__).parent
with open(tools / "started", "a") as f:
    f.write(json.dumps([os.getpid(), sys.argv[1:]]) + "\n")
sent, rest, start = 0, b"", time.monotonic()
while True:
    time.sleep(0.02)
    if (tools / "quiet").exists():
        sent, start = 0, time.monotonic()
        continue
    due = int((time.monotonic() - start) * 48000)
    tone = array.array("h", (round(9000 * math.sin(2 * math.pi * 100 * i / 48000)) for i in range(sent, due)))
    sent, data = due, rest + tone.tobytes()
    # Always stop halfway through a sample.
    os.write(1, data[:-1])
    rest = data[-1:]
"""
ARGUMENTS = ["-a", "--rate", "48000", "--channels", "1", "--format", "s16", "--latency", "20ms", "-P",
             '{ stream.capture.sink = true, node.passive = true, node.name = "blooddeck-visual" }', "-"]


def lit(deck, key):
    """Whether the lowest segment of any bar on a key in the lower row is on."""
    # The deck takes its pictures upside down.
    picture = Image.open(io.BytesIO(deck.images[key])).convert("RGB")
    pixels = [picture.getpixel((72 * i // 6, 72 // 18)) for i in (1, 3, 5)]
    return any(max(abs(a - b) for a, b in zip(p, TRAIL)) < 24 for p in pixels)


def flat(deck):
    return not any(lit(deck, k) for k in range(5, 10))


def install(tools):
    recorder = tools / "pw-record"
    recorder.write_text(RECORDER)
    recorder.chmod(0o755)


def config():
    music = dict(palette="spectrum", effect="music")
    return dict(profiles=[
        dict(name="Music", theme=music, keys=[dict(key=13, profile="More"), dict(key=14, profile="Still")]),
        dict(name="Still", theme=dict(palette="aurora", effect="still"), keys=[dict(key=14, profile="Music")]),
        dict(name="More", theme=music, keys=[dict(key=13, profile="Music")]),
    ], plugins=[], off_when_locked=True)


def start(s, path):
    """Starts the app on the Music profile, looking for programs in `path`."""
    s.save(config())
    ours, s.env["PATH"] = s.env["PATH"], str(path)
    deck, app = s.plug_in(), s.start()
    s.env["PATH"] = ours
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15)
    return deck, app, w


with Session() as s:
    tools = s.folder / "tools"
    tools.mkdir()
    quiet = tools / "quiet"
    install(tools)
    screen = Screen(s)
    deck, app, w = start(s, f"{tools}:{s.env['PATH']}")
    recorders = lambda: s.processes("pw-record")
    helper = lambda: s.processes("--plugin visual:music")
    s.check("a low tone lights the lowest bars", until(lambda: lit(deck, 5)))
    time.sleep(0.5)
    s.check("and not the highest", lit(deck, 5) and not lit(deck, 9))
    calls = [json.loads(line) for line in (tools / "started").read_text().splitlines()]
    s.check("it records what the output plays, once", calls == [[*recorders(), ARGUMENTS]], calls)
    dead = subprocess.run(["ps", "--ppid", str(helper()[0]), "-o", "stat="], capture_output=True, text=True).stdout
    s.check("nothing is left unreaped", app.zombies() == [] and "Z" not in dead, dead.split())

    first = recorders()
    quiet.touch()
    s.check("silence clears the bars", until(lambda: flat(deck), 3) and recorders() == first)
    # The peaks fall last.
    time.sleep(2.5)
    drawn = deck.drawn.copy()
    time.sleep(0.5)
    s.check("and then draws nothing more", flat(deck) and deck.drawn == drawn, deck.drawn - drawn)
    quiet.unlink()
    s.check("sound brings them back", until(lambda: lit(deck, 5)) and recorders() == first)
    deck.tap(13)
    s.check("another profile with music goes on", until(lambda: lit(deck, 5)) and recorders() == first)
    deck.tap(13)

    deck.tap(14)
    s.check("a still profile ends the recording", until(lambda: not recorders(), 1))
    time.sleep(1.2)
    s.check("and doesn't start it again", not recorders() and app.zombies() == [])
    deck.tap(14)
    s.check("coming back listens again", until(lambda: recorders() and lit(deck, 5)))
    quiet.touch()
    screen.lock(True)
    s.check("a lock ends the recording, even of silence", until(lambda: deck.blank() and not recorders(), 3))
    quiet.unlink()
    screen.lock(False)
    s.check("unlocking listens again", until(lambda: recorders() and lit(deck, 5)))

    w.click_on("deck/top/settings")
    w.click_on("side/form/health")
    problem = lambda: w.place("side/form/plugin-0/error")
    s.check("no problem while it listens", w.place("side/form/plugin-0") and not problem())
    os.kill(recorders()[0], signal.SIGKILL)
    ended = time.monotonic()
    s.check("losing the recorder is a problem", until(problem) and until(lambda: flat(deck)))
    s.check("which it gets over by itself", until(lambda: lit(deck, 5), 7 - (time.monotonic() - ended)) and until(lambda: not problem()))

    # While it is quiet the recorder writes nothing, and so can't notice by itself that nobody reads.
    quiet.touch()
    os.kill(helper()[0], signal.SIGKILL)
    s.check("a killed helper leaves no recorder", until(lambda: not recorders(), 3))
    assert until(recorders)
    app.process.send_signal(signal.SIGSTOP)
    os.kill(helper()[0], signal.SIGTERM)
    s.check("a helper that is told to stop ends the recorder without help from the app", until(lambda: not recorders(), 2))
    app.process.send_signal(signal.SIGCONT)
    assert until(recorders)
    w.close()
    s.check("quitting ends everything", app.exit_code() == 0 and until(lambda: not recorders() and not helper()))

with Session() as s:
    tools = s.folder / "tools"
    tools.mkdir()
    deck, app, w = start(s, tools)
    w.click_on("deck/top/settings")
    w.click_on("side/form/health")
    problem = lambda: w.place("side/form/plugin-0/error")
    s.check("a missing recorder is a problem", until(problem) and flat(deck))
    time.sleep(1.5)
    s.check("but doesn't restart the helper", len(s.processes("--plugin visual:music")) == 1 and app.alive())
    install(tools)
    s.check("installing it is enough", until(lambda: lit(deck, 5), 7) and until(lambda: not problem()))
