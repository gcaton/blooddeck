"""Multi-action keys run in order, even when the steps live on another profile."""
import json
import socket
import subprocess
import time

from harness import BUILDS, Session, Window, until


def ref(n):
    return dict(profile="Tools", key=n)


with Session() as s:
    # Drive the macro plugin directly to exercise the host's timeout signal
    # without waiting two minutes for the normal sequence deadline.
    address = str(s.folder / "timeout.sock")
    typed = s.folder / "typed"
    with socket.socket(socket.AF_UNIX) as host:
        host.bind(address)
        host.listen()
        host.settimeout(5)
        with subprocess.Popen([BUILDS / "blooddeck-window", "--plugin", "macro"],
                              env=dict(s.env, BLOODDECK_SOCKET=address)) as macro:
            with host.accept()[0] as conn, conn.makefile("r") as stream:
                conn.settimeout(4)
                assert json.loads(stream.readline())["name"] == "macro"
                def send(**message):
                    conn.sendall((json.dumps(message) + "\n").encode())
                send(event="invoke", ticket=80, settings=dict(steps="x, 700ms, y"))
                assert until(lambda: typed.stat().st_size)
                time.sleep(.1)
                before = typed.read_bytes()
                send(event="cancel", ticket=80)
                send(event="invoke", ticket=81, settings=dict(steps="900ms, z"))
                send(event="cancel")  # Only playback started by pressing a macro key.
                send(event="cancel", ticket=80)
                done = json.loads(stream.readline())
                s.check("timeout cancels only the matching playback", done["ticket"] == 81 and
                        done["event"] == "complete" and len(typed.read_bytes()) == 2 * len(before))
                conn.shutdown(socket.SHUT_WR)
                assert macro.wait(timeout=4) == 0
    typed.write_bytes(b"")
    tools = s.folder / "tools"
    tools.mkdir()
    log = s.folder / "actions"
    log.touch()
    lines = lambda: log.read_text().splitlines()
    audio = tools / "wpctl"
    audio.write_text(r"""#!/bin/sh
case "$1" in
list) [ "$3" = sinks ] && printf '31\tphones\tAudio/Sink\t*\n' ;;
set-default) echo "default $2" >> "$LOG" ;;
set-volume) echo "level $2 $3" >> "$LOG" ;;
get-volume) echo 'Volume: 0.6' ;;
*) exit 1 ;;
esac
""")
    audio.chmod(0o755)
    launch = tools / "meeting"
    launch.write_text('#!/bin/sh\necho "opened" >> "$LOG"\n')
    launch.chmod(0o755)
    s.env.update(PATH=f"{tools}:{s.env['PATH']}", LOG=str(log))
    meeting = [ref(i) for i in range(5)]
    bad = [ref(0), ref(5), ref(3), ref(4)]
    home = [dict(key=0, label="Meeting", sequence=meeting), dict(key=1, label="Fails", sequence=bad)]
    actions = [dict(key=0, plugin="audio-device", settings=dict(device="phones")),
               dict(key=1, plugin="mute", settings=dict(press="set", percent=61, device="phones")),
               dict(key=2, plugin="macro", settings=dict(steps="x, 700ms")),
               dict(key=3, run=["meeting"]), dict(key=4, profile="Calls"),
               dict(key=5, plugin="audio-device", settings=dict(device="unavailable"))]
    s.save(dict(profiles=[dict(name="Home", keys=home), dict(name="Tools", keys=actions),
                          dict(name="Calls", keys=[dict(key=14, label="Home", profile="Home")])],
                plugins=[dict(name=n) for n in ["audio-device", "mute", "macro"]]))
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15 and s.processes("--plugin macro"))
    time.sleep(.6)
    old = deck.images[1]
    deck.tap(1)
    s.check("a failed step prevents later work", until(lambda: lines() == ["default 31"] and deck.images[1] != old))
    time.sleep(.6)
    s.check("neither the app nor the destination profile opened", lines() == ["default 31"] and deck.images[14] == deck.images[8], lines())
    log.write_text("")
    deck.tap(0)
    assert until(lambda: (s.folder / "typed").stat().st_size)
    s.check("the macro waits before launching the app", lines() == ["default 31", "level 31 61%"], lines())
    s.check("after the macro, the app opens and the profile changes", until(lambda: "opened" in lines() and deck.images[14] != deck.images[8]), lines())
    deck.tap(14)
    assert until(lambda: deck.images[14] == deck.images[8])
    w.click_key(0)
    w.click_on("side/form/press/action1/delay-1")
    w.click_on("side/form/press/action1/delays/pick3")
    delayed = dict(ref(1), delay_ms=500)
    s.check("a delay can be added before a step", until(lambda: s.entry(0)["sequence"][1] == delayed))
    w.shot("multi-action.png")
    w.click_on("side/form/press/action1/edit/earlier")
    s.check("the delay moves with its step", until(lambda: s.entry(0)["sequence"][:2] == [delayed, ref(0)]))
    w.click_on("side/form/press/action0/delay-0")
    w.click_on("side/form/press/action0/delays/pick0")
    s.check("run immediately drops the delay field", until(lambda: s.entry(0)["sequence"][0] == ref(1)))
    w.click_on("side/form/press/action3/edit/remove")
    s.check("a step can be removed", until(lambda: ref(3) not in s.entry(0)["sequence"]))
    w.click_on("side/form/press/add")
    w.click_on("side/form/press/available/pick3")
    s.check("new steps go before a final profile switch", until(lambda: s.entry(0)["sequence"][-2:] == [ref(3), ref(4)]), s.entry(0))
    w.press("Escape")
    w.click_key(7)
    w.fill("side/head/search", "multi-action")
    w.take("multi-action")
    s.check("the library creates a new empty multi-action", until(lambda: (s.entry(7) or {}).get("sequence") == []))

# Keys in a single report belong to the profile that was visible at the start.
with Session() as s:
    old, new, step = [s.folder / name for name in ("old", "new", "step")]
    switch = dict(profile="A", key=2)
    a = [dict(key=0, sequence=[switch]), dict(key=1, run=["/usr/bin/touch", str(old)]),
         dict(key=2, profile="B"), dict(key=3, sequence=[dict(profile="A", key=4), switch]),
         dict(key=4, run=["/usr/bin/touch", str(step)])]
    b = [dict(key=1, run=["/usr/bin/touch", str(new)]), dict(key=14, label="Back", profile="A")]
    s.save(dict(profiles=[dict(name="A", keys=a), dict(name="B", keys=b)]))
    deck = s.plug_in()
    app = s.start("--hidden")
    assert until(lambda: len(deck.images) == 15)
    for key, via in ((2, "direct switch"), (0, "earlier multi-action"), (3, "later multi-action")):
        old.unlink(missing_ok=True)
        new.unlink(missing_ok=True)
        deck.hold(key, 1)
        assert until(lambda: deck.images[14] != deck.images[12] and (old.exists() or new.exists()))
        deck.hold()
        s.check(f"simultaneous {via} uses the original profile", old.exists() and not new.exists())
        if key == 3:
            s.check("the host step before the switch still runs", until(step.exists))
        deck.tap(14)
        assert until(lambda: deck.images[14] == deck.images[12])


with Session() as s:
    log = s.folder / "steps"
    log.touch()
    lines = lambda: log.read_text().splitlines()
    emit = s.folder / "emit"
    emit.write_text(f'#!/bin/sh\necho "$1" >> {log}\n')
    emit.chmod(0o755)
    keys = [dict(key=0, sequence=[dict(ref(0), delay_ms=1700)]),
            dict(key=1, run=[str(emit), "other"]), dict(key=2, profile="Tools")]
    s.save(dict(profiles=[dict(name="Home", keys=keys),
                          dict(name="Tools", keys=[dict(key=0, run=[str(emit), "delayed"])])]))
    deck = s.plug_in()
    app = s.start("--hidden")
    assert until(lambda: len(deck.images) == 15)
    start = time.monotonic()
    deck.tap(0)
    deck.tap(0)
    deck.tap(1)
    s.check("the deck responds during a delay", lines() == ["other"], lines())
    s.check("a timer resumes the sequence in the background", until(lambda: "delayed" in lines()) and
            time.monotonic() - start >= 1.65)
    time.sleep(.6)
    s.check("a second press during the wait cannot queue another run", lines() == ["other", "delayed"], lines())
    deck.tap(0)
    deck.tap(2)
    time.sleep(1.7)
    s.check("a profile change cancels a delayed step", lines() == ["other", "delayed"] and app.alive())


# A microphone step pins the input and checks the resulting state before advancing.
with Session() as s:
    tools = s.folder / "tools"
    tools.mkdir()
    log = tools / "log"
    log.touch()
    lines = lambda: log.read_text().splitlines()
    wpctl = tools / "wpctl"
    wpctl.write_text(r"""#!/bin/sh
case "$1" in
    list) printf '32\tboom\tAudio/Source\t \n33\twebcam\tAudio/Source\t*\n' ;;
    inspect) printf 'id 33, type PipeWire:Interface:Node\n * node.name = "webcam"\n' ;;
    set-mute)
        echo "$2 $3" >> "$TOOLS/log"
        if [ ! -e "$TOOLS/ignore" ]; then echo "$3" > "$TOOLS/$2"; fi ;;
    get-volume)
        if [ "$(/bin/cat "$TOOLS/$2")" = 1 ]; then echo 'Volume: 0.60 [MUTED]'; else echo 'Volume: 0.60'; fi ;;
    *) exit 1 ;;
esac
""")
    wpctl.chmod(0o755)
    s.env.update(TOOLS=str(tools), PATH=f"{tools}:{s.env['PATH']}")
    home = [dict(key=i, sequence=[ref(i), ref(2)]) for i in (0, 1)]
    home.append(dict(key=3, plugin="microphone", settings=dict(device="boom", press="mute")))
    actions = [dict(key=0, plugin="microphone", settings=dict(device="boom", press="mute")),
               dict(key=1, plugin="microphone", settings=dict(press="unmute")),
               dict(key=2, run=["sh", "-c", 'echo done >> "$TOOLS/log"'])]
    s.save(dict(profiles=[dict(name="Home", keys=home), dict(name="Tools", keys=actions)],
                plugins=[dict(name="microphone")]))
    deck = s.plug_in()
    app = s.start("--hidden")
    # The process exists before its hello. Wait for a real microphone face.
    assert until(lambda: len(deck.images) == 15 and deck.images[3] != deck.images[14])
    for i, expected in enumerate(("32 1", "32 1", "33 0", "33 0")):
        deck.tap(i // 2)
        assert until(lambda: len(lines()) >= (i + 1) * 2), lines()
        s.check("a repeated microphone preset stays in the requested state", lines()[-2:] == [expected, "done"], lines())
    (tools / "ignore").touch()
    (tools / "32").write_text("0")
    deck.tap(0)
    assert until(lambda: len(lines()) >= 9)
    time.sleep(.5)
    s.check("unconfirmed mute stops the sequence even when the tool returned success", lines()[8:] == ["32 1"], lines())
    (tools / "ignore").unlink()
    deck.tap(3)
    s.check("a direct mute also requests the fixed state", until(lambda: (tools / "32").read_text().strip() == "1"))
