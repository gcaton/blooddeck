"""Signing in to a pretend Discord, muting and deafening. No network: curl is a stand-in too."""
import base64
import hashlib
import json
import os
import socket
import struct
import threading
import time
import urllib.parse

from harness import Session, Window, until

CURL = """#!/usr/bin/env python3
import os, sys
here = os.path.dirname(os.path.abspath(__file__))
open(here + "/asked", "a").write(sys.stdin.read() + "\\n")
open(here + "/args", "w").write(" ".join(sys.argv[1:]))
print(open(here + "/answer").read())
"""


class Discord:
    """Enough of Discord's side of the socket."""

    def __init__(self, path):
        self.path = path
        self.seen, self.voice = [], {"mute": False, "deaf": False}
        self.args = {}
        self.tokens, self.link, self.approve = set(), None, True
        path.parent.mkdir(parents=True, exist_ok=True)
        self.server = socket.socket(socket.AF_UNIX)
        self.server.bind(str(path))
        self.server.listen()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            try:
                self.link = self.server.accept()[0]
            except OSError:
                return
            try:
                self._talk(self.link.makefile("rb"))
            except OSError:
                pass

    def _talk(self, stream):
        while head := stream.read(8):
            op, size = struct.unpack("<II", head)
            m = json.loads(stream.read(size))
            self.seen.append(m.get("cmd", "HELLO"))
            if op == 0:
                self.send({"cmd": "DISPATCH", "evt": "READY", "data": {"v": 1}})
                continue
            cmd, args = m["cmd"], m["args"]
            data, evt = {}, None
            self.args[cmd] = args
            if cmd == "AUTHORIZE":
                if not self.approve:
                    evt, data = "ERROR", {"code": 5000, "message": "denied"}
                else:
                    data = {"code": "c0de"}
            elif cmd == "AUTHENTICATE" and args["access_token"] not in self.tokens:
                evt, data = "ERROR", {"code": 4009, "message": "Invalid token"}
            elif cmd == "SET_VOICE_SETTINGS":
                self.voice.update(args)
                data = self.voice
            elif cmd == "GET_VOICE_SETTINGS":
                data = self.voice
            self.send({"cmd": cmd, "evt": evt, "data": data, "nonce": m["nonce"]})

    def send(self, m):
        body = json.dumps(m).encode()
        self.link.sendall(struct.pack("<II", 1, len(body)) + body)

    def change(self, **voice):
        """The user clicks something in Discord."""
        self.voice.update(voice)
        self.send({"cmd": "DISPATCH", "evt": "VOICE_SETTINGS_UPDATE", "data": self.voice})

    def quit(self):
        self.server.close()
        if self.link:
            self.link.shutdown(socket.SHUT_RDWR)
        self.path.unlink()


with Session() as s:
    tools = s.folder / "bin"
    tools.mkdir()
    (tools / "curl").write_text(CURL)
    (tools / "curl").chmod(0o755)
    (tools / "xdg-open").write_text('#!/bin/sh\necho "$1" > "$(dirname "$0")/opened"\n')
    (tools / "xdg-open").chmod(0o755)
    s.env["PATH"] = f"{tools}:{s.env['PATH']}"
    asked = lambda: [dict(urllib.parse.parse_qsl(x)) for x in (tools / "asked").read_text().splitlines()] if (tools / "asked").exists() else []
    answer = lambda **a: (tools / "answer").write_text(json.dumps(a))
    folder = s.config.parent
    app_file, token_file = folder / "discord.json", folder / "discord-token.json"
    socket_path = s.folder / "run/app/com.discordapp.Discord/discord-ipc-0"  # where the Flatpak has it

    s.save({"profiles": [{"name": "main", "keys": [{"key": 1, "plugin": "discord", "settings": {"action": "deafen"}}]}],
            "plugins": [{"name": "discord"}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(0.8)

    # A key's picture stands for its label.
    def shows(key, action, timeout=8):
        """Does `action` and waits for the key to be drawn again."""
        old = deck.images[key]
        action()
        changed = until(lambda: deck.images[key] != old, timeout)
        time.sleep(0.4)  # the icon and the label may not change in one go
        return changed

    w.click_key(0)
    w.take("discord")
    s.check("a key can be given the Discord plugin", until(lambda: (s.entry(0) or {}).get("plugin") == "discord"), s.load())
    time.sleep(0.4)
    w.shot("form.png")
    w.click_on("side/form/app/portal")
    s.check("a button opens Discord's page for making an app", until(lambda: (tools / "opened").exists() and "discord.com/developers" in (tools / "opened").read_text()))
    w.fill("side/form/app/app-id", "4242")
    w.fill("side/form/app/secret", "hush")
    w.shot("typed.png")
    off = shows(0, lambda: w.press("Return"))
    s.check("the app is saved for the user only", app_file.exists() and app_file.stat().st_mode & 0o777 == 0o600 and json.loads(app_file.read_text()) == {"id": "4242", "secret": "hush"})
    s.check("and stays out of the config", "hush" not in s.config.read_text() and "4242" not in s.config.read_text())
    s.check("the key notices that Discord isn't running", off)
    time.sleep(0.3)
    w.shot("saved.png")

    discord = Discord(socket_path)
    s.check("it finds Discord when it starts", until(lambda: "HELLO" in discord.seen, 8))
    time.sleep(1)
    s.check("nothing asks for permission by itself", discord.seen == ["HELLO"], discord.seen)

    discord.approve = False
    deck.tap(0)
    s.check("a press asks", until(lambda: "AUTHORIZE" in discord.seen))
    time.sleep(0.5)
    s.check("a refusal leads nowhere", not asked() and not token_file.exists())
    discord.approve = True
    discord.tokens = {"A1"}
    answer(access_token="A1", refresh_token="R1", expires_in=604800)
    deck.tap(0)
    s.check("approval signs in", until(lambda: "SUBSCRIBE" in discord.seen), discord.seen)
    s.check("with the right request", asked() == [{"client_id": "4242", "client_secret": "hush", "grant_type": "authorization_code", "code": "c0de", "redirect_uri": "http://localhost"}], asked())
    s.check("whose secrets are not in the arguments", "hush" not in (tools / "args").read_text(), (tools / "args").read_text())
    s.check("the sign-in is kept for the user only", token_file.stat().st_mode & 0o777 == 0o600)
    time.sleep(0.8)
    w.shot("ready.png")

    s.check("a press mutes and the key shows it", shows(0, lambda: deck.tap(0)) and discord.voice == {"mute": True, "deaf": False}, discord.voice)
    s.check("unmuting in Discord shows on the key", shows(0, lambda: discord.change(mute=False)))
    s.check("the other key deafens", shows(1, lambda: deck.tap(1)) and discord.voice["deaf"], discord.voice)
    time.sleep(0.5)
    w.shot("deafened.png")
    deck.tap(0)
    s.check("the mute key also ends that", until(lambda: discord.voice == {"mute": False, "deaf": False}), discord.voice)
    time.sleep(0.5)

    s.check("the key notices that Discord quit", shows(0, discord.quit))
    answer(access_token="A2", refresh_token="R2", expires_in=604800)
    discord = Discord(socket_path)
    discord.tokens = {"A2"}
    s.check("an expired sign-in is renewed without asking", until(lambda: "SUBSCRIBE" in discord.seen, 10) and "AUTHORIZE" not in discord.seen, discord.seen)
    s.check("with the refresh token", asked()[-1].get("refresh_token") == "R1" and json.loads(token_file.read_text())["refresh"] == "R2", asked()[-1])
    time.sleep(0.5)
    s.check("and the keys work again", shows(0, lambda: deck.tap(0)) and discord.voice["mute"], discord.voice)

    discord.quit()
    answer(error="invalid_grant")
    discord = Discord(socket_path)
    s.check("a sign-in that Discord no longer accepts is forgotten", until(lambda: not token_file.exists(), 10))
    time.sleep(1.5)
    s.check("without asking again by itself", discord.seen.count("AUTHENTICATE") == 1 and "AUTHORIZE" not in discord.seen, discord.seen)

    # An app without a secret proves itself with a one-time code.
    app_file.write_text(json.dumps({"id": "77", "secret": ""}))
    until(lambda: discord.seen.count("HELLO") > 1, 8)
    time.sleep(1.3)
    discord.tokens = {"A3"}
    answer(access_token="A3", refresh_token="R3")
    deck.tap(0)
    s.check("an app without a secret signs in too", until(lambda: "SUBSCRIBE" in discord.seen), discord.seen)
    sent, told = asked()[-1], discord.args["AUTHORIZE"]
    proof = base64.urlsafe_b64encode(hashlib.sha256(sent.get("code_verifier", "").encode()).digest()).rstrip(b"=").decode()
    s.check("with a proof that matches", "client_secret" not in sent and len(sent["code_verifier"]) == 64 and told["code_challenge"] == proof and told["code_challenge_method"] == "S256", (sent, told))
    # Reconnect using the saved credentials, then discard the token without
    # deleting the app or starting another consent flow.
    previous = discord.seen.count("SUBSCRIBE")
    w.click_on("side/form/connection/actions/retry")
    s.check("retry reconnects without a new grant", until(lambda: discord.seen.count("SUBSCRIBE") > previous))
    grants = discord.seen.count("AUTHORIZE")
    w.click_on("side/form/connection/actions/sign-out")
    s.check("signing out removes only the token", until(lambda: not token_file.exists()) and app_file.exists())
    time.sleep(.6)
    s.check("signing out does not request access", discord.seen.count("AUTHORIZE") == grants)
    s.check("the app is still running", app.alive())
