"""Smoke-test the user install separately from the native suites. Run with just e2e-flatpak."""
import os
from pathlib import Path
import re
import subprocess

from harness import GLib, Session, Window, until

ID = "io.github.gcaton.blooddeck"


class FlatpakWindow(Window):
    def find(self):
        # _NET_WM_PID is relative to the sandbox. Only our test runs on this display.
        for w in re.findall(r"0x[0-9a-f]+", self.xprop("-root", "_NET_CLIENT_LIST")):
            if '"Blooddeck-window"' in self.xprop("-id", w, "WM_CLASS"):
                return int(w, 16)


def launcher(session):
    """Use the exported branch, architecture and executable on the private desktop."""
    path = Path(session.env["FLATPAK_USER_DIR"]) / "exports/share/applications" / f"{ID}.desktop"
    assert path.is_file(), f"Missing {path}. Run just flatpak first."
    entry = GLib.KeyFile()
    entry.load_from_file(str(path), GLib.KeyFileFlags.NONE)
    _, command = GLib.shell_parse_argv(entry.get_string("Desktop Entry", "Exec"))
    assert Path(command[0]).name == "flatpak" and command[1] == "run" and command[-1] == ID, command
    return [
        *command[:-1], "--user", "--die-with-parent", "--no-documents-portal", "--no-a11y-bus",
        "--unshare=network", "--nodevice=all", "--device=dri", "--no-talk-name=org.freedesktop.Flatpak",
        "--nofilesystem=host:reset", f"--filesystem={session.folder}",
        *[f"--env={name}={session.env[name]}" for name in (
            "BLOODDECK_DEVICE", "BLOODDECK_UINPUT", "BLOODDECK_MONITOR", "BLOODDECK_PLACES")],
        ID,
    ]


with Session() as s:
    # Keep only the location of the installation. Flatpak puts app data under the
    # test HOME and both launches have to share the test's own runtime directory.
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    s.env.setdefault("FLATPAK_USER_DIR", str(data / "flatpak"))
    s.env["XDG_CACHE_HOME"] = str(s.folder / "cache")
    socket = s.folder / "run/app" / ID / "blooddeck.sock"
    config = s.folder / "home/.var/app" / ID / "config/blooddeck/config.json"
    command = launcher(s)
    with (s.folder / "app.log").open("a") as log:
        app = subprocess.Popen(command, env=s.env, stdout=log, stderr=log)
        try:
            assert until(lambda: s.desktop.tray_items or app.poll() is not None, 12) and app.poll() is None, "Flatpak failed to start"
            w = FlatpakWindow(s, app)
            s.check("a first launch creates its own config", config.is_file())
            s.check("the socket belongs to the test", socket.is_socket())
            w.click_on("deck/top/settings")
            w.close()
            s.check("closing hides the Flatpak", until(lambda: not w.find()) and app.poll() is None)
            second = subprocess.run(command, env=s.env, stdout=log, stderr=log, timeout=12)
            s.check("the launcher restores the original window", second.returncode == 0 and until(w.find) == w.id)
            s.check("the same panel stays open", w.place("side/form/model") is not None)
            s.check("only one tray icon", len(s.desktop.tray_items) == 1)
            s.desktop.tray_quit()
            s.check("Quit ends the session", app.wait(timeout=10) == 0 and not socket.exists())
        finally:
            if app.poll() is None:
                app.terminate()
                app.wait(timeout=5)
