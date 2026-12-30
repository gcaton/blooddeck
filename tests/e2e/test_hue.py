"""An isolated HTTPS bridge with an event stream, a link button and fake lights."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import queue
import ssl
import subprocess
import sys
import threading
import time
import uuid

from PIL import Image

from harness import Session, Window, until

BRIDGE = "001788fffe012345"
SECRET = "fake-hue-application-key"
LAMP, PLUG, OFFICE, GROUP, SCENE, HALL, MOTION, TEMP, LUX, RADIO = (str(uuid.uuid4()) for _ in range(10))
ROOT = "/clip/v2/resource"


class Hue(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass  # The plugin closes TLS before HTTP when the bridge ID is wrong.

    def log_message(self, *args):
        pass

    def reply(self, body):
        raw = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def body(self):
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    def do_POST(self):
        assert self.path == "/api" and not self.headers.get("hue-application-key")
        assert self.body()["devicetype"].startswith("blooddeck#")
        self.server.pairs += 1
        if not self.server.link:
            return self.reply([dict(error=dict(type=101))])
        self.reply([dict(success=dict(username=SECRET))])

    def check_key(self):
        self.server.auth += 1
        assert self.headers["hue-application-key"] == SECRET

    def do_GET(self):
        self.check_key()
        if self.path == "/eventstream/clip/v2":
            assert self.headers["Accept"] == "text/event-stream"
            chunked = self.server.streams == 0
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            if chunked:
                self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            self.server.streams += 1

            def write(data):
                if chunked:
                    self.wfile.write(f"{len(data):x}\r\n".encode() + data + b"\r\n")
                else:
                    self.wfile.write(data)

            try:
                while True:
                    try:
                        message = self.server.events.get(timeout=.3)
                        if message is None:
                            return
                        write(b"id: 1\ndata: " + json.dumps([message]).encode() + b"\n\n")
                    except queue.Empty:
                        write(b": keepalive\r\n\r\n")
            except OSError:
                pass
            finally:
                self.server.closed += 1
                self.close_connection = True
            return
        if self.path == ROOT:
            self.server.reads += 1
            return self.reply(dict(errors=[], data=list(self.server.resources.values())))
        resource = self.server.resources[self.path.split("/")[-1]]
        assert self.path == f"{ROOT}/{resource['type']}/{resource['id']}"
        self.reply(dict(errors=[], data=[resource]))

    def do_PUT(self):
        self.check_key()
        target = self.path.split("/")[-1]
        resource = self.server.resources[target]
        assert self.path == f"{ROOT}/{resource['type']}/{target}"
        change = self.body()
        self.server.writes.append((target, change))
        if self.server.fail:
            return self.reply(dict(errors=[dict(description="Unavailable")], data=[]))
        if "recall" in change:
            change = dict(status=dict(active="static"))
        update(target, **change)
        self.reply(dict(errors=[], data=[dict(rtype=resource["type"], rid=target)]))


def update(identifier, **change):
    r = bridge.resources[identifier]
    r.update(change)
    bridge.events.put(dict(type="update", data=[dict(id=identifier, type=r["type"], **change)]))


def configure(s, bridge):
    """The test replaces the CA and port in its Python wrapper. No test
    permissions or TLS bypass are needed in the shipped program."""
    cert, key = s.folder / "cert.pem", s.folder / "key.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                    "-nodes", "-days", "1", "-subj", f"/CN={BRIDGE}", "-keyout", key, "-out", cert],
                   check=True, stderr=subprocess.PIPE)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    bridge.socket = context.wrap_socket(bridge.socket, server_side=True)
    bridge.streams = bridge.closed = bridge.reads = bridge.auth = bridge.pairs = 0
    bridge.events, bridge.writes = queue.Queue(), []
    bridge.link = bridge.fail = False
    bridge.resources = {r["id"]: r for r in [
        dict(id=LAMP, type="light", metadata=dict(name="Desk"), on=dict(on=False), dimming=dict(brightness=42),
             color_temperature=dict(mirek=250), color=dict(xy=dict(x=.1, y=.2))),
        dict(id=PLUG, type="light", metadata=dict(name="Heater", archetype="plug"), on=dict(on=False)),
        dict(id=OFFICE, type="room", metadata=dict(name="Study")),
        dict(id=GROUP, type="grouped_light", owner=dict(rid=OFFICE), on=dict(on=True)),
        dict(id=SCENE, type="scene", group=dict(rid=OFFICE), metadata=dict(name="Read")),
        dict(id=HALL, type="device", metadata=dict(name="Hall")),
        dict(id=RADIO, type="zigbee_connectivity", owner=dict(rid=HALL), status="connected"),
        dict(id=MOTION, type="motion", owner=dict(rid=HALL), motion=dict(motion_report=dict(motion=False))),
        dict(id=TEMP, type="temperature", owner=dict(rid=HALL), temperature=dict(temperature_report=dict(temperature=21.5))),
        dict(id=LUX, type="light_level", owner=dict(rid=HALL), light=dict(light_level_report=dict(light_level=20001)))
    ]}
    tools = s.folder / "tools"
    tools.mkdir()
    python = tools / "python3"
    python.write_text(f"""#!{sys.executable} -u
import http.client, re, ssl, sys
assert sys.argv[1:4] == ['-I', '-u', '-c']
source = sys.argv[4]
original = re.search('-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----', source, re.S)[0]
ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).load_verify_locations(cadata=original)
http.client.HTTPSConnection.default_port = {bridge.server_port}
exec(source.replace(original, {cert.read_text().strip()!r}), {{}})
""")
    python.chmod(0o755)
    avahi = tools / "avahi-browse"
    avahi.write_text("#!/bin/sh\n[ \"$2\" = _hue._tcp ] || exit 1\necho '=;eth0;IPv4;Hue;_hue._tcp;local;hue.local;127.0.0.1;443;'\n")
    avahi.chmod(0o755)
    s.env["PATH"] = f"{tools}:{s.env['PATH']}"
    threading.Thread(target=bridge.serve_forever, daemon=True).start()


def hue(index, **settings):
    return dict(key=index, plugin="hue", settings=settings)


def lit(jpeg):
    pixels = Image.open(io.BytesIO(jpeg)).convert("RGB")
    return sum(n for n, (r, g, b) in pixels.getcolors(pixels.width ** 2)
               if r > 200 and g > 150 and b < 130) > pixels.width ** 2 / 2


def red_bulb(jpeg):
    pixels = Image.open(io.BytesIO(jpeg)).convert("RGB")
    return sum(n for n, (r, g, b) in pixels.getcolors(pixels.width ** 2)
               if r > 180 and g < 90 and b < 90) > pixels.width ** 2 / 50


with ThreadingHTTPServer(("127.0.0.1", 0), Hue) as bridge, Session() as s:
    configure(s, bridge)
    credentials = s.config.with_name("hue.json")
    s.save(dict(profiles=[dict(name="Main", keys=[])]))
    deck, app = s.plug_in(), s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.drawn) == 15)
    w.fill("side/head/search", "philips")
    w.click_on("side/form/plugin-hue/install")
    w.click_on("side/form/group0/row0/item-hue")
    deck.tap(0)
    s.check("no network request before pairing", not bridge.pairs and not bridge.auth)
    w.fill("side/form/bridge/ip", "127.1")
    w.click_on("side/form/bridge/pair")
    s.check("reject invalid address", until(lambda: w.place("side/actions/error")) and not bridge.pairs)
    w.fill("side/form/bridge/ip", "")
    w.click_on("side/form/bridge/pair")
    assert until(lambda: bridge.pairs > 0)
    s.check("waits for the physical button", not credentials.exists())
    bridge.link = True
    assert until(lambda: bridge.reads), (bridge.pairs, bridge.streams, bridge.closed, bridge.auth)
    s.check("one private connection file", json.loads(credentials.read_text()) ==
            dict(address="127.0.0.1", id=BRIDGE, secret=SECRET) and credentials.stat().st_mode & 0o777 == 0o600)
    s.check("bridge key never in process arguments", not s.processes(SECRET))
    assert until(lambda: w.place("side/form/bridge/actions/forget"))
    w.pick("side/form/option1", 1)
    s.check("select a light by name", until(lambda: s.entry(0).get("settings", {}).get("light") == LAMP))
    w.shot("light.png")
    deck.tap(0)
    s.check("toggle power on", until(lambda: bridge.writes == [(LAMP, dict(on=dict(on=True)))]))
    w.pick("side/form/option4", 5)
    w.fill("side/form/option6", "101")
    w.press("Return")
    s.check("editor rejects an invalid brightness", until(lambda: w.place("side/actions/error")))
    w.fill("side/form/option6", "35")
    w.press("Return")
    assert until(lambda: s.entry(0)["settings"].get("brightness") == 35)
    deck.tap(0)
    s.check("set brightness", until(lambda: bridge.writes[-1] == (LAMP, dict(on=dict(on=True), dimming=dict(brightness=35)))))
    w.pick("side/form/option4", 7)
    w.click_on("side/form/light-colors/swatches/color0")
    s.check("a colour swatch sets the lamp colour independently of the key background",
            until(lambda: s.entry(0)["settings"].get("rgb") == "#ff0000") and not s.entry(0).get("color"))
    s.check("the key shows the chosen colour", until(lambda: red_bulb(deck.images[0])))
    w.shot("color.png")
    w.pick("side/form/option1", 2)
    s.check("a smart plug switches to power controls only", until(lambda: s.entry(0)["settings"].get("action") == "toggle")
            and w.place("side/form/option4/segments/pick2") and not w.place("side/form/option8"))
    w.pick("side/form/option0", 3)
    w.pick("side/form/option9", 1)
    assert until(lambda: s.entry(0)["settings"].get("sensor") == HALL)
    s.check("no actions on a sensor", not w.place("side/form/option4"))
    w.click_on("side/form/option10/list10")
    s.check("the sensor picker offers overview, motion, temperature and lux only",
            w.place("side/form/option10/picks/pick3") and not w.place("side/form/option10/picks/pick4"))
    w.click_on("side/form/option10/picks/pick0")
    s.check("private binding never becomes key settings", not any(t in s.config.read_text() for t in (BRIDGE, SECRET, "127.0.0.1")))
    time.sleep(.3)
    still = deck.images[0]
    w.shot("clear.png")
    update(MOTION, motion=dict(motion_report=dict(motion=True)))
    assert until(lambda: deck.images[0] != still and lit(deck.images[0]))
    w.shot("motion.png")
    bright = deck.images[0]
    update(TEMP, temperature=dict(temperature_report=dict(temperature=23.5)))
    s.check("temperature changes on the lit motion tile", until(lambda: deck.images[0] != bright))
    hot = deck.images[0]
    update(LUX, light=dict(light_level_report=dict(light_level=15001)))
    s.check("lux changes independently", until(lambda: deck.images[0] != hot))
    mixed = deck.images[0]
    update(MOTION, motion=dict(motion_report=dict(motion=False)))
    s.check("motion clears", until(lambda: deck.images[0] != mixed and not lit(deck.images[0])))
    deck.tap(0)
    s.check("sensor press and setting changes make no writes", len(bridge.writes) == 2)
    w.press("Escape")
    time.sleep(.25)

    keys = [hue(0, kind="sensor", sensor=HALL),
            hue(1, kind="sensor", sensor=HALL, shows="temperature"),
            hue(2, kind="sensor", sensor=HALL, shows="lux"),
            hue(3, kind="sensor", sensor=HALL, shows="motion"),
            hue(4, light=PLUG), hue(5, light=PLUG, action="brightness", brightness=45),
            hue(6, light=LAMP, action="color", rgb="#ff0000"),
            hue(7, light=LAMP, action="temperature", kelvin=4000),
            hue(8, kind="grouped_light", grouped_light=GROUP),
            hue(9, kind="scene", scene=SCENE),
            hue(10, light=LAMP, action="dimmer", step=10),
            hue(11, light=LAMP, action="toggle"),
            dict(key=14, profile="Away")]
    away = [dict(key=0, sequence=[dict(profile="Main", key=i) for i in (9, 4)]),
            dict(key=14, profile="Main")]
    s.save(dict(plugins=[dict(name="hue")], profiles=[dict(name="Main", keys=keys), dict(name="Away", keys=away)]))
    assert until(lambda: deck.images[3] != deck.images[13] and deck.images[11] != deck.images[13])
    time.sleep(.3)
    update(MOTION, motion=dict(motion_report=dict(motion=True)))
    s.check("both motion keys light up", until(lambda: all(lit(deck.images[i]) for i in (0, 3))))
    time.sleep(.2)
    w.shot("devices.png")
    readings = [deck.images[i] for i in range(4)]
    update(LUX, light=dict(light_level_report=dict(light_level=25001)))
    s.check("only overview and light level change on lux event", until(lambda: deck.images[2] != readings[2])
            and deck.images[1] == readings[1] and deck.images[3] == readings[3] and deck.images[0] != readings[0])
    s.check("all keys share one snapshot and event stream", bridge.streams == bridge.reads == 1)
    update(RADIO, status="connectivity_issue")
    s.check("losing the sensor clears the alert", until(lambda: not lit(deck.images[0]) and not lit(deck.images[3])))
    update(MOTION, motion=dict(motion_report=dict(motion=False)))
    update(RADIO, status="connected")
    update(MOTION, motion=dict(motion_report=dict(motion=True)))
    s.check("motion resumes when the sensor comes back", until(lambda: lit(deck.images[0]) and lit(deck.images[3])))
    bridge.writes.clear()
    deck.tap(4)
    deck.tap(5)
    s.check("smart plugs switch, but never dim", until(lambda: bridge.writes == [(PLUG, dict(on=dict(on=True)))]))
    for index in (6, 7, 8, 9, 10):
        deck.tap(index)
    s.check("colour, white, group, scene and dimmer reach the right targets", until(lambda: bridge.writes[1:] == [
        (LAMP, dict(on=dict(on=True), color=dict(xy=dict(x=.7006, y=.2993)))),
        (LAMP, dict(on=dict(on=True), color_temperature=dict(mirek=250))),
        (GROUP, dict(on=dict(on=False))), (SCENE, dict(recall=dict(action="active"))),
        (LAMP, dict(dimming_delta=dict(action="down", brightness_delta=10)))]))
    bridge.resources[LAMP]["on"]["on"] = False  # a change before the event arrives
    deck.tap(11)
    s.check("toggle reads fresh power", until(lambda: bridge.writes[-1] == (LAMP, dict(on=dict(on=True)))))
    deck.tap(14)
    s.check("last hidden key closes the stream", until(lambda: bridge.closed == 1))
    bridge.writes.clear()
    bridge.fail = True
    deck.tap(0)
    assert until(lambda: bridge.writes)
    time.sleep(.4)
    s.check("an API error in HTTP 200 stops the sequence", bridge.writes == [(SCENE, dict(recall=dict(action="active")))])
    bridge.fail = False
    bridge.writes.clear()
    deck.tap(0)
    s.check("the hidden scene and plug can be invoked", until(lambda: [target for target, _ in bridge.writes] == [SCENE, PLUG]))
    deck.tap(14)
    assert until(lambda: bridge.reads == 2)
    assert until(lambda: lit(deck.images[0]))
    bridge.events.put(None)
    s.check("a lost stream clears the motion indicator", until(lambda: bridge.closed == 2 and not lit(deck.images[0])))
    s.check("automatic reconnect gets a fresh snapshot without replaying any presses",
            until(lambda: bridge.reads == 3 and lit(deck.images[0]), 12) and len(bridge.writes) == 2)
    w.click_key(5)
    w.pick("side/form/option4", 2)
    assert until(lambda: s.entry(5)["settings"].get("action") == "off")
    w.click_key(0)
    assert until(lambda: w.place("side/form/option9"))
    w.wheel(down=False)
    w.wheel(down=False)
    time.sleep(.35)
    w.shot("sensor-panel.png")
    w.click_on("side/form/bridge/actions/forget")
    s.check("forget closes the stream and removes the file", until(lambda: not credentials.exists() and bridge.closed == 3))
    w.fill("side/form/bridge/ip", "127.0.0.1")
    w.press("Return")
    s.check("manual pairing", until(lambda: bridge.reads == 4))
    s.desktop.tray_quit()
    assert app.exit_code() == 0 and until(lambda: bridge.closed == 4)
    # Simulate an IP that now belongs to a different, also trusted bridge.
    stored = json.loads(credentials.read_text())
    stored["id"] = "001788fffe111111"
    credentials.write_text(json.dumps(stored))
    auth = bridge.auth
    app = s.start()
    w = Window(s, app)
    w.click_key(0)
    assert until(lambda: w.place("side/form/bridge/actions/forget"))
    time.sleep(.6)
    deck.tap(4)
    s.check("wrong bridge ID never receives the saved credential", bridge.auth == auth)
    s.check("no secrets, shutdown errors or crashes", app.alive() and all(term not in app.log.read_text()
            for term in (SECRET, "Broken pipe", "stopped")))
    bridge.shutdown()
