"""Volume, device switching and two independent MPRIS players. No real sound server."""
import time

from harness import Session, Window, until


def key(n, plugin, **settings):
    return dict(key=n, plugin=plugin, settings=settings)


with Session() as s:
    tools = s.folder / "tools"
    tools.mkdir()
    for name in ("audio", "calls"):
        (tools / name).touch()
    (tools / "default").write_text("11")
    (tools / "playing").write_text("org.mpris.MediaPlayer2.music")
    wpctl = tools / "wpctl"
    wpctl.write_text(r"""#!/bin/sh
case "$1" in
list)
    if [ "$3" = sources ]; then
        printf '21\twebcam\tAudio/Source\t*\n22\tboom\tAudio/Source\t \n'
    else
        for device in '11 speakers' '12 headset'; do
            set -- $device
            [ "$1" = 12 ] && [ -e "$TOOLS/removed" ] && continue
            marker=' '
            [ "$1" = "$(/bin/cat "$TOOLS/default")" ] && marker='*'
            printf '%s\t%s\tAudio/Sink\t%s\n' "$1" "$2" "$marker"
        done
    fi ;;
get-volume)
    if [ "$2" = 22 ] && [ -e "$TOOLS/muted" ]; then echo 'Volume: 0.58 [MUTED]'; else echo 'Volume: 0.58'; fi ;;
set-default) echo "$2" > "$TOOLS/default"; echo "$*" >> "$TOOLS/audio" ;;
set-mute|set-volume)
    if [ "$2 $3" = "22 1" ]; then : > "$TOOLS/muted"; fi
    echo "$*" >> "$TOOLS/audio" ;;
*) exit 1 ;;
esac
""")
    wpctl.chmod(0o755)
    busctl = tools / "busctl"
    busctl.write_text(r"""#!/bin/sh
shift
if [ "$1" = -- ] || [ "$1" = --json=short ]; then shift; fi
case "$1" in
list) echo 'org.mpris.MediaPlayer2.browser ...'; echo 'org.mpris.MediaPlayer2.music ...' ;;
get-property)
    case "$5" in
    PlaybackStatus) if [ "$2" = "$(/bin/cat "$TOOLS/playing")" ]; then echo 's "Playing"'; else echo 's "Paused"'; fi ;;
    CanSeek) [ "$2" = org.mpris.MediaPlayer2.music ] && echo 'b true' || echo 'b false' ;;
    Metadata) echo '{"data":{"xesam:title":{"data":"Violet"},"xesam:artist":{"data":["Luna"]}}}' ;;
    esac ;;
call)
    echo "$2 $5 $6 $7" >> "$TOOLS/calls"
    if [ "$5" = PlayPause ]; then
        if [ "$2" = "$(/bin/cat "$TOOLS/playing")" ]; then echo '' > "$TOOLS/playing"; else echo "$2" > "$TOOLS/playing"; fi
    fi ;;
*) exit 1 ;;
esac
""")
    busctl.chmod(0o755)
    s.env.update(TOOLS=str(tools), PATH=f"{tools}:{s.env['PATH']}")
    audio = lambda: (tools / "audio").read_text().splitlines()
    calls = lambda: [line.strip() for line in (tools / "calls").read_text().splitlines()]
    player = "org.mpris.MediaPlayer2."
    keys = [key(0, "audio-device", device="speakers", other="headset"),
            key(1, "volume-up", device="headset", percent=3, repeat=150),
            key(2, "mute", device="speakers", press="set", percent=42),
            key(3, "microphone", press="talk", device="boom"),
            key(4, "play-pause"), key(5, "next-track", player=player + "browser"),
            key(6, "play-pause", player=player + "music", press="back", seconds=8),
            key(7, "play-pause", player=player + "browser", press="forward"),
            key(8, "play-pause", player=player + "missing"),
            key(9, "play-pause", shows="artist"), key(10, "audio-device", device="@inputs")]
    s.save(dict(profiles=[dict(name="A", keys=keys)], plugins=[dict(name=n) for n in sorted({k["plugin"] for k in keys})]))
    d = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: len(d.images) == 15 and all(d.images[i] != d.images[14] for i in range(11))), app.log.read_text()
    before = d.images[0]
    d.tap(0)
    s.check("the default alternates and its label follows", until(lambda: "set-default 12" in audio() and d.images[0] != before))
    d.tap(0)
    s.check("the second press switches back", until(lambda: "set-default 11" in audio()))
    d.tap(10)
    s.check("inputs cycle separately", until(lambda: "set-default 22" in audio()))
    d.tap(2)
    s.check("a fixed level targets its named speaker", until(lambda: "set-volume 11 42%" in audio()))
    d.hold(1)
    s.check("holding repeats the volume step", until(lambda: audio().count("set-volume -l 1.0 12 3%+") >= 3))
    d.hold()
    time.sleep(.3)
    stopped = audio()
    time.sleep(.5)
    s.check("the repeat ends on release", audio() == stopped)
    d.tap(3)
    s.check("a named microphone mutes on release", until(lambda: audio()[-2:] == ["set-mute 22 0", "set-mute 22 1"]), audio())
    d.tap(4)
    assert until(lambda: len(calls()) == 1)
    d.tap(4)
    s.check("pause and resume stay with the player that was playing", until(lambda: calls() == [player + "music PlayPause"] * 2), calls())
    d.tap(5)
    s.check("a pinned player overrides the active one", until(lambda: player + "browser Next" in calls()))
    d.tap(6)
    s.check("seeking uses signed microseconds", until(lambda: player + "music Seek x -8000000" in calls()), calls())
    d.tap(7)
    d.tap(8)
    time.sleep(.6)
    s.check("unsupported seek and missing players do nothing", len(calls()) == 4, calls())
    w.click_key(0)
    w.click_on("side/form/option0/list0")
    s.check("the open form offers discovered devices", until(lambda: w.place("side/form/option0/picks/pick3") is not None))
    (tools / "removed").touch()
    before = d.images[1]
    s.check("a disconnected output shows as missing", until(lambda: d.images[1] != before))
    stopped = audio()
    d.tap(1)
    time.sleep(.4)
    s.check("a missing device cannot change the default volume", audio() == stopped)

# Block a level read during Talk, fail mute twice and reuse an input ID.
with Session() as s:
    tools = s.folder / "tools"
    tools.mkdir()
    calls = tools / "calls"
    calls.touch()
    serial = tools / "serial"
    serial.write_text("799")
    wpctl = tools / "wpctl"
    wpctl.write_text(r"""#!/bin/sh
case "$1" in
inspect)
    echo 'id 23, type PipeWire:Interface:Node'
    [ -e "$TOOLS/anonymous" ] && exit 0
    echo " * object.serial = \"$(/bin/cat "$TOOLS/serial")\"" ;;
list)
    [ -e "$TOOLS/anonymous" ] && exit 0
    printf '23\tboom\tAudio/Source\t*\n' ;;
get-volume)
    if [ -e "$TOOLS/open" ] && [ ! -e "$TOOLS/reading" ]; then
        /usr/bin/touch "$TOOLS/reading"
        /bin/sleep 1.5
    fi
    if [ -e "$TOOLS/open" ]; then echo 'Volume: 0.80'; else echo 'Volume: 0.80 [MUTED]'; fi ;;
set-mute)
    if [ "$3" = 0 ]; then
        /usr/bin/touch "$TOOLS/open"
    elif [ -e "$TOOLS/ignore" ]; then
        echo "ignored $2" >> "$TOOLS/calls"
        exit 0
    elif [ -e "$TOOLS/recovered" ]; then
        /usr/bin/mv "$TOOLS/open" "$TOOLS/closed"
    else
        echo "failed $2" >> "$TOOLS/calls"
        exit 1
    fi
    echo "$2 $3" >> "$TOOLS/calls" ;;
*) exit 2 ;;
esac
""")
    wpctl.chmod(0o755)
    s.env.update(TOOLS=str(tools), PATH=str(tools))
    mic = key(0, "microphone", press="talk")
    s.save(dict(profiles=[dict(name="A", keys=[mic, dict(key=14, profile="B")]),
                          dict(name="B", keys=[dict(key=1, profile="A"), key(2, "microphone", press="unmute")])],
                plugins=[dict(name="microphone")]))
    deck = s.plug_in()
    app = s.start("--hidden")
    ops = lambda: calls.read_text().splitlines()
    assert until(lambda: len(deck.images) == 15 and deck.images[0] != deck.images[13])
    original = deck.images[0]
    deck.hold(0)
    assert until(lambda: (tools / "reading").exists())
    deck.hold()
    s.check("Talk release preempts a slow level check", until(lambda: "failed 23" in ops(), .8), ops())
    assert until(lambda: ops().count("failed 23") >= 2)
    s.check("a mute failure stays visible", until(lambda: deck.images[0] != original))
    deck.tap(14)
    assert until(lambda: deck.images[0] == deck.images[13])
    serial.write_text("800")
    before = ops()
    (tools / "recovered").touch()
    deck.tap(2)
    s.check("an unmute cannot override a pending release", before == ops(), ops())
    time.sleep(1.5)
    s.check("a retry cannot mute a different input with a reused ID", before == ops(), ops())
    serial.write_text("799")
    s.check("a pending mute survives the profile change", until(lambda: ops()[-1] == "23 1"), ops())
    deck.tap(1)
    assert until(lambda: deck.images[0] == original)

    # Simulate a tool returning success despite leaving the live source open.
    (tools / "ignore").touch()
    deck.hold(0)
    assert until(lambda: ops()[-1] == "23 0" and deck.images[0] != original)
    live = deck.images[0]
    deck.hold()
    s.check("an unconfirmed mute keeps the warning and retries",
            until(lambda: ops().count("ignored 23") >= 2 and deck.images[0] not in (original, live)), ops())
    (tools / "ignore").unlink()
    s.check("a muted readback clears the warning", until(lambda: ops()[-1] == "23 1" and deck.images[0] == original))

    deck.hold(0)
    assert until(lambda: ops()[-1] == "23 0")
    before = ops()
    serial.write_text("800")
    deck.hold()
    time.sleep(.6)
    s.check("even the first release refuses a recycled input ID", before == ops(), ops())
    serial.write_text("799")
    assert until(lambda: ops()[-1] == "23 1" and deck.images[0] == original)

    (tools / "anonymous").touch()
    before = ops()
    deck.tap(0)
    s.check("an ID with no verifiable identity cannot start Talk", until(lambda: deck.images[0] != original) and before == ops())
    (tools / "anonymous").unlink()
    (tools / "recovered").unlink()
    deck.hold(0)
    assert until(lambda: ops()[-1] == "23 0")
    s.desktop.tray_quit()
    assert until(lambda: ops()[-1] == "failed 23")
    (tools / "recovered").touch()
    s.check("a mute that fails on shutdown is retried", until(lambda: ops()[-1] == "23 1"), ops())
    assert app.exit_code() == 0
    s.check("the mic plugin finishes cleanup", until(lambda: not s.processes("--plugin microphone")))
