"""The bundled Key Light plugin against two loopback HTTP lamps and a private Avahi listing."""
import json
import shlex
import shutil
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from harness import Session, Window, until


class Light(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.reads += 1
        self.reply()

    def do_PUT(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert self.headers.get_content_type() == "application/json"
        assert request["numberOfLights"] == len(request["lights"]) == 1
        fields = request["lights"][0]
        self.server.state.update(fields)
        self.server.writes.append(fields)
        self.reply()

    def reply(self):
        assert self.path == "/elgato/lights"
        data = json.dumps({"numberOfLights": 1, "lights": [self.server.state]}).encode()
        self.send_response(503 if self.server.offline else 200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


@contextmanager
def lamp(name, brightness):
    with ThreadingHTTPServer(("127.0.0.1", 0), Light) as server:
        server.name = f"elgato-key-light-air-{name}.local"
        server.state = dict(on=0, brightness=brightness, temperature=200)
        server.reads, server.writes, server.offline = 0, [], False
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()


def discovery(s, lamps):
    """The same light can be announced twice. No test may contact a real light."""
    tools = s.folder / "tools"
    tools.mkdir()
    browse = tools / "avahi-browse"
    records = [f"=;eth0;{proto};Key\\032Light\\032Air\\032{i};_elg._tcp;local;{l.name};127.0.0.1;{l.server_port};"
               for i, l in enumerate(lamps) for proto in ("IPv4", "IPv6")]
    browse.write_text("#!/bin/sh\ncat <<'END'\n" + "\n".join(records) + "\nEND\n")
    browse.chmod(0o755)
    curl = tools / "curl"
    real_curl = shutil.which("curl")
    assert real_curl, "The Key Light plugin needs curl"
    urls = "|".join(f"http://127.0.0.1:{l.server_port}/elgato/lights" for l in lamps)
    curl.write_text(f'#!/bin/sh\nfor url do :; done\ncase "$url" in {urls}) exec {shlex.quote(real_curl)} "$@";; *) exit 1;; esac\n')
    curl.chmod(0o755)
    s.env["PATH"] = f"{tools}:{s.env['PATH']}"


def key(n, action="toggle", **settings):
    return {"key": n, "plugin": "keylight", "settings": dict(action=action, **settings)}


with lamp("left", 35) as a, lamp("right", 70) as b, Session() as s:
    discovery(s, [a, b])
    s.save({"profiles": [{"name": "main", "keys": []}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    w.fill("side/head/search", "elgato")
    w.click_on("side/form/plugin-keylight/install")
    w.take("keylight")
    s.check("installed through the library", s.load()["plugins"] == [{"name": "keylight"}])
    s.check("discovery without writes", until(lambda: a.reads and b.reads) and not a.writes and not b.writes)
    s.check("the form shows live readings", until(lambda: w.place("side/form/option0/detail")))
    w.click_on("side/form/option0/list0")
    w.shot("lights.png")
    s.check("one choice per lamp in the open form", w.place("side/form/option0/picks/pick4") and not w.place("side/form/option0/picks/pick5"))
    w.click_on("side/form/option0/picks/pick3")
    settings = lambda: s.entry(0).get("settings", {})
    s.check("a lamp is saved by name", until(lambda: settings().get("light") == a.name), settings())
    w.pick("side/form/option3", 8)
    w.fill("side/form/option7", "7100")
    w.press("Return")
    s.check("the form rejects an out-of-range temperature", until(lambda: w.place("side/actions/error")) and settings().get("kelvin") != 7100)
    w.fill("side/form/option7", "4000")
    w.press("Return")
    s.check("only the temperature field shows", w.place("side/form/option6") is None and until(lambda: settings().get("kelvin") == 4000))
    deck.tap(0)
    s.check("temperature alone, on the chosen lamp", until(lambda: a.writes == [{"temperature": 250}]) and not b.writes, a.writes)
    w.pick("side/form/option3", 5)
    w.fill("side/form/option6", "45")
    w.press("Return")
    assert until(lambda: settings().get("brightness") == 45)
    deck.tap(0)
    s.check("brightness alone leaves the lamp off and keeps its temperature", until(lambda: a.state == dict(on=0, brightness=45, temperature=250)) and a.writes[-1] == {"brightness": 45})
    w.pick("side/form/option3", 9)
    w.shot("preset.png")
    w.fill("side/form/option6", "101")
    w.press("Return")
    s.check("the form rejects an out-of-range brightness", until(lambda: w.place("side/actions/error")) and settings()["brightness"] == 45)
    w.fill("side/form/option6", "65")
    w.press("Return")
    assert until(lambda: settings().get("brightness") == 65)
    deck.tap(0)
    s.check("one preset applies both and turns on", until(lambda: a.writes[-1] == dict(on=1, brightness=65, temperature=250)), a.writes)
    w.pick("side/form/option0", 1)
    w.fill("side/form/option1", "127.0.0.1")
    w.fill("side/form/option2", str(b.server_port))
    w.press("Return")
    s.check("manual address, no macro controls", not w.place("side/form/record") and until(lambda: settings().get("host") == "127.0.0.1" and settings().get("port") == b.server_port))
    deck.tap(0)
    s.check("manual port reaches the other lamp", until(lambda: b.writes == [dict(on=1, brightness=65, temperature=250)]))
    w.pick("side/form/option3", 3)
    w.fill("side/form/option4", "5")
    w.press("Return")
    assert until(lambda: settings().get("step") == 5)
    deck.tap(0)
    s.check("the brightness step from the form is used", until(lambda: b.writes[-1] == {"brightness": 70}))
    w.pick("side/form/option3", 7)
    w.fill("side/form/option5", "500")
    w.press("Return")
    assert until(lambda: settings().get("kelvin_step") == 500)
    deck.tap(0)
    s.check("the kelvin step from the form is used", until(lambda: b.writes[-1] == {"temperature": 222}))
    w.press("Escape")
    time.sleep(0.3)

    a.state.update(on=1, brightness=35, temperature=200)
    b.state.update(on=0, brightness=70, temperature=200)
    a.writes.clear()
    b.writes.clear()
    before = a.reads, b.reads
    keys = [
        key(0), key(1, "brighter", step=15), key(2, "dimmer", step=5), key(3, "warmer"), key(4, "cooler"),
        key(5, light=a.name, style="ring"), key(6, light=b.name), key(7, light="absent.local"),
        key(8, "on"), key(9, "off"), key(10, "brightness", brightness=40), key(11, "temperature", kelvin=3500),
        key(12, "preset", brightness=60, kelvin=5000), {"key": 14, "profile": "away"},
    ]
    s.save({"profiles": [{"name": "main", "keys": keys}, {"name": "away", "keys": []}], "plugins": [{"name": "keylight"}]})
    assert until(lambda: s.processes("--plugin keylight") and deck.drawn[6] > 1)
    assert until(lambda: a.reads > before[0] and b.reads > before[1])
    assert until(lambda: len({deck.images[k] for k in (6, 7, 13)}) == 3)
    # Wait for the deck to finish drawing the mixed group after the previous preset.
    time.sleep(0.25)
    w.shot("actions.png")
    deck.tap(0)
    s.check("mixed group turns off together, once per device", until(lambda: a.writes == b.writes == [dict(on=0)]))
    off = deck.images[6]
    deck.tap(0)
    s.check("all turn on and individual keys follow", until(lambda: a.state["on"] == b.state["on"] == 1 and deck.images[6] != off))
    a.state["brightness"] = 10  # a change from another app between polls
    deck.tap(1)
    s.check("each gets brighter from its own fresh value", until(lambda: (a.state["brightness"], b.state["brightness"]) == (25, 85)))
    deck.tap(2)
    s.check("each gets dimmer", until(lambda: (a.state["brightness"], b.state["brightness"]) == (20, 80)))
    deck.tap(3)
    s.check("warmer", until(lambda: a.state["temperature"] == b.state["temperature"] == 211))
    deck.tap(4)
    s.check("cooler", until(lambda: a.state["temperature"] == b.state["temperature"] == 200))
    deck.tap(7)
    s.check("missing lamp never targets the group", len(a.writes) == len(b.writes) == 6)
    b.offline = True
    deck.tap(9)
    s.check("a failed read skips only that lamp", until(lambda: a.state["on"] == 0 and b.state["on"] == 1) and len(b.writes) == 6)
    b.offline = False
    deck.tap(8)
    s.check("a lamp can recover", until(lambda: len(b.writes) == 7 and a.state["on"] == b.state["on"] == 1))
    b.state["temperature"] = 0
    deck.tap(10)
    s.check("a malformed reading prevents a write", until(lambda: a.state["brightness"] == 40) and len(b.writes) == 7)
    b.state["temperature"] = 200
    b.state["on"] = 0
    s.check("polls pick up outside changes", until(lambda: deck.images[6] == off))
    deck.tap(14)
    time.sleep(0.4)
    reads = a.reads + b.reads
    time.sleep(2.5)
    s.check("no polling with the profile hidden", a.reads + b.reads == reads)
    s.check("the app and plugin stayed up", app.alive() and "stopped" not in app.log.read_text(), app.log.read_text())


with lamp("desk", 33) as a, lamp("fill", 76) as b, lamp("other", 15) as c, Session() as s:
    discovery(s, [a, b, c])
    s.save({"profiles": [{"name": "main", "keys": [key(0)]}], "plugins": [{"name": "keylight"}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: a.reads and b.reads and c.reads)
    w.click_key(0)
    w.click_on("side/form/option0/capture")
    settings = lambda: s.entry(0)["settings"]
    s.check("capture stores each light without sending a write",
            until(lambda: settings().get("members", {}).get(b.name, {}).get("brightness") == 76)
            and settings()["members"][a.name] == dict(brightness=33, kelvin=5000)
            and not (a.writes or b.writes or c.writes), settings())
    w.click_on("side/form/option0/remove2")
    s.check("one light can be excluded", until(lambda: set(settings()["members"]) == {a.name, b.name}), settings())
    w.fill("side/form/option0/brightness0", "46")
    w.press("Return")
    assert until(lambda: settings()["members"][a.name]["brightness"] == 46)
    deck.tap(0)
    s.check("group presets apply independent brightness levels",
            until(lambda: a.writes and b.writes) and a.writes[-1]["brightness"] == 46
            and b.writes[-1]["brightness"] == 76 and not c.writes, (a.writes, b.writes, c.writes))
