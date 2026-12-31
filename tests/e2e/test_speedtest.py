"""Run the real curl against a private HTTPS speed server, with no Internet access."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import shutil
import ssl
import subprocess
import threading
import time

from PIL import Image

from harness import Session, Window, until

LATENCY = "/__down?bytes=0"
SMALL = "/__down?bytes=10000000"
LARGE = "/__down?bytes=25000000"
QUICK = [LATENCY, SMALL, "/__up"]
EXTENDED = [LATENCY, *([LARGE] * 4), "/__up"]


class Speed(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def reply(self, size):
        self.send_response(200)
        self.send_header("Content-Length", str(size))
        self.send_header("Cf-Ray", "0123456789abcdef-BNE")
        self.end_headers()
        block = bytes(65536)
        while size:
            chunk = block[:size]
            self.wfile.write(chunk)
            size -= len(chunk)

    def do_GET(self):
        assert self.path in (LATENCY, SMALL, LARGE)
        requests.append(self.path)
        if fail:
            return self.send_error(503)
        if reject_second and requests[-2:] == [LARGE, LARGE]:
            return self.send_error(403)
        if self.path == SMALL:
            assert release.wait(20)
        self.reply(int(self.path.split("=")[-1]))

    def do_POST(self):
        assert self.path == "/__up" and self.headers["Content-Type"] == "application/octet-stream"
        size = int(self.headers["Content-Length"])
        assert size == (25_000_000 if requests[-1] == LARGE else 2_000_000)
        while size:
            chunk = min(size, 65536)
            assert self.rfile.read(chunk) == bytes(chunk)
            size -= chunk
        requests.append(self.path)
        self.reply(0)


with Session() as s, ThreadingHTTPServer(("127.0.0.1", 0), Speed) as server:
    fail = False
    reject_second = False
    release = threading.Event()
    requests = []
    cert, key = s.folder / "cert.pem", s.folder / "key.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                    "-subj", "/CN=speed.cloudflare.com", "-addext", "subjectAltName=DNS:speed.cloudflare.com",
                    "-keyout", key, "-out", cert], check=True, capture_output=True)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(cert, key)
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    tools = s.folder / "tools"
    tools.mkdir()
    curl = tools / "curl"
    curl.write_text(f'''#!/usr/bin/python3
import os, sys, time
from pathlib import Path
args = sys.argv[1:]
urls = [a for a in args if "://" in a]
assert args[0] == "-q" and args.count("--next") == len(urls) - 1 and args.count("=https") == len(urls)
assert urls in [["https://speed.cloudflare.com" + path for path in parts] for parts in ({QUICK!r}, {EXTENDED!r})]
assert args.count("--data-binary") == 1 and "--fail-early" in args
assert any("%header{{cf-ray}}" in a for a in args)
if Path("{tools}/stall").exists():
    time.sleep(60)
cmd = ["{shutil.which("curl")}"]
for arg in args:
    cmd.append(arg)
    if arg in ("-q", "--next"):
        cmd.extend(["--cacert", "{cert}", "--noproxy", "*", "--connect-to",
                    "speed.cloudflare.com:443:127.0.0.1:{server.server_port}"])
os.execv(cmd[0], cmd)
''')
    curl.chmod(0o755)
    s.env["PATH"] = f"{tools}:{s.env['PATH']}"
    keys = [dict(key=0, plugin="speed-test", settings=dict(minutes=0, style="number")),
            dict(key=1, plugin="speed-test", settings=dict(minutes=0, shows="up")),
            dict(key=2, profile="away")]
    s.save(dict(profiles=[dict(name="main", keys=keys), dict(name="away", keys=[dict(key=2, profile="main")])],
                plugins=[dict(name="speed-test")]))
    deck, app = s.plug_in(), s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15)
    w.click_key(0)
    s.check("manual mode is quiet and explains data use", not requests and w.place("side/form/usage"))
    w.fill("side/form/option0", "60")
    w.press("Return")
    assert until(lambda: len(requests) >= 2)
    w.pick("side/form/option3", 1)
    assert until(lambda: s.entry(0)["settings"].get("size") == "extended")
    release.set()

    def both_rates():
        picture = Image.open(io.BytesIO(deck.images[0])).convert("RGB").transpose(Image.Transpose.ROTATE_180)
        down, up = picture.getpixel((9, 26)), picture.getpixel((9, 56))
        return down[2] > down[0] + 40 and up[0] > up[2] + 80

    s.check("enabling the schedule measures both rates", until(both_rates) and s.entry(0)["settings"]["minutes"] == 60, requests)
    s.check("changing size mid-transfer lets the current test finish without starting another",
            requests == QUICK, requests)
    w.pick("side/form/option3", 0)
    s.check("the editor shows the provider and the result", w.place("side/form/provider") and w.place("side/form/result"))
    w.shot("speedtest.png")
    w.pick("side/form/option2", 1)
    w.press("Escape")
    deck.tap(2)
    deck.tap(2)
    s.check("views, unit edits and multiple keys share one test", until(both_rates) and requests == QUICK, requests)
    fail = True
    deck.tap(1)
    w.click_on("deck/top/settings")
    w.click_on("side/form/health")
    retry = "side/form/plugin-0/retry"
    s.check("press runs early, a failed request reaches health", until(lambda: w.place(retry)) and len(requests) == 4)
    fail = False
    w.click_on(retry)
    s.check("retry clears the failure", until(both_rates) and len(requests) == 7 and not w.place(retry))
    w.click_key(0)
    w.pick("side/form/option3", 1)
    s.check("a size edit alone does not use data", until(lambda: s.entry(0)["settings"].get("size") == "extended")
            and len(requests) == 7)
    start = len(requests)
    reject_second = True
    deck.tap(0)
    w.click_on("deck/top/settings")
    w.click_on("side/form/health")
    s.check("HTTP 403 on the second sample stops the test before any upload and offers retry",
            until(lambda: w.place(retry)) and requests[start:] == EXTENDED[:3], requests)
    start = len(requests)
    reject_second = False
    w.click_on(retry)
    s.check("Extended retries with four 25 MB downloads and one 25 MB upload",
            until(lambda: len(requests) == start + len(EXTENDED), 15) and until(both_rates) and
            requests[start:] == EXTENDED and not w.place(retry), requests)
    w.click_key(0)
    w.shot("extended.png")
    start = len(requests)
    deck.tap(1)
    s.check("a manual key chooses its own test size", until(lambda: len(requests) == start + len(QUICK))
            and until(both_rates) and requests[start:] == QUICK, requests)
    (tools / "stall").touch()
    deck.tap(0)
    assert until(lambda: s.processes(str(curl)))
    deck.tap(2)
    s.check("leaving the profile reaps even a stalled input pipe", until(lambda: not s.processes(str(curl)), 1))
    server.shutdown()
