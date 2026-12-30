"""A plugin for the tests. Usage: plugin.py MODE LOG

MODE `garbage` breaks the protocol soon after connecting. Any other mode is the name to say hello
with: it logs every message and, on a key press, sends the JSON messages in the file LOG.do.
"""
import json
import os
import socket
import sys
import time

mode, log = sys.argv[1:]


def note(*args):
    with open(log, "a") as f:
        print(*args, file=f)


s = socket.socket(socket.AF_UNIX)
s.connect(os.environ["BLOODDECK_SOCKET"])
s.sendall(json.dumps({"event": "hello", "name": mode}).encode() + b"\n")
if mode == "garbage":
    note("start", time.time())
    time.sleep(0.2)
    s.sendall(b"nonsense\n")
    time.sleep(100)
if os.fork() == 0:  # a helper process that must not outlive the plugin
    time.sleep(300)
    os._exit(0)
for line in s.makefile("r"):
    note(line.strip())
    if json.loads(line)["event"] == "key_down":
        with open(log + ".do") as f:
            s.sendall(f.read().encode() + b"\n")
