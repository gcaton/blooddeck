"""Plugin actions retain their owner across profile changes, moves and reconnects."""
import json
import socket
import time

from harness import Session, Window, until


def key(n, plugin, **settings):
    return dict(key=n, plugin=plugin, settings=settings)


with Session() as s:
    tools = s.folder / "tools"
    tools.mkdir()
    log = tools / "ops"
    log.touch()
    default = tools / "mic"
    default.write_text("23")
    audio = tools / "wpctl"
    audio.write_text(r"""#!/bin/sh
id="$2"
if [ "$id" = "@DEFAULT_AUDIO_SOURCE@" ]; then id=$(/bin/cat "$MIC"); fi
case "$1" in
inspect) printf 'id %s, type PipeWire:Interface:Node\n * object.serial = "serial-%s"\n' "$id" "$id" ;;
get-volume)
    if [ -e "$MIC.$id" ] && [ "$(/bin/cat "$MIC.$id")" = 1 ]; then
        echo 'Volume: 0.80 [MUTED]'
    else
        echo 'Volume: 0.80'
    fi ;;
set-mute) echo "$3" > "$MIC.$id"; echo "$2 $3" >> "$OPS" ;;
*) exit 2 ;;
esac
""")
    audio.chmod(0o755)
    notify = tools / "notify-send"
    notify.write_text('#!/bin/sh\necho "$*" >> "$NOTICES"\n')
    notify.chmod(0o755)
    notices = tools / "alerts"
    notices.touch()
    s.env.update(PATH=str(tools), OPS=str(log), MIC=str(default), NOTICES=str(notices))
    ops = lambda: log.read_text().splitlines()
    talk = key(0, "microphone", press="talk")
    a = [talk, key(1, "timer", minutes=0, seconds=2, alert="notify"), key(2, "stopwatch"),
         key(5, "macro", steps="a, 100ms, b", repeat="toggle"), key(6, "counter", count=2, step=2),
         key(7, "microphone", press="talk"), dict(key=14, profile="B")]
    b = [key(1, "timer", minutes=10), key(2, "stopwatch"), key(3, "timer", minutes=10),
         key(4, "stopwatch"), key(6, "counter", count=99, step=3), dict(key=13, profile="A", label="Back"),
         key(14, "counter", count=43, hold="zero")]
    plugins = [dict(name=n) for n in ("microphone", "timer", "stopwatch", "counter", "macro")]
    config = dict(profiles=[dict(name="A", keys=a), dict(name="B", keys=b)], plugins=plugins)
    s.save(config)
    d = s.plug_in()
    app = s.start("--hidden")
    assert until(lambda: len(d.images) == 15 and all(d.images[i] != d.images[13] for i in (0, 1, 2, 5, 6))), app.log.read_text()
    d.tap(1)
    d.tap(2)
    d.hold(0)
    assert until(lambda: ops() == ["23 0"])
    default.write_text("46")
    d.hold(0, 6, 14)
    s.check("switching profiles mutes the input originally opened for Talk", until(lambda: ops() == ["23 0", "23 1"]), ops())
    d.hold()
    s.check("the counter saves to its original profile", until(lambda: s.entry(6, 0)["settings"] == dict(count=4, step=2)), s.load())
    s.check("a simultaneous switch leaves the other counter intact", s.entry(6, 1)["settings"] == dict(count=99, step=3))
    s.check("a stray release cannot reset a counter", s.entry(14, 1)["settings"]["count"] == 43)
    s.check("a hidden timer fires its alert", until(lambda: "Time is up" in notices.read_text()))
    s.check("other timers and stopwatches stay idle", d.images[1] == d.images[3] and d.images[2] == d.images[4])
    d.tap(13)
    assert until(lambda: d.images[13] == d.images[8] and d.images[0] != d.images[8])
    d.tap(5)
    typed = s.folder / "typed"
    assert until(lambda: typed.stat().st_size > 0)
    with socket.socket(socket.AF_UNIX) as con:
        con.settimeout(3)
        con.connect(str(s.folder / "run/blooddeck.sock"))
        con.sendall(b'{"event":"hello","name":"unrelated"}\n')
        s.check("an empty view explicitly lists zero keys", json.loads(con.recv(4096))["keys"] == [])
        time.sleep(.3)
        before = typed.stat().st_size
        s.check("another connection leaves a macro playing", until(lambda: typed.stat().st_size > before, 2))
    d.tap(5)
    d.hold(0, 7)
    assert until(lambda: ops()[-2:] == ["46 0", "46 0"])
    d.hold(7)
    time.sleep(.25)
    s.check("a second hold keeps the mic live", ops()[-1] == "46 0")
    d.unplug()
    s.check("unplugging cancels the final hold", until(lambda: ops()[-1] == "46 1"))
    d = s.plug_in()
    assert until(lambda: len(d.images) == 15)
    d.hold(0)
    assert until(lambda: ops()[-1] == "46 0")
    config = s.load()
    config["profiles"][0]["keys"][0]["settings"]["press"] = ""
    s.save(config)
    s.check("editing the binding ends Talk", until(lambda: ops()[-1] == "46 1"))
    d.hold(7)
    assert until(lambda: ops()[-1] == "46 0")
    s.desktop.tray_quit()
    assert app.exit_code() == 0
    s.check("quitting also mutes the original input", until(lambda: ops()[-1] == "46 1"), ops())


with Session() as s:
    timer = lambda n: key(n, "timer", minutes=5)
    s.save(dict(profiles=[dict(name="A", keys=[timer(0), timer(1)]), dict(name="B", keys=[timer(3)])],
                plugins=[dict(name="timer")]))
    d = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: len(d.images) == 15 and d.images[0] == d.images[1] != d.images[8])
    d.tap(0)
    assert until(lambda: d.images[0] != d.images[1])
    w.drag(w.key_place(0)[:2], w.key_place(6)[:2], via=[(w.middle("deck/strip/profile1"), 1.)])
    assert until(lambda: (s.entry(6, 1) or {}).get("plugin") == "timer" and s.entry(0, 0) is None)
    assert until(lambda: d.images[6] != d.images[8] and d.images[3] != d.images[8])
    time.sleep(.3)
    before = d.images[6]
    s.check("a running timer follows its key to another profile", d.images[6] != d.images[3] and until(lambda: d.images[6] != before, 3))
