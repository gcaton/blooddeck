"""Two local WebSocket peers, with a real client. No Discord, OBS or home needed."""
import base64
import hashlib
import io
import json
import socket
import struct
import threading
import time

from PIL import Image

from harness import Session, Window, until


def digest(s):
    return base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()


class Server:
    """Just enough WebSocket framing for the two services, on distinct private ports."""
    def __init__(self, obs):
        self.obs = obs
        self.seen, self.errors, self.connections, self.closed = [], [], 0, 0
        self.current = "Camera"
        self.recording = False
        self.refuse = ""
        self.drop = ""
        self.hold = ""
        self.pending = None
        self.listener = socket.socket()
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen()
        self.url = f"ws://127.0.0.1:{self.listener.getsockname()[1]}"
        threading.Thread(target=self.run, daemon=True).start()

    def send(self, msg, op=1):
        data = json.dumps(msg, indent=1).encode() if op == 1 else msg
        length = bytes([len(data)]) if len(data) < 126 else struct.pack("!BH", 126, len(data))
        self.conn.sendall(bytes([128 | op]) + length + data)

    def run(self):
        while True:
            self.conn = self.listener.accept()[0]
            try:
                with self.conn, self.conn.makefile("rb") as reader:
                    path = reader.readline().split()[1]
                    assert path == (b"/" if self.obs else b"/api/websocket"), path
                    headers = dict(line.strip().split(b": ", 1) for line in iter(reader.readline, b"\r\n"))
                    accept = base64.b64encode(hashlib.sha1(headers[b"Sec-WebSocket-Key"] +
                                                         b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest())
                    self.conn.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n"
                                      b"Connection: Upgrade\r\nSec-WebSocket-Accept: " + accept + b"\r\n\r\n")
                    self.connections += 1
                    self.send(dict(op=0, d=dict(rpcVersion=1, authentication=dict(salt="salt", challenge="nonce")))
                              if self.obs else dict(type="auth_required"))
                    while header := reader.read(2):
                        op = header[0] & 15
                        n = header[1] & 127
                        assert header[1] & 128
                        if n == 126:
                            n, = struct.unpack("!H", reader.read(2))
                        mask = reader.read(4)
                        data = bytes(b ^ mask[i % 4] for i, b in enumerate(reader.read(n)))
                        if op == 8:
                            break
                        if op == 9:
                            self.send(data, 10)
                        elif op == 1:
                            msg = json.loads(data)
                            self.seen.append(msg)
                            (self.studio if self.obs else self.home)(msg)
            except OSError:
                pass
            except Exception as e:
                self.errors.append(repr(e))
            self.closed += 1

    def studio(self, msg):
        d = msg["d"]
        if msg["op"] == 1:
            assert d["authentication"] == digest(digest("studio123salt") + "nonce")
            assert d["eventSubscriptions"] & 68 == 68
            self.send(dict(op=2, d=dict(negotiatedRpcVersion=1)))
            return
        kind = d["requestType"]
        if kind == self.drop:
            self.conn.shutdown(socket.SHUT_RDWR)
            return
        if kind == self.refuse:
            self.send(dict(op=7, d=dict(requestType=kind, requestId=d["requestId"], requestStatus=dict(result=False))))
            return
        answer = {}
        if kind == "GetSceneList":
            answer = dict(currentProgramSceneName=self.current, scenes=[dict(sceneName=s) for s in ["Camera", "Slides"]])
        if kind == "SetCurrentProgramScene":
            self.current = d["requestData"]["sceneName"]
        if kind == "ToggleRecord":
            self.recording = not self.recording
        if kind in ("StartRecord", "StopRecord"):
            self.recording = kind == "StartRecord"
        if kind in ("GetRecordStatus", "GetStreamStatus"):
            answer = dict(outputActive=self.recording if kind == "GetRecordStatus" else False, outputPaused=False)
        response = dict(op=7, d=dict(requestType=kind, requestId=d["requestId"], requestStatus=dict(result=True),
                                    responseData=answer))
        if kind == self.hold:
            self.pending = response
            return
        self.send(response)

    def home(self, msg):
        if msg["type"] == "auth":
            assert msg["access_token"] == "homeTestToken"
            self.send(dict(type="auth_ok"))
            return
        self.send(dict(type="result", id=msg["id"], success=True))
        if msg["type"] == "subscribe_entities":
            assert sorted(msg["entity_ids"]) == ["light.desk", "scene.work", "sensor.temp"]
            self.send(dict(type="event", id=msg["id"], event=dict(a={
                "sensor.temp": dict(s="22", a=dict(unit_of_measurement="°C")),
                "light.desk": dict(s="off"), "scene.work": dict(s="unknown")})))


with Session() as s:
    obs, home = Server(True), Server(False)
    obs_file = s.config.with_name("obs.json")
    s.config.with_name("home-assistant.json").write_text(json.dumps(dict(url=home.url, secret="homeTestToken")))
    colors = dict(color_on="#cc3355", color_off="#12606b")
    keys = [dict(key=0, plugin="obs", settings=dict(action="record"), **colors),
            dict(key=1, plugin="obs", settings=dict(action="scene", scene="Slides"), **colors),
            dict(key=2, plugin="obs", settings=dict(action="live")),
            dict(key=3, plugin="home-assistant", settings=dict(entity="light.desk", action="toggle"), **colors),
            dict(key=4, plugin="home-assistant", settings=dict(entity="sensor.temp", action="toggle")),
            dict(key=5, plugin="home-assistant", settings=dict(entity="scene.work", action="on")),
            dict(key=6, profile="away")]
    s.save(dict(profiles=[dict(name="main", keys=keys), dict(name="away", keys=[dict(key=6, profile="main")])],
                plugins=[dict(name="obs"), dict(name="home-assistant")]))
    deck, app = s.plug_in(), s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.drawn) == 15)
    assert until(lambda: len(home.seen) >= 2), (home.errors, home.seen, home.connections)
    s.check("all visible entities share one subscription", home.connections == 1 and not home.errors, home.errors)
    s.check("OBS waits for credentials", obs.connections == 0)
    w.click_key(0)
    w.fill("side/form/service/address", obs.url)
    w.fill("side/form/service/secret", "studio123")
    w.click_on("side/form/service/connect")
    s.check("OBS address and password are private", obs_file.exists() and obs_file.stat().st_mode & 0o777 == 0o600 and
            json.loads(obs_file.read_text()) == dict(url=obs.url, secret="studio123") and
            all(t not in s.config.read_text() for t in ["studio123", "homeTestToken", obs.url, home.url]))
    assert until(lambda: len(obs.seen) >= 4), (obs.errors, len(obs.seen), obs.connections)
    s.check("all three OBS keys share an authenticated link", obs.connections == 1 and not obs.errors, obs.errors)
    s.check("no credentials in arguments", not s.processes("studio123") and not s.processes("homeTestToken"))

    def state_color(i, on):
        pixel = Image.open(io.BytesIO(deck.images[i])).convert("RGB").getpixel((3, 3))
        expected = bytes.fromhex(colors["color_on" if on else "color_off"][1:])
        return max(abs(a - b) for a, b in zip(pixel, expected)) < 15

    # The server seeing a request doesn't mean the client has its reply yet.
    s.check("stopped, inactive and off use their off colours", until(lambda: all(state_color(i, False) for i in (0, 1, 3))))
    w.click_key(1)
    w.click_on("side/form/option1/list1")
    w.shot("scenes.png")
    s.check("OBS scene choices appear in the form", until(lambda: w.place("side/form/option1/picks/pick2") is not None, 3))
    w.press("Escape")
    time.sleep(.3)

    def changes(i, act):
        before = deck.images[i]
        act()
        changed = until(lambda: deck.images[i] != before)
        time.sleep(.3)
        return changed

    s.check("program scene changes on press", changes(1, lambda: deck.tap(1)) and obs.current == "Slides")
    s.check("recording updates after the server replies", changes(0, lambda: deck.tap(0)) and obs.recording)
    s.check("the active scene and recording are lit", until(lambda: state_color(1, True) and state_color(0, True)))
    obs.recording = False
    s.check("stopping recording externally changes the key", changes(0, lambda: obs.send(
        dict(op=5, d=dict(eventType="RecordStateChanged", eventData=dict(outputActive=False))))))
    s.check("an external stop clears the recording colour", until(lambda: state_color(0, False)))
    deck.tap(2)
    deck.tap(4)
    time.sleep(.4)
    s.check("stream status and sensors are read only", not any(
        m["d"].get("requestType") == "ToggleStream" for m in obs.seen) and len(home.seen) == 2)
    s.check("live sensor changes redraw the key", changes(4, lambda: home.send(
        dict(type="event", id=1, event=dict(c={"sensor.temp": {"+": dict(s="19")}})))))
    deck.tap(3)
    deck.tap(5)
    s.check("toggle light and activate scene", until(lambda: len(home.seen) >= 4) and [
        (m["service"], m["target"]["entity_id"]) for m in home.seen[2:]] == [
        ("toggle", "light.desk"), ("turn_on", "scene.work")])
    s.check("a press alone cannot change the light colour", state_color(3, False))
    home.send(dict(type="event", id=1, event=dict(c={"light.desk": {"+": dict(s="on")}})))
    s.check("the confirmed light state changes its colour", until(lambda: state_color(3, True)))
    before = len(obs.seen)
    obs.conn.shutdown(socket.SHUT_RDWR)
    s.check("OBS reconnects and asks for all state without replaying a press", until(lambda: len(obs.seen) >= before + 4, 10)
            and len([m for m in obs.seen if m["d"].get("requestType") == "ToggleRecord"]) == 1)
    deck.tap(6)
    s.check("hidden profiles close both connections", until(lambda: home.closed == 1 and obs.closed == 2))
    s.check("no live transport after leaving", until(lambda: not s.processes("websocket.create_connection")))
    deck.tap(6)
    s.check("both services resume on return", until(lambda: home.connections == 2 and obs.connections == 3))
    s.check("no protocol errors", not obs.errors and not home.errors, (obs.errors, home.errors))


with Session() as s:
    obs = Server(True)
    s.config.with_name("obs.json").write_text(json.dumps(dict(url=obs.url, secret="studio123")))
    log = s.folder / "finished"
    log.touch()
    finished = lambda: len(log.read_text().splitlines())
    count = lambda kind: sum(msg["d"].get("requestType") == kind for msg in obs.seen)
    studio = [dict(key=0, plugin="obs", settings=dict(action="start-recording")),
              dict(key=1, plugin="obs", settings=dict(action="stop-recording")),
              dict(key=2, plugin="obs", settings=dict(action="scene", scene="Slides")),
              dict(key=3, run=["sh", "-c", f"echo done >> {log}"]), dict(key=4, profile="Home")]
    plan = lambda *keys: [dict(profile="Studio", key=k) for k in keys]
    home = [dict(key=0, sequence=plan(2, 0, 3)), dict(key=1, sequence=plan(1, 3)),
            dict(key=2, sequence=plan(0, 3)), dict(key=4, profile="Studio")]
    s.save(dict(profiles=[dict(name="Studio", keys=studio), dict(name="Home", keys=home)],
                plugins=[dict(name="obs")]))
    deck = s.plug_in()
    app = s.start("--hidden")
    assert until(lambda: len(deck.drawn) == 15 and len(obs.seen) >= 4)
    deck.tap(0)
    assert until(lambda: obs.recording and count("GetRecordStatus") >= 3)
    deck.tap(0)
    s.check("a second direct Start reads the state and leaves recording on",
            until(lambda: count("GetRecordStatus") >= 4) and obs.recording and count("StartRecord") == 1)
    deck.tap(1)
    assert until(lambda: not obs.recording and count("StopRecord") == 1)
    deck.tap(4)
    assert until(lambda: obs.closed == obs.connections)
    obs.hold = "StartRecord"
    deck.tap(0)
    assert until(lambda: obs.pending is not None), (obs.seen, obs.errors)
    s.check("a hidden scene and recording step wait for the matching reply",
            obs.current == "Slides" and obs.recording and finished() == 0)
    obs.hold = ""
    obs.send(obs.pending)
    assert until(lambda: finished() == 1 and obs.closed == obs.connections)
    deck.tap(0)
    s.check("repeating a Studio preset avoids a second write and closes its temporary connection",
            until(lambda: finished() == 2 and obs.closed == obs.connections) and
            count("SetCurrentProgramScene") == 1 and count("StartRecord") == 2)
    obs.refuse = "StopRecord"
    deck.tap(1)
    assert until(lambda: count("StopRecord") == 2 and obs.closed == obs.connections)
    s.check("a refused stop prevents later actions", finished() == 2 and obs.recording)
    obs.refuse = ""
    deck.tap(1)
    assert until(lambda: finished() == 3 and not obs.recording)
    obs.drop = "StartRecord"
    deck.tap(2)
    assert until(lambda: count("StartRecord") == 3 and obs.closed == obs.connections)
    obs.drop = ""
    deck.tap(4)
    assert until(lambda: obs.closed < obs.connections and count("GetStreamStatus") >= 2)
    time.sleep(.5)
    s.check("returning to OBS cannot replay a lost action", count("StartRecord") == 3 and
            not obs.recording and finished() == 3 and not obs.errors, obs.errors)
    deck.tap(4)
    assert until(lambda: obs.closed == obs.connections)
    obs.pending = None
    obs.hold = "GetRecordStatus"
    deck.tap(2)
    assert until(lambda: obs.pending is not None)
    obs.hold = ""
    deck.tap(4)
    assert until(lambda: count("GetStreamStatus") >= 3)
    s.check("changing profiles during the initial read cancels the write",
            count("StartRecord") == 3 and not obs.recording and finished() == 3)
    s.check("a Studio preset never toggles recording or streaming",
            not count("ToggleRecord") and not count("ToggleStream") and app.alive())
