"""Changing the settings of a pretend monitor, which speaks DDC/CI through a pseudo-terminal."""
import functools
import operator
import os
import pathlib
import threading
import time
import tty

from harness import Session, Window, until

xor = lambda start, data: functools.reduce(operator.xor, data, start)


class Monitor:
    def __init__(self, path):
        self.values = {0x10: 50, 0x12: 75, 0x60: 0x0F, 0xD6: 1}
        self.bad = 0
        self.ours, theirs = os.openpty()
        tty.setraw(theirs)
        self.theirs = theirs  # kept open, or reading fails between the plugin's visits
        os.symlink(os.ttyname(theirs), path)
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        data = b""
        while True:
            data += os.read(self.ours, 64)
            while len(data) >= 2 and len(data) >= (size := (data[1] & 0x7F) + 3):
                message, data = data[:size], data[size:]
                if xor(0x6E, message):
                    self.bad += 1
                elif message[2] == 3:
                    self.values[message[3]] = message[4] * 256 + message[5]
                else:
                    value = self.values.get(message[3])
                    reply = bytes([0x6E, 0x88, 2, value is None, message[3], 0, 0, 100, *(value or 0).to_bytes(2, "big")])
                    os.write(self.ours, reply + bytes([xor(0x50, reply)]))


key = lambda n, **settings: {"key": n, "plugin": "monitor", "settings": settings}
with Session() as s:
    m = Monitor(s.folder / "monitor")
    s.save({"profiles": [{"name": "main", "keys": [
        key(0, style="fill"), key(1, way="down", percent=20), key(2, way="set", percent=80), key(3, does="input", input="17", back="15"),
        key(4, does="power"), key(5, does="volume"), key(6, does="contrast", style="dial")]}], "plugins": [{"name": "monitor"}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(2)
    w.shot("keys.png")
    value = lambda code: m.values[code]

    before = deck.images[0]
    deck.tap(0)
    s.check("a press makes it brighter", until(lambda: value(0x10) == 60), m.values)
    s.check("which the key shows", until(lambda: deck.images[0] != before))
    deck.tap(1)
    s.check("another makes it darker", until(lambda: value(0x10) == 40), m.values)
    deck.tap(2)
    s.check("or sets a level", until(lambda: value(0x10) == 80), m.values)
    deck.tap(3)
    s.check("a press changes the input", until(lambda: value(0x60) == 17), m.values)
    deck.tap(3)
    s.check("and the next goes back", until(lambda: value(0x60) == 15), m.values)
    deck.tap(4)
    s.check("a press turns it off", until(lambda: value(0xD6) == 4), m.values)
    deck.tap(4)
    s.check("and on", until(lambda: value(0xD6) == 1), m.values)
    deck.tap(5)
    time.sleep(0.5)
    s.check("a setting it lacks is left alone", 0x62 not in m.values and m.bad == 0, m.values)

    w.click_key(0)
    time.sleep(0.4)
    w.shot("brightness.png")
    w.click_key(3)
    time.sleep(0.4)
    w.shot("input.png")
    s.check("still running", app.alive() and "stopped" not in app.log.read_text(), app.log.read_text())

PKEXEC = """#!/usr/bin/env python3
import os, sys
here = os.path.dirname(os.path.abspath(__file__))
open(here + "/args", "a").write("\\0".join(sys.argv[1:]) + "\\n")
if not os.path.exists(here + "/yes"): sys.exit(126)
os.chmod(open(here + "/yes").read(), 0o600)
"""
ALLOW = "side/form/access/allow"

with Session() as s:
    m = Monitor(s.folder / "monitor")
    os.chmod(os.ttyname(m.theirs), 0)
    tools = s.folder / "tools"
    tools.mkdir()
    (tools / "pkexec").write_text(PKEXEC)
    (tools / "pkexec").chmod(0o755)
    s.env["PATH"] = f"{tools}:{s.env['PATH']}"
    asked = lambda: (tools / "args").read_text().splitlines() if (tools / "args").exists() else []
    s.save({"profiles": [{"name": "main", "keys": [key(0)]}], "plugins": [{"name": "monitor"}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(1)
    w.click_key(0)
    time.sleep(0.4)
    w.shot("locked.png")
    s.check("nothing asks for a password by itself", not asked())
    w.click_on(ALLOW)
    s.check("the button does", until(lambda: len(asked()) == 1), asked())
    time.sleep(1.5)
    w.shot("refused.png")
    program = asked()[0].split("\0")
    rules = (pathlib.Path(__file__).parents[2] / "packaging/60-blooddeck.rules").read_text()
    s.check("it brings the rule from packaging along", program[4] in rules.splitlines() and program[5] == "/etc/udev/rules.d/60-blooddeck-monitor.rules", program)
    (tools / "yes").write_text(os.ttyname(m.theirs))
    w.click_on(ALLOW)
    s.check("one can try again", until(lambda: len(asked()) == 2), asked())
    time.sleep(4)
    w.shot("allowed.png")
    deck.tap(0)
    s.check("then the monitor can be changed", until(lambda: m.values[0x10] == 60), m.values)


with Session() as s:
    a, b = Monitor(s.folder / "left"), Monitor(s.folder / "right")
    s.env["BLOODDECK_MONITOR"] = f"{s.folder}/left:{s.folder}/right"
    s.save({"profiles": [{"name": "main", "keys": [
        key(0, sensor="all", way="pair", day=83, evening=26), key(1, sensor="Pretend #2", way="set", percent=41)]}],
        "plugins": [{"name": "monitor"}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15 and deck.images[0] != deck.images[14])
    w.click_key(0)
    s.check("monitor readings reach the editor", until(lambda: w.place("side/form/option1/detail")))
    deck.tap(0)
    s.check("all monitors take the day preset", until(lambda: a.values[0x10] == b.values[0x10] == 83))
    deck.tap(0)
    s.check("another press selects evening", until(lambda: a.values[0x10] == b.values[0x10] == 26))
    deck.tap(1)
    s.check("one monitor can still change independently", until(lambda: b.values[0x10] == 41) and a.values[0x10] == 26)
