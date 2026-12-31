"""Drive idle time and lock signals without changing the real desktop."""
import subprocess
import threading
import time

from harness import BUS_CONFIG, Gio, GLib, Session, Window, until

POWER = "side/form/power/"
GNOME = "org.gnome.ScreenSaver"
IDLE = "org.gnome.Mutter.IdleMonitor"


class Screen:
    def __init__(self, s):
        self.idle = 0
        self.locked = False
        self.queries = []
        # Mutter already owns the real idle monitor on the harness bus.
        path = s.folder / "run/screen"
        config = s.folder / "screen.conf"
        config.write_text(BUS_CONFIG.format(path=path))
        s.desktop.processes.append(subprocess.Popen(["dbus-daemon", f"--config-file={config}", "--nofork"], env=s.env))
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


with Session() as s:
    screen = Screen(s)
    mark = s.folder / "pressed"
    s.save(dict(profiles=[dict(name="main", keys=[dict(key=0, color="#dd0000", run=["touch", str(mark)]),
                                                  dict(key=1, color="#008800"),
                                                  dict(key=2, sequence=[dict(key=0, profile="main", delay_ms=1500)])])],
                brightness=65))
    deck, app = s.plug_in(), s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15)
    w.click_on("deck/top/settings")
    s.check("idle and lock checks are opt-in", not screen.queries)
    w.click_on(POWER + "idle")
    w.click_on(POWER + "times/pick1")
    w.click_on(POWER + "segments/pick1")
    s.check("power settings are saved beside brightness", until(lambda: s.load().get("dim_after_minutes") == 1
            and s.load().get("off_when_locked") and set(screen.queries) == {"GetIdletime", "GetActive"}))
    w.shot("idle.png")
    before = s.config.read_bytes()
    screen.idle = 60000
    s.check("one minute dims the deck", until(lambda: w.place(POWER + "dimmed")))
    screen.idle = 0
    s.check("desktop activity wakes it", until(lambda: not w.place(POWER + "dimmed")))
    screen.idle = 65000
    assert until(lambda: w.place(POWER + "dimmed"))
    deck.tap(0)
    s.check("a press wakes it and still works", until(mark.exists) and not w.place(POWER + "dimmed"))
    mark.unlink()
    time.sleep(1.2)
    s.check("the next idle report cannot undo a deck wake", not w.place(POWER + "dimmed"))
    initial = deck.images[2]
    deck.tap(2)
    assert until(lambda: deck.images[2] != initial)
    screen.lock(True)

    def blank():
        return len(deck.images) == 15 and all(max(deck.middle(i)) < 4 for i in range(15))

    s.check("locking immediately blacks out all keys", until(blank, 3))
    deck.tap(0)
    time.sleep(1.2)
    s.check("locking cancels an outstanding multi-action delay", not mark.exists())
    s.check("a locked press is ignored and temporary levels were never saved",
            not mark.exists() and blank() and s.config.read_bytes() == before)
    c = s.load()
    c["profiles"][0]["keys"][1]["color"] = "#0000dd"
    s.save(c)
    time.sleep(1.5)
    s.check("reloading the config while locked leaves keys blank", blank())
    screen.lock(False)
    s.check("unlock draws the current keys", until(lambda: deck.middle(1)[2] > 150))
    deck.tap(0)
    s.check("new presses work after unlock", until(mark.exists))
    w.close()
    assert app.exit_code() == 0
    screen.lock(True)
    seen = deck.drawn[0]
    app = s.start()
    w = Window(s, app)
    s.check("a session already locked at startup also stays dark",
            until(lambda: deck.drawn[0] > seen and blank()) and deck.drawn[0] == seen + 1)
    screen.lock(False)
    s.check("the restarted app wakes too", until(lambda: deck.middle(1)[2] > 150))
    w.click_on("deck/top/settings")
    w.click_on(POWER + "segments/pick0")
    w.click_on(POWER + "idle")
    w.click_on(POWER + "times/pick0")
    screen.lock(True)
    count = len(screen.queries)
    time.sleep(1.5)
    s.check("disabling both stops queries and ignores subsequent locks",
            len(screen.queries) == count and deck.middle(1)[2] > 150 and
            "dim_after_minutes" not in s.load() and "off_when_locked" not in s.load())
