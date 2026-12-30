#!/usr/bin/env python3
"""Example plugin: a die. Press its key to roll it. The setting "sides" is how high it goes, up to 9.

docs/writing-plugins.md explains it step by step. It needs nothing but Python.
"""
import json
import os
import random
import socket

DOTS = {1: [4], 2: [0, 8], 3: [0, 4, 8], 4: [0, 2, 6, 8], 5: [0, 2, 4, 6, 8], 6: [0, 2, 3, 5, 6, 8],
        7: [0, 2, 3, 4, 5, 6, 8], 8: [0, 1, 2, 3, 5, 6, 7, 8], 9: list(range(9))}


def die(number):
    """The side of a die as an SVG. `currentColor` is white or black, whichever suits the key."""
    dots = "".join(f"<circle cx='{21 + 15 * (i % 3)}' cy='{21 + 15 * (i // 3)}' r='5'/>" for i in DOTS[number])
    return ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 72 72'><g fill='currentColor'>"
            f"<rect x='7' y='7' width='58' height='58' rx='12' fill='none' stroke='currentColor' stroke-width='3'/>{dots}</g></svg>")


host = socket.socket(socket.AF_UNIX)
host.connect(os.environ["BLOODDECK_SOCKET"])


def send(**message):
    host.sendall(json.dumps(message).encode() + b"\n")


send(event="hello", name="dice")
settings = {}
for line in host.makefile("r"):  # ends when the app closes the connection
    message = json.loads(line)
    if message["event"] == "appear":
        settings = {k["key"]: k["settings"] for k in message.get("keys", [])}
        for key in settings:
            send(event="set_icon", key=key, icon=die(1))
    elif message["event"] == "key_down":
        key = message["key"]
        sides = settings.get(key, {}).get("sides", 6)
        sides = min(max(sides, 1), 9) if type(sides) is int else 6
        rolled = random.randint(1, sides)
        send(event="set_icon", key=key, icon=die(rolled))
        send(event="set_label", key=key, label=f"Rolled {rolled}")
