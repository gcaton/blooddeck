"""Check the status process and the independent press action with private executables."""
import json
from pathlib import Path
import socket
import subprocess
import time

from harness import BUILDS, Session, Window, until


with Session() as s:
    log = s.folder / "log"
    log.touch()
    tools = s.folder / "tools"
    tools.mkdir()
    check = tools / "check"
    check.write_text(r"""#!/bin/sh
echo "$1" >> "$LOG"
case "$1" in
    percent) echo '42%'; echo 'ignore line two' ;;
    bad) exit 4 ;;
    long) /usr/bin/head -c 50000 /dev/zero ;;
    slow) echo $$ > "$LOG.pid"; exec /bin/sleep 30 ;;
    closed) echo $$ > "$LOG.pid"; exec /bin/sleep 30 >&- ;;
    resume) /bin/sleep .5; echo Healthy ;;
    *) echo "$1" ;;
esac
""")
    check.chmod(0o755)
    for name in ("systemctl", "busctl"):
        tool = tools / name
        tool.write_text('#!/bin/sh\necho "$*" >> "$LOG"\nexit 1\n')
        tool.chmod(0o755)
    s.env.update(PATH=f"{tools}:{s.env['PATH']}", LOG=str(log))
    lines = lambda: log.read_text().splitlines()
    # Inspect actual protocol replies, including errors too small to read off a 72-pixel image.
    address = str(s.folder / "probe.sock")
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(address)
        listener.listen(1)
        listener.settimeout(5)
        with subprocess.Popen([BUILDS / "blooddeck-window", "--plugin", "command-status"],
                              env=dict(s.env, BLOODDECK_SOCKET=address)) as child:
            with listener.accept()[0] as conn, conn.makefile("r") as stream:
                conn.settimeout(6)
                assert json.loads(stream.readline())["name"] == "command-status"
                def show(*commands):
                    keys = [dict(key=i, context=10 + i, settings=dict(command=f"check {cmd}", timeout=1, interval=2,
                                 shows="percent" if cmd == "percent" else "")) for i, cmd in enumerate(commands)]
                    conn.sendall((json.dumps(dict(event="appear", keys=keys)) + "\n").encode())
                show("percent", "bad", "long", "slow", '"safe; echo literal"')
                replies = {}
                while len(replies) < 5:
                    message = json.loads(stream.readline())
                    if message["event"] == "set_reading":
                        replies[message["context"]] = message["reading"]
                s.check("a number is live in the editor", replies[10]["percent"] == 42 and replies[10]["detail"] == "42%")
                s.check("errors, oversized output and timeouts are distinct",
                        [replies[i]["value"] for i in (11, 12, 13)] == ["Exit 4", "Too long", "Timed out"], replies)
                s.check("quoted arguments stay literal", replies[14]["value"] == "safe; echo literal")
                show()
                time.sleep(.4)
                before = lines()
                time.sleep(2.2)
                s.check("hidden keys stop polling", before == lines())
                previous = (s.folder / "log.pid").read_text()
                show("slow")
                assert until(lambda: len(lines()) > len(before) and (s.folder / "log.pid").read_text().strip() not in ("", previous.strip()))
                show()
                pid = int((s.folder / "log.pid").read_text())
                s.check("leaving a profile cancels an in-flight check", until(lambda: not Path(f"/proc/{pid}").exists(), .8))
                show("closed")
                assert until(lambda: (s.folder / "log.pid").read_text().strip() not in ("", str(pid)))
                pid = int((s.folder / "log.pid").read_text())
                time.sleep(.1)
                show()
                s.check("cancellation works after stdout closes", until(lambda: not Path(f"/proc/{pid}").exists(), .7))
                show("resume")
                assert until(lambda: "resume" in lines())
                show("resume")
                s.check("a still-visible interrupted check runs again before its interval",
                        until(lambda: lines().count("resume") == 2, 1.5), lines())
                while True:
                    reply = json.loads(stream.readline())
                    if reply["event"] == "set_reading" and reply["context"] == 10:
                        s.check("refreshing a view never invents a timeout", reply["reading"]["value"] == "Healthy", reply)
                        break
                conn.shutdown(socket.SHUT_WR)
                assert child.wait(timeout=4) == 0

    log.write_text("")
    command = dict(command="check ready", interval=2)
    keys = [dict(key=0, plugin="command-status", settings=command, run=["check", "clicked"]),
            dict(key=1, plugin="command-status", settings=command),
            dict(key=2, plugin="lock", settings=dict(does="sleep", press="hold")), dict(key=3, plugin="lock")]
    s.save(dict(profiles=[dict(name="A", keys=keys)], plugins=[dict(name="command-status"), dict(name="lock")]))
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15 and "ready" in lines() and deck.images[2] != deck.images[14])
    s.check("keys share identical checks", lines() == ["ready"], lines())
    deck.tap(0)
    s.check("a press can launch an independent command", until(lambda: "clicked" in lines()))
    before = deck.images[2]
    deck.tap(2)
    time.sleep(.3)
    s.check("an accidental tap never sleeps", "suspend" not in lines())
    deck.hold(2)
    time.sleep(1.1)
    deck.hold()
    s.check("a hold requests sleep and shows its failure", until(lambda: "suspend" in lines() and deck.images[2] != before), lines())
    before = deck.images[3]
    deck.tap(3)
    s.check("the lock key shows a failed request", until(lambda: deck.images[3] != before and any("ScreenSaver" in line for line in lines())))
    w.click_key(0)
    s.check("the latest check reaches the editor", until(lambda: w.place("side/form/result") is not None))
