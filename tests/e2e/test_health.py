"""Plugin health distinguishes process failures from key failures and never replays a press."""
from harness import Session, Window, until


with Session() as s:
    tools = s.folder / "tools"
    tools.mkdir()
    (tools / "setsid").symlink_to("/usr/bin/setsid")
    check = tools / "check"
    log = s.folder / "checks"
    log.touch()
    check.write_text(f"""#!/bin/sh
echo "$1" >> {log}
if [ "$1" = flaky ] && [ ! -f {s.folder}/ready ]; then exit 4; fi
echo ready
""")
    check.chmod(0o755)
    plugin = tools / "custom"
    keys = [dict(key=i, plugin="command-status", settings=dict(command=f"check {name}", interval=3600),
                 run=["check", "pressed"])
            for i, name in enumerate(("flaky", "good"))]
    keys.extend([dict(key=2, plugin="custom"), dict(key=3, plugin="microphone"), dict(key=4, plugin="obs")])
    s.save(dict(profiles=[dict(name="Main", keys=keys)], plugins=[
        dict(name="command-status"), dict(name="custom", run=[str(plugin)]),
        dict(name="microphone"), dict(name="obs")]))
    deck = s.plug_in()
    path = s.env["PATH"]
    s.env["PATH"] = str(tools)  # No real wpctl, and no real devices.
    app = s.start()
    s.env["PATH"] = path
    w = Window(s, app)
    w.click_on("deck/top/settings")
    w.click_on("side/form/health")

    def row(index, field):
        return w.place(f"side/form/plugin-{index}/{field}")

    s.check("both a successful update and a failed check show up", until(lambda: row(0, "updated") and row(0, "error")))
    s.check("an executable that failed to start can be retried", row(1, "retry") and row(1, "waiting"))
    s.check("missing audio tools and an unconfigured account are reported",
            until(lambda: row(2, "error") and row(3, "error") and row(3, "retry")))
    w.shot("health.png")
    (s.folder / "ready").touch()
    w.click_on("side/form/plugin-0/retry")
    s.check("retry clears the error after success", until(lambda: not row(0, "error") and not row(0, "retry")))
    s.check("only the failed check runs again", log.read_text().splitlines() == ["flaky", "good", "flaky"], log.read_text())
    deck.tap(0)
    s.check("the press action still works independently", until(lambda: "pressed" in log.read_text()))
    # Build a long enough wait that the automatic restart cannot mask a broken retry button.
    for _ in range(3):
        w.click_on("side/form/plugin-1/retry")
    plugin.write_text(r"""#!/usr/bin/python3
import os, socket
s = socket.socket(socket.AF_UNIX)
s.connect(os.environ['BLOODDECK_SOCKET'])
s.sendall(b'{"event":"hello","name":"custom"}\n{"event":"set_label","key":2,"label":"Up"}\n')
while s.recv(4096):
    pass
""")
    plugin.chmod(0o755)
    w.click_on("side/form/plugin-1/retry")
    s.check("manual retry launches the repaired plugin immediately", until(lambda: row(1, "updated") and not row(1, "error"), 3))
    w.click_on("side/head/heading/back")
    s.check("Back returns to settings", w.place("side/form/health") and app.alive())
