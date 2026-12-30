"""Plugin connections that end just as others begin."""
import json
import os
import signal
import socket
import time

from harness import Session, until

with Session() as s:
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "plugin": "p"}]}], "plugins": [{"name": "p", "run": ["sleep", "300"]}]})
    app = s.start("--hidden")
    until(lambda: s.desktop.tray_items)
    time.sleep(0.5)

    def connect():
        c = socket.socket(socket.AF_UNIX)
        c.settimeout(3)
        c.connect(str(s.folder / "run/blooddeck.sock"))
        c.sendall(json.dumps({"event": "hello", "name": "p"}).encode() + b"\n")
        return c

    def answered(c):
        try:
            return b'"appear"' in c.recv(4096)
        except OSError:  # no answer in time, or hung up on
            return False

    def ended(c):
        """Whether the app hung up, once everything it sent has been read."""
        try:
            while c.recv(4096):
                pass
            return True
        except TimeoutError:
            return False

    first, last = connect(), connect()
    s.check("every connection is answered", answered(first) and answered(last))
    missed = 0
    for _ in range(8):
        # The app takes events in turn, starting after the latest. So after one from `first` it hangs
        # up on `last` before it accepts `new`, which then gets the number `last` had.
        first.sendall(b'{"event":"set_label","key":0,"label":"x"}\n')
        time.sleep(0.1)
        os.kill(app.pid, signal.SIGSTOP)
        last.sendall(b"nonsense\n")
        new = connect()
        os.kill(app.pid, signal.SIGCONT)
        if not answered(new):
            missed += 1
            new = connect()
        last = new
    s.check("a connection that replaces another is answered", not missed, f"{missed} of 8 ignored")
    first.sendall(b"nonsense\n")
    s.check("bad JSON ends the connection", ended(first))
    s.check("still running", app.alive(), app.process.poll())
