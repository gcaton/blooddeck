"""The window and tray icon as the desktop sees them, and every way to quit."""
import signal
import socket
import time

from harness import Session, Window, until

with Session() as s:
    seen = s.folder / "seen"
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "run": ["sh", "-c", f'echo "[$WAYLAND_DISPLAY]" > {seen}']}]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    s.check("GNOME draws the title bar", until(lambda: "_NET_FRAME_EXTENTS(CARDINAL) = 0, 0, 0, 0" not in (x := w.xprop("-id", str(w.id), "_NET_FRAME_EXTENTS")) and "=" in x))
    assert until(lambda: len(deck.images) == 15 and not deck.blank())
    deck.tap(0)
    until(seen.exists)
    time.sleep(0.2)
    s.check("programs still get Wayland", seen.read_text().strip() == f"[{s.env['WAYLAND_DISPLAY']}]", seen.read_text())
    until(lambda: s.desktop.tray_items)
    time.sleep(0.3)
    w.close()
    s.check("closing the window hides it", until(lambda: w.find() is None) and app.alive())
    seen.unlink()
    deck.tap(0)
    s.check("the hidden app keeps the keys visible and working", until(seen.exists) and not deck.blank())
    path = s.folder / "run/blooddeck.sock"
    with socket.socket(socket.AF_UNIX) as plugin:
        plugin.settimeout(3)
        plugin.connect(str(path))
        plugin.sendall(b'{"event":"hello","name":"example"}\n{"event":"show_window"}\n')
        s.check("a registered plugin still gets its view", b'"appear"' in plugin.recv(4096))
    other = s.start("--hidden")
    s.check("a plugin and a second login launch leave it hidden", other.exit_code() == 1 and app.alive() and not w.find())
    other = s.start()
    s.check("the launcher shows the original window", other.exit_code() == 0 and until(w.find) == w.id)
    s.check("there is still only one tray icon", len(s.desktop.tray_items) == 1)
    w.close()
    s.check("the same window can close to the tray again", until(lambda: not w.find()))
    s.desktop.tray_click()
    s.check("the tray icon shows it again", until(w.find) is not None)
    other = s.start()
    s.check("a visible window stays open on relaunch", other.exit_code() == 0 and w.find() == w.id and app.alive())
    s.desktop.tray_quit()
    s.check("the tray menu quits", app.exit_code() == 0, app.process.poll())
    s.check("Quit clears every key", until(deck.blank, 1))
    s.check("and says so", "quitting, Quit was chosen in the tray menu" in app.log.read_text())

    # A host from before launcher support reads to EOF without acknowledging.
    with socket.socket(socket.AF_UNIX) as old:
        old.bind(str(path))
        old.listen()
        old.settimeout(3)
        other = s.start()
        with old.accept()[0] as connection:
            connection.settimeout(3)
            while connection.recv(256):
                pass
        s.check("the old host stays in charge", other.exit_code() == 1 and path.is_socket())
        s.check("the launcher explains how to reach it", "Show window in the tray" in other.log.read_text())
        other = s.start()
        with old.accept()[0]:
            s.check("a silent host cannot hang the launcher", other.exit_code() == 1 and path.is_socket())

    # Closing that listener left a stale socket, as after a crash.
    app = s.start("--hidden")
    s.check("a new session can replace a stale socket", until(lambda: len(s.desktop.tray_items) == 2))
    s.check("restarting in the tray redraws the keys", until(lambda: not deck.blank()))
    # An unfinished external edit must not prevent reaching the running app.
    saved = s.config.read_text()
    s.save("{")
    other = s.start()
    s.check("the launcher opens a login session even during a config edit", other.exit_code() == 0 and Window(s, app).id is not None)
    s.check("reopening leaves the edit alone", s.config.read_text() == "{")
    s.save(saved)
    app.process.send_signal(signal.SIGTERM)
    s.check("SIGTERM quits and says so", app.exit_code() == 0 and "quitting, got signal 15" in app.log.read_text(), app.process.poll())
    s.check("SIGTERM clears every key", until(deck.blank, 1))
    s.check("the socket is cleaned up", not path.exists())

    app = s.start("--hidden")
    assert until(lambda: not deck.blank())
    app.process.send_signal(signal.SIGHUP)
    s.check("a terminal hangup clears the keys and releases the socket",
            app.exit_code() == 0 and until(deck.blank, 1) and not path.exists())

    s.save("{")
    other = s.start()
    s.check("a failed first launch releases the socket", other.exit_code() == 1 and not path.exists())
    s.check("the config error is reported", "config.json: bad JSON" in other.log.read_text())
    s.save(saved)

    path.write_text("keep")
    other = s.start()
    s.check("a file in the way stays untouched", other.exit_code() == 1 and path.is_file() and path.read_text() == "keep")
    path.unlink()

    del s.env["DBUS_SESSION_BUS_ADDRESS"]
    app = s.start("--hidden")
    w = Window(s, app)
    s.check("without a tray the window shows even if asked to hide", True)
    assert until(lambda: not deck.blank())
    w.click_key(0)
    w.fill("side/form/name/label", "draft")
    external = s.load()
    external["profiles"][0]["keys"][0]["label"] = "other"
    s.save(external)
    w.close()
    s.check("closing it then quits and says so", app.exit_code() == 0 and "there is no tray icon" in app.log.read_text(), app.process.poll())
    s.check("quitting with a pending edit preserves an external change", s.load() == external)
    s.check("closing without a tray clears every key", until(deck.blank, 1))

    # A failed launch should leave the blank deck alone and release the socket.
    del s.env["DISPLAY"], s.env["WAYLAND_DISPLAY"]
    before = deck.drawn.copy()
    started = s.folder / "started"
    s.save(dict(profiles=[dict(name="main", keys=[])], plugins=[dict(name="example", run=["touch", str(started)])]))
    app = s.start()
    s.check("a missing display stops startup before drawing or running plugins",
            app.exit_code() == 2 and not path.exists() and deck.drawn == before and not started.exists())
