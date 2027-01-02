"""What the end-to-end tests share: a private desktop, a pretend deck and the app itself.

Each Session has its own folders, D-Bus session bus, tray host and headless GNOME compositor, so
nothing shows on the real desktop and nothing touches the real config or deck. The deck is a pty
that the app opens because BLOODDECK_DEVICE names it.

What hotkeys and macros type goes to a file, since a virtual keyboard would type into the real desktop.
"""
import collections
import contextlib
import ctypes as C
import io
import json
import os
import pathlib
import pty
import re
import select
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import tty

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib
from PIL import Image

KEYS = 15

# How each kind of deck talks, written down apart from the app's own table.
Model = collections.namedtuple("Model", "product columns rows pixels wire")
MK2 = Model("0080", 5, 3, 72, "modern")
BUILDS = pathlib.Path(os.environ["BLOODDECK_E2E_BUILDS"])
APP = BUILDS / "blooddeck-window"
COUNTER = BUILDS / "blooddeck-counter"
PLUGIN = pathlib.Path(__file__).with_name("plugin.py")

BUS_CONFIG = """<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig><type>session</type><listen>unix:path={path}</listen><policy context="default">
<allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/>
</policy></busconfig>"""

GNOME = "org.gnome.ScreenSaver"
IDLE = "org.gnome.Mutter.IdleMonitor"

WATCHER = Gio.DBusNodeInfo.new_for_xml(
    """<node><interface name="org.kde.StatusNotifierWatcher">
<method name="RegisterStatusNotifierItem"><arg type="s" direction="in"/></method>
</interface></node>""").interfaces[0]


def until(condition, timeout=6):
    """Waits for `condition` to hold and returns its last value."""
    end = time.monotonic() + timeout
    while True:
        value = condition()
        if value or time.monotonic() > end:
            return value
        time.sleep(0.03)


class Deck:
    """The far end of the pty the app takes for a deck."""

    def __init__(self, link, model=MK2):
        self.link, self.model = link, model
        self.drawn = collections.Counter()
        self.images = {}
        self.order = []  # the keys in the order they were drawn
        self.pause = 0  # seconds that each picture takes, to act as a slow deck
        self.main, self.sub = pty.openpty()
        tty.setraw(self.sub)
        os.symlink(os.ttyname(self.sub), link)
        self.stop = False
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()

    def _read(self):
        data, parts = b"", {}
        while not self.stop:
            if not select.select([self.main], [], [], 0.05)[0]:
                continue
            try:
                data += os.read(self.main, 65536)
            except OSError:
                return
            length = 8191 if self.model.wire == "original" else 1024
            while len(data) >= length:
                r, data = data[:length], data[length:]
                if self.model.wire == "modern":
                    if r[0] != 2 or r[1] != 7:
                        continue
                    key, page, last, body = r[2], r[6] | r[7] << 8, r[3], r[8:8 + (r[4] | r[5] << 8)]
                else:
                    if r[0] != 2 or r[1] != 1:
                        continue
                    first = 1 if self.model.wire == "original" else 0
                    key, page, last, body = self.wire_key(r[5] - 1), r[2] - first, r[4], r[16:]
                    if first:
                        body = body[:(54 + 3 * self.model.pixels ** 2) // 2]
                parts[key] = (parts.get(key, b"") if page else b"") + body
                if last == 1:
                    self.images[key] = parts[key]
                    self.drawn[key] += 1
                    self.order.append(key)
                    time.sleep(self.pause)

    def wire_key(self, key):
        """The first Stream Deck counts each row from the right."""
        n = self.model.columns
        return key // n * n + n - 1 - key % n if self.model.wire == "original" else key

    def hold(self, *keys):
        report = bytearray(512)
        report[0] = 1
        first = 4 if self.model.wire == "modern" else 1
        if first == 4:
            report[2] = self.model.columns * self.model.rows
        for key in keys:
            report[first + self.wire_key(key)] = 1
        os.write(self.main, report)

    def tap(self, key):
        self.hold(key)
        time.sleep(0.15)
        self.hold()
        time.sleep(0.25)

    def picture(self, key):
        """A key's picture, upright, for decks that take theirs upside down."""
        return Image.open(io.BytesIO(self.images[key])).convert("RGB").rotate(180)

    def middle(self, key):
        """The colour in the middle of a key."""
        return Image.open(io.BytesIO(self.images[key])).convert("RGB").getpixel((self.model.pixels // 2,) * 2)

    def blank(self):
        """Every screen has received a black picture, allowing for JPEG rounding."""
        for key in range(self.model.columns * self.model.rows):
            if key not in self.images:
                return False
            picture = Image.open(io.BytesIO(self.images[key])).convert("RGB")
            if any(high > 3 for _, high in picture.getextrema()):
                return False
        return True

    def unplug(self):
        os.unlink(self.link)
        self.stop = True
        self.thread.join()
        os.close(self.sub)
        os.close(self.main)


class Desktop:
    """A session bus with a tray host, and GNOME's compositor drawing to nowhere."""

    def __init__(self, folder, env):
        self.tray_items = []
        run = folder / "run"
        config = folder / "bus.conf"
        config.write_text(BUS_CONFIG.format(path=run / "bus"))
        self.processes = [subprocess.Popen(["dbus-daemon", f"--config-file={config}", "--nofork"], env=env)]
        assert until((run / "bus").exists), "the private session bus did not start"
        env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={run}/bus"
        self.loop = GLib.MainLoop()
        ready = threading.Event()
        self.thread = threading.Thread(target=self._host_tray, args=(env["DBUS_SESSION_BUS_ADDRESS"], ready), daemon=True)
        self.thread.start()
        assert ready.wait(5), "the tray host did not start"
        names = folder / "display"
        script = f'echo "$DISPLAY $WAYLAND_DISPLAY $XAUTHORITY" > {names}.new; mv {names}.new {names}; exec sleep infinity'
        mutter = ["mutter", "--headless", "--wayland", "--wayland-display=e2e", "--virtual-monitor", "1600x1100"]
        log = open(folder / "mutter.log", "w")
        self.processes.append(subprocess.Popen([*mutter, "--", "sh", "-c", script], env=env, stdout=log, stderr=log))
        assert until(names.exists, 20), f"the compositor did not start, see {folder}/mutter.log"
        env["DISPLAY"], env["WAYLAND_DISPLAY"], env["XAUTHORITY"] = names.read_text().split()
        os.environ["XAUTHORITY"] = env["XAUTHORITY"]  # for our own connection in Window
        env["XDG_CURRENT_DESKTOP"] = "GNOME"

    def _host_tray(self, address, ready):
        context = GLib.MainContext.new()
        context.push_thread_default()
        self.loop = GLib.MainLoop.new(context, False)
        flags = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
        self.bus = Gio.DBusConnection.new_for_address_sync(address, flags, None, None)
        self.bus.set_exit_on_close(False)

        def called(_bus, _sender, _path, _interface, _method, args, invocation):
            self.tray_items.append(args[0])
            invocation.return_value(None)

        self.bus.register_object("/StatusNotifierWatcher", WATCHER, called, None, None)
        Gio.bus_own_name_on_connection(self.bus, "org.kde.StatusNotifierWatcher", Gio.BusNameOwnerFlags.NONE, None, None)
        self._call("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "GetId", None)
        ready.set()
        self.loop.run()

    def _call(self, name, path, interface, method, args):
        return self.bus.call_sync(name, path, interface, method, args, None, Gio.DBusCallFlags.NONE, 3000, None)

    def tray_click(self):
        """Clicks the newest tray icon."""
        self._call(self.tray_items[-1], "/StatusNotifierItem", "org.kde.StatusNotifierItem", "Activate", GLib.Variant("(ii)", (0, 0)))

    def tray_quit(self):
        """Picks Quit in the newest tray icon's menu."""
        self.tray_pick(2)

    def tray_pick(self, item):
        args = GLib.Variant("(isvu)", (item, "clicked", GLib.Variant("s", ""), 0))
        self._call(self.tray_items[-1], "/Menu", "com.canonical.dbusmenu", "Event", args)

    def close(self):
        self.loop.quit()
        for p in reversed(self.processes):
            p.terminate()
            p.wait()


class Screen:
    """Answers for how long nobody touched the desktop, and whether it is locked."""
    def __init__(self, s):
        self.idle = 0
        self.locked = False
        self.queries = []
        # Mutter already owns the real idle monitor on the harness bus.
        path = s.folder / "run/screen"
        config = s.folder / "screen.conf"
        config.write_text(BUS_CONFIG.format(path=path))
        self.daemon = subprocess.Popen(["dbus-daemon", f"--config-file={config}", "--nofork"], env=s.env)
        s.desktop.processes.append(self.daemon)
        assert until(path.exists)
        self.address = s.env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={path}"
        self.ready = threading.Event()
        s.desktop.loop.get_context().invoke_full(GLib.PRIORITY_DEFAULT, self.serve)
        assert self.ready.wait(5)

    def serve(self):
        flags = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
        self.bus = Gio.DBusConnection.new_for_address_sync(self.address, flags, None, None)
        self.bus.set_exit_on_close(False)
        for name, path, method, kind in [(GNOME, "/org/gnome/ScreenSaver", "GetActive", "b"),
                                         (IDLE, "/org/gnome/Mutter/IdleMonitor/Core", "GetIdletime", "t")]:
            info = Gio.DBusNodeInfo.new_for_xml(f'<node><interface name="{name}"><method name="{method}">'
                                                f'<arg type="{kind}" direction="out"/></method></interface></node>')
            self.bus.register_object(path, info.interfaces[0], self.answer, None, None)
            self.bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "RequestName",
                               GLib.Variant("(su)", (name, 0)), None, Gio.DBusCallFlags.NONE, 3000, None)
        self.ready.set()
        return False

    def answer(self, _bus, _sender, _path, _interface, method, _args, invocation):
        self.queries.append(method)
        value = GLib.Variant("(b)", (self.locked,)) if method == "GetActive" else GLib.Variant("(t)", (self.idle,))
        invocation.return_value(value)

    def lock(self, locked):
        self.locked = locked
        self.bus.emit_signal(None, "/org/gnome/ScreenSaver", GNOME, "ActiveChanged", GLib.Variant("(b)", (locked,)))


class App:
    """The running app."""

    def __init__(self, session, *args):
        self.session = session
        self.log = session.folder / "app.log"
        self.process = subprocess.Popen([APP, *args], env=session.env, stdout=subprocess.DEVNULL, stderr=open(self.log, "a"))
        self.pid = self.process.pid

    def alive(self):
        return self.process.poll() is None

    def exit_code(self, timeout=6):
        until(lambda: not self.alive(), timeout)
        return self.process.poll()

    def ticks(self, seconds):
        """Processor time used over the next `seconds`, in hundredths of a second."""
        def used():
            fields = pathlib.Path(f"/proc/{self.pid}/stat").read_text().rsplit(")", 1)[1].split()
            return int(fields[11]) + int(fields[12])
        before = used()
        time.sleep(seconds)
        return used() - before

    def open_files(self):
        """How many of each kind of file the app has open."""
        out = collections.Counter()
        for fd in pathlib.Path(f"/proc/{self.pid}/fd").iterdir():
            try:
                out[re.sub(r"\d+", "N", os.readlink(fd))] += 1
            except FileNotFoundError:
                pass
        return out

    def zombies(self):
        out = subprocess.run(["ps", "--ppid", str(self.pid), "-o", "stat="], capture_output=True, text=True).stdout
        return [line for line in out.split() if line.startswith("Z")]


class XKeyEvent(C.Structure):
    """An XKeyEvent or XButtonEvent, which are laid out alike."""
    _fields_ = [("type", C.c_int), ("serial", C.c_ulong), ("send_event", C.c_int), ("display", C.c_void_p),
                ("window", C.c_ulong), ("root", C.c_ulong), ("subwindow", C.c_ulong), ("time", C.c_ulong),
                ("x", C.c_int), ("y", C.c_int), ("x_root", C.c_int), ("y_root", C.c_int), ("state", C.c_uint),
                ("code", C.c_uint), ("same_screen", C.c_int), ("pad", C.c_char * 120)]


class XClientMessage(C.Structure):
    _fields_ = [("type", C.c_int), ("serial", C.c_ulong), ("send_event", C.c_int), ("display", C.c_void_p),
                ("window", C.c_ulong), ("message_type", C.c_ulong), ("format", C.c_int), ("data", C.c_long * 5),
                ("pad", C.c_char * 96)]


class Window:
    """The app's window, driven with made-up mouse and keyboard events."""
    SHIFT, CONTROL = 1, 4
    NAMES = {" ": "space", "-": "minus", "_": "underscore", "+": "plus", '"': "quotedbl", "/": "slash", ".": "period",
             "{": "braceleft", "}": "braceright", ":": "colon", "#": "numbersign"}

    def __init__(self, session, app):
        self.session, self.app = session, app
        self.x = C.CDLL("libX11.so.6")
        self.x.XOpenDisplay.restype = self.x.XStringToKeysym.restype = C.c_void_p
        self.x.XInternAtom.restype = C.c_ulong
        self.display = C.c_void_p(self.x.XOpenDisplay(session.env["DISPLAY"].encode()))
        self.id = until(self.find)
        assert self.id, "the app opened no window"
        self.width, self.height = self.size()

    def xprop(self, *args):
        return subprocess.run(["xprop", *args], env=self.session.env, capture_output=True, text=True).stdout

    def find(self):
        """The id of the app's window, if one is showing."""
        for w in re.findall(r"0x[0-9a-f]+", self.xprop("-root", "_NET_CLIENT_LIST")):
            if f"= {self.app.pid}\n" in self.xprop("-id", w, "_NET_WM_PID"):
                return int(w, 16)
        return None

    def _send(self, kind, mask, x=0, y=0, code=0, state=0):
        e = XKeyEvent(type=kind, window=self.id, root=self.x.XDefaultRootWindow(self.display),
                      time=int(time.monotonic() * 1000), x=x, y=y, state=state, code=code, same_screen=1)
        self.x.XSendEvent(self.display, C.c_ulong(self.id), 1, C.c_long(mask), C.byref(e))
        self.x.XFlush(self.display)

    def click(self, x, y):
        self._send(6, 64, x, y)
        time.sleep(0.05)
        self._send(4, 4, x, y, 1)
        time.sleep(0.05)
        self._send(5, 8, x, y, 1, 256)
        time.sleep(0.25)

    def drag(self, start, end, shot=None, via=()):
        """Presses at `start`, moves to `end` in steps and lets go there. On the way it stays at each place in
        `via` for that many seconds: ((x, y), seconds)."""
        x, y = start
        self._send(6, 64, x, y)
        time.sleep(0.05)
        self._send(4, 4, x, y, 1)
        for (to_x, to_y), stay in (*via, (end, 0.15)):
            for i in range(1, 9):
                time.sleep(0.03)
                self._send(6, 64, round(x + (to_x - x) * i / 8), round(y + (to_y - y) * i / 8), state=256)
            x, y = to_x, to_y
            time.sleep(stay)
        if shot:
            self.shot(shot)
        self._send(5, 8, to_x, to_y, 1, 256)
        time.sleep(0.25)

    def resize(self, width, height):
        """Asks for a new size, as dragging the window's corner does. Coordinates below follow it."""
        self.x.XResizeWindow(self.display, C.c_ulong(self.id), width, height)
        self.x.XFlush(self.display)
        time.sleep(0.6)
        self.width, self.height = self.size()

    def size(self):
        root, x, y, width, height, border, depth = C.c_ulong(), C.c_int(), C.c_int(), C.c_uint(), C.c_uint(), C.c_uint(), C.c_uint()
        self.x.XGetGeometry(self.display, C.c_ulong(self.id), *map(C.byref, (root, x, y, width, height, border, depth)))
        return width.value, height.value

    def places(self, *paths):
        """Where controls are, by their keys in views.blood below `all/root`: x, y, width and height, or None."""
        answer = self.session.folder / "places"
        answer.unlink(missing_ok=True)
        ask = answer.with_suffix(".half")
        ask.write_text("\n".join("all/root/" + p for p in paths))
        ask.rename(answer.with_suffix(".ask"))
        # The app answers when something happens, such as a move of the mouse where nothing is.
        for i in range(100):
            self._send(6, 64, 2 + i % 2, 2)
            if until(answer.exists, 0.1):
                break
        lines = answer.read_text().splitlines()
        return [None if line == "-" else tuple(map(float, line.split())) for line in lines]

    def place(self, path):
        return self.places(path)[0]

    def middle(self, path):
        """The middle of a control that must be there, scrolled into view if need be."""
        for _ in range(90):
            spot = until(lambda: self.place(path), 3)
            assert spot, f"there is no {path}"
            if spot != self.place(path):
                continue  # still scrolling
            x, y, width, height = spot
            if not path.startswith("side/form/"):
                break
            _, top, _, tall = self.place("side/form")
            if top - 1 <= y and y + height <= top + tall + 1:
                break
            self.wheel(down=y > top)
        return round(x + width / 2), round(y + height / 2)

    def click_on(self, path):
        self.click(*self.middle(path))

    def wheel(self, down):
        """Turns the mouse wheel over the side panel."""
        x, y, width, height = self.place("side/form")
        button = 5 if down else 4
        self._send(4, 4, round(x + width / 2), round(y + height / 2), button)
        self._send(5, 8, round(x + width / 2), round(y + height / 2), button)
        time.sleep(0.15)

    def fill(self, path, text):
        """Types into a field, in place of what is there."""
        self.click_on(path)
        self.clear()
        self.type(text)

    def pick(self, path, index):
        """Picks from one of the options in a form: a list that opens, or choices side by side."""
        if self.place(f"{path}/segments"):
            return self.click_on(f"{path}/segments/pick{index}")
        self.click_on(path + "/list" + path.rpartition("option")[2])
        self.click_on(f"{path}/picks/pick{index}")

    def press_does(self, index):
        """0 nothing, 1 app, 2 command, 3 hotkey, 4 named profile, 5 sequence, 6 previous profile, 7 next profile."""
        self.click_on("side/form/press/line/does")
        self.click_on(f"side/form/press/presses/pick{index}")

    def look(self, index):
        """Picks a look in the form."""
        self.click_on(f"side/form/looks/row{index // 3}/look{index}")

    def rename(self, label):
        """Types a label in the form and has it used at once."""
        self.fill("side/form/name/label", label)
        self.press("Return")

    def key_place(self, key):
        """The middle of a key, and its side."""
        x, y, side, _ = self.place(f"deck/middle/plate/grid/row{key // self.session.model.columns}/cell{key}/key{key}")
        return round(x + side / 2), round(y + side / 2), side

    def click_key(self, key):
        self.click(*self.key_place(key)[:2])

    def item(self, name):
        """The path of something in the library."""
        paths = [f"side/form/group{g}/row{r}/item-{name}" for g in range(5) for r in range(16)]
        for path, spot in zip(paths, self.places(*paths)):
            if spot:
                return path
        raise AssertionError(f"{name} is not in the library")

    def take(self, name):
        """Clicks something in the library."""
        self.click_on(self.item(name))

    def press(self, name, state=0):
        code = self.x.XKeysymToKeycode(self.display, C.c_ulong(self.x.XStringToKeysym(name.encode())))
        self._send(2, 1, code=code, state=state)
        self._send(3, 2, code=code, state=state)
        time.sleep(0.03)

    def type(self, text):
        for ch in text:
            self.press(self.NAMES.get(ch, ch), self.SHIFT if ch in '+"_{}:#' or ch.isupper() else 0)

    def clear(self):
        self.press("a", self.CONTROL)
        self.press("BackSpace")

    def close(self):
        """Does what the title bar's close button does."""
        atom = lambda name: self.x.XInternAtom(self.display, name, 0)
        m = XClientMessage(type=33, window=self.id, message_type=atom(b"WM_PROTOCOLS"), format=32)
        m.data[0] = atom(b"WM_DELETE_WINDOW")
        self.x.XSendEvent(self.display, C.c_ulong(self.id), 0, C.c_long(0), C.byref(m))
        self.x.XFlush(self.display)

    def shot(self, name):
        """Saves a picture of the window in the session's folder."""
        subprocess.run(["magick", "import", "-window", str(self.id), self.session.folder / name], env=self.session.env, capture_output=True)


class Session:
    """One test's private world. Prints each check and exits with a failure if any failed."""

    def __init__(self, model=MK2):
        self.model = model
        self.folder = pathlib.Path(tempfile.mkdtemp(prefix="blooddeck-e2e-"))
        self.failures = 0
        self.desktop = None

    def __enter__(self):
        folder = self.folder
        for name in ("run", "config/blooddeck", "data", "home", "no-sound"):
            (folder / name).mkdir(parents=True)
        (folder / "run").chmod(0o700)
        self.config = folder / "config/blooddeck/config.json"
        self.device = folder / "deck"
        (folder / "typed").touch()
        # Never listen to the real computer. This one hears nothing, and a test can put its own before it.
        recorder = folder / "no-sound/pw-record"
        recorder.write_text("#!/bin/sh\nexec /usr/bin/sleep infinity\n")
        recorder.chmod(0o755)
        real_cache = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
        self.env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "BLOODDECK_SOCKET")}
        self.env.update(HOME=str(folder / "home"), XDG_CONFIG_HOME=str(folder / "config"), XDG_DATA_HOME=str(folder / "data"),
                        XDG_RUNTIME_DIR=str(folder / "run"), XDG_CACHE_HOME=real_cache,
                        PATH=f"{folder}/no-sound:{os.environ['PATH']}", GSETTINGS_BACKEND="memory",
                        BLOODDECK_DEVICE=str(self.device), BLOODDECK_UINPUT=str(folder / "typed"),
                        BLOODDECK_MONITOR=str(folder / "monitor"), BLOODDECK_PRODUCT=self.model.product,
                        BLOODDECK_PLACES=str(folder / "places"))
        try:
            self.desktop = Desktop(folder, self.env)
        except BaseException:
            self._kill_all()
            raise
        return self

    def __exit__(self, kind, error, trace):
        for pid in self.processes("blooddeck-window"):
            os.kill(pid, signal.SIGTERM)
        until(lambda: not self.processes("blooddeck-window"), 3)
        if self.desktop:
            self.desktop.close()
        self._kill_all()
        log = self.folder / "app.log"
        if self.failures or error:
            print(f"app log:\n{log.read_text() if log.exists() else ''}\nfiles kept in {self.folder}")
        elif "BLOODDECK_E2E_KEEP" in os.environ:
            print(f"files kept in {self.folder}")
        else:
            shutil.rmtree(self.folder)
        sys.stdout.flush()
        if not error and self.failures:
            sys.exit(1)

    def _kill_all(self):
        for pid in self.processes(""):
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def check(self, name, passed, info=""):
        self.failures += not passed
        print("PASS" if passed else "FAIL", name, info if not passed or info else "", flush=True)

    def processes(self, text):
        """Processes started in this session, by us or by the app, with `text` in their command line."""
        mark, out = f"XDG_RUNTIME_DIR={self.folder}/run".encode(), []
        for p in pathlib.Path("/proc").iterdir():
            if not p.name.isdigit():
                continue
            try:
                if mark in (p / "environ").read_bytes().split(b"\0") and text in (p / "cmdline").read_text().replace("\0", " "):
                    out.append(int(p.name))
            except OSError:
                pass
        return sorted(out)

    def save(self, config):
        """Replaces the config file; text is written as it is."""
        self.config.write_text(config if isinstance(config, str) else json.dumps(config))

    def load(self):
        return json.loads(self.config.read_text())

    def entry(self, key, profile=0):
        return next((k for k in self.load()["profiles"][profile]["keys"] if k["key"] == key), None)

    def plug_in(self):
        return Deck(self.device, self.model)

    def start(self, *args):
        return App(self, *args)


class Helper:
    """Joins the app's socket and says it is the music helper."""

    def __init__(self, session):
        path = session.folder / "run/test.sock"
        self.socket = socket.socket(socket.AF_UNIX)
        assert until(lambda: self.socket.connect_ex(str(path)) == 0), "the app has no socket"
        self.socket.setblocking(False)
        self.data = b""
        self.views = []
        self.closed = False
        self.send(dict(event="hello", name="visual:music", contexts=True, parts=True))

    def send(self, *messages):
        self.socket.setblocking(True)
        self.socket.sendall(b"".join(json.dumps(m).encode() + b"\n" for m in messages))
        self.socket.setblocking(False)

    def frame(self, *values, **more):
        self.send(*(dict(event="set_frame", values=v, **more) for v in values))

    def told(self):
        """The settings of every view so far, None for a view without any."""
        try:
            while data := self.socket.recv(65536):
                self.data += data
            self.closed = True
        except BlockingIOError:
            pass
        *lines, self.data = self.data.split(b"\n")
        self.views += [m.get("settings") for m in map(json.loads, lines) if m["event"] == "appear"]
        return self.views


def replace_helper(s):
    """Moves the app's socket to where only this test looks, so that the real helper can't connect."""
    path = s.folder / "run/blooddeck.sock"
    assert until(path.exists), "the app has no socket"
    path.rename(path.with_name("test.sock"))
    # It may have been quicker than us.
    for pid in s.processes("--plugin visual:music"):
        with contextlib.suppress(ProcessLookupError):
            os.kill(pid, signal.SIGKILL)


def settled(deck):
    """Waits until no more pictures arrive and returns how often each key was drawn."""
    while True:
        before = deck.drawn.copy()
        time.sleep(0.4)
        if deck.drawn == before:
            return before


# A stand-in for pw-record that plays a tone of 100 Hz, unless there is a file `quiet` beside it.
# With a file `beat` the tone is only there for the first 100 ms of every 500.
RECORDER = r"""#!/usr/bin/python3
import array, json, math, os, pathlib, sys, time
tools = pathlib.Path(__file__).parent
with open(tools / "started", "a") as f:
    f.write(json.dumps([os.getpid(), sys.argv[1:], time.monotonic()]) + "\n")
# VERSION
sent, rest, start = 0, b"", time.monotonic()
while True:
    time.sleep(0.02)
    if (tools / "quiet").exists():
        sent, start = 0, time.monotonic()
        continue
    due = int((time.monotonic() - start) * 48000)
    beat = (tools / "beat").exists()
    tone = array.array("h", (0 if beat and i % 24000 >= 4800 else round(9000 * math.sin(2 * math.pi * 100 * i / 48000))
                             for i in range(sent, due)))
    sent, data = due, rest + tone.tobytes()
    # Always stop halfway through a sample.
    os.write(1, data[:-1])
    rest = data[-1:]
"""


def install(tools, version=""):
    """Replaces the recorder at once, as another one may be about to start."""
    recorder = tools / "new"
    recorder.write_text(RECORDER.replace("# VERSION", version))
    recorder.chmod(0o755)
    recorder.rename(tools / "pw-record")
