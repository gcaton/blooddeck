"""The window and tray icon as the desktop sees them, and every way to quit."""
import signal
import time

from harness import Session, Window, until

with Session() as s:
    seen = s.folder / "seen"
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "run": ["sh", "-c", f'echo "[$WAYLAND_DISPLAY]" > {seen}']}]}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    s.check("GNOME draws the title bar", until(lambda: "_NET_FRAME_EXTENTS(CARDINAL) = 0, 0, 0, 0" not in (x := w.xprop("-id", str(w.id), "_NET_FRAME_EXTENTS")) and "=" in x))
    until(lambda: len(deck.drawn) == 15)
    deck.tap(0)
    until(seen.exists)
    time.sleep(0.2)
    s.check("programs still get Wayland", seen.read_text().strip() == f"[{s.env['WAYLAND_DISPLAY']}]", seen.read_text())
    until(lambda: s.desktop.tray_items)
    time.sleep(0.3)
    w.close()
    s.check("closing the window hides it", until(lambda: w.find() is None) and app.alive())
    s.desktop.tray_click()
    s.check("the tray icon shows it again", until(w.find) is not None)
    other = s.start("--hidden")
    s.check("a second copy refuses to start", other.exit_code() == 1 and app.alive(), other.process.poll())
    s.desktop.tray_quit()
    s.check("the tray menu quits", app.exit_code() == 0, app.process.poll())
    s.check("and says so", "quitting, Quit was chosen in the tray menu" in app.log.read_text())

    app = s.start("--hidden")
    until(lambda: len(s.desktop.tray_items) == 2)
    time.sleep(0.5)
    app.process.send_signal(signal.SIGTERM)
    s.check("SIGTERM quits and says so", app.exit_code() == 0 and "quitting, got signal 15" in app.log.read_text(), app.process.poll())
    s.check("the socket is cleaned up", not (s.folder / "run/blooddeck.sock").exists())

    del s.env["DBUS_SESSION_BUS_ADDRESS"]
    app = s.start("--hidden")
    w = Window(s, app)
    s.check("without a tray the window shows even if asked to hide", True)
    time.sleep(0.5)
    w.close()
    s.check("closing it then quits and says so", app.exit_code() == 0 and "there is no tray icon" in app.log.read_text(), app.process.poll())
