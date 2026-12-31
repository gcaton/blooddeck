"""Recording and playing macros. What is played goes to a file, see the harness."""
import struct
import time

from harness import Session, Window, until

RECORD, PAD = "side/form/record", "side/form/pad"

with Session() as s:
    typed = s.folder / "typed"

    def played():
        """The key and mouse events so far, as (code, value)."""
        data = typed.read_bytes()
        return [(code, value) for _, _, kind, code, value in struct.iter_unpack("<QQHHi", data[:len(data) // 24 * 24]) if kind]

    key = lambda n, **settings: {"key": n, "plugin": "macro", "settings": settings}
    s.save({"profiles": [{"name": "main", "keys": [
        {"key": 0, "hotkey": "ctrl+shift+t"}, key(1, steps='ctrl+c, 1200ms, "Hi", click, scrolldown'), key(2, steps="a, 50ms", repeat="hold"),
        key(3, steps="b", repeat="toggle"), key(4, steps="shift, 5000ms, c"), key(5, steps="a, 800ms", repeat="hold", interval=200), {"key": 14, "profile": "more"}]}, {"name": "more", "keys": []}],
        "plugins": [{"name": "macro"}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    until(lambda: len(deck.drawn) == 15)
    time.sleep(1)

    deck.tap(0)
    s.check("a hotkey is pressed and let go", until(lambda: len(played()) == 6) and played() == [(29, 1), (42, 1), (20, 1), (20, 0), (42, 0), (29, 0)], played())
    typed.write_bytes(b"")
    deck.tap(1)
    time.sleep(0.2)
    s.check("waits are kept", len(played()) == 4, played())
    expected = [(29, 1), (46, 1), (46, 0), (29, 0), (42, 1), (35, 1), (35, 0), (42, 0), (23, 1), (23, 0), (272, 1), (272, 0), (8, -1)]
    s.check("a macro plays its keys, text, click and scroll", until(lambda: len(played()) == 13) and played() == expected, played())

    typed.write_bytes(b"")
    deck.hold(5)
    assert until(lambda: len(played()) >= 2)
    time.sleep(.6)
    s.check("the final delay is honoured before the next round", len(played()) == 2, played())
    s.check("a macro resumes after its final delay", until(lambda: len(played()) == 4))
    deck.hold()
    time.sleep(.2)
    typed.write_bytes(b"")
    deck.hold(2)
    time.sleep(0.8)
    deck.hold()
    time.sleep(0.2)
    count = len(played())
    time.sleep(0.4)
    s.check("one can repeat while the key is held", count > 8 and len(played()) == count, (count, len(played())))
    typed.write_bytes(b"")
    deck.tap(3)
    time.sleep(0.5)
    deck.tap(3)
    time.sleep(0.2)
    count = len(played())
    time.sleep(0.4)
    s.check("or until the next press", count > 6 and len(played()) == count, (count, len(played())))
    downs = lambda: sum(1 if v else -1 for _, v in played())
    s.check("and no key stays down", downs() == 0, played()[-4:])
    typed.write_bytes(b"")
    deck.tap(3)
    assert until(lambda: len(played()) > 2)
    w.click_key(3)
    w.click_on("side/form/colors/states/on")
    w.click_on("side/form/colors/swatches/color4")
    assert until(lambda: s.entry(3).get("color_on") == "#1f6136")
    count = len(played())
    s.check("changing the playing colour leaves a repeat running", until(lambda: len(played()) > count + 4, 2)
            and s.entry(3)["settings"] == dict(steps="b", repeat="toggle"))
    w.click_on("deck/top/settings")
    w.click_on("side/form/theme/palettes/row1/ocean")
    assert until(lambda: s.load().get("theme", {}).get("palette") == "ocean")
    w.click_on("deck/top/undo-cell/undo")
    assert until(lambda: "theme" not in s.load())
    count = len(played())
    s.check("changing and undoing a theme leaves the macro running", until(lambda: len(played()) > count + 4, 2))
    deck.tap(14)
    time.sleep(0.3)
    count = len(played())
    time.sleep(0.4)
    s.check("switching the profile stops it", len(played()) == count and downs() == 0, played()[-4:])

    w.click_on("deck/strip/profile0")
    time.sleep(0.3)
    w.click_key(7)
    w.take("macro")
    until(lambda: (s.entry(7) or {}).get("plugin") == "macro")
    time.sleep(0.5)
    w.shot("form.png")
    w.click_on(RECORD)
    time.sleep(0.4)
    w.shot("recording.png")
    w.type("Ab")
    w.press("c", w.CONTROL)
    w.press("Return")
    time.sleep(0.6)
    w.click_on(PAD)
    time.sleep(0.2)
    w.shot("recorded.png")
    w.click_on(RECORD)
    steps = lambda: s.entry(7)["settings"].get("steps", "")
    until(steps)
    words = steps().split(", ")
    s.check("keys, text and clicks are recorded", words[:3] == ['"Ab"', "ctrl+c", "enter"] and words[-1] == "click", steps())
    s.check("with the pause between them", len(words) == 5 and 500 <= int(words[3][:-2]) <= 1200, steps())
    typed.write_bytes(b"")
    w.type("x")
    time.sleep(0.2)
    s.check("nothing is recorded after that", steps().split(", ") == words, steps())
    deck.tap(7)
    s.check("and it plays", until(lambda: played()[-2:] == [(272, 1), (272, 0)]), played())

    long = [f"ctrl+{c}" for c in "abcdefghijklmnopqrstuvwxyz"] + ["300ms", '"A long text, with a comma, that is much wider than the panel it is shown in"', "click"]
    c = s.load()
    c["profiles"][0]["keys"][4]["settings"] = {"steps": ", ".join(long)}
    s.save(c)
    time.sleep(1.5)
    w.click_key(4)
    time.sleep(0.4)
    w.shot("long.png")
    w.click_on("side/form/steps/row0/step1")
    time.sleep(0.3)
    w.shot("step.png")
    w.type("f5")
    w.press("Return")
    s.check("a click on a step lets you replace it", until(lambda: s.entry(4)["settings"]["steps"] == ", ".join(["ctrl+a", "f5", *long[2:]])), s.entry(4))
    c = s.load()
    c["profiles"][0]["keys"][4]["settings"] = {"steps": "300ms, ctrl+a, 500ms, ctrl+b", "speed": "fast"}
    s.save(c)
    time.sleep(1.5)
    w.click_key(3)
    w.click_key(4)
    time.sleep(0.4)
    w.shot("skipped.png")
    w.click_on("side/form/steps/row0/step1")
    time.sleep(0.3)
    w.type("f6")
    w.press("Return")
    s.check("skipped waits aren't listed, but are kept", until(lambda: s.entry(4)["settings"]["steps"] == "300ms, ctrl+a, 500ms, f6"), s.entry(4))

    w.click_on("side/form/steps/row0/step1")
    w.click_on("side/form/order/earlier")
    s.check("moving a step skips hidden waits", until(lambda: s.entry(4)["settings"]["steps"] == "300ms, f6, 500ms, ctrl+a"), s.entry(4))

# One view exceeds 64 KiB even though every individual macro fits.
with Session() as s:
    typed = s.folder / "typed"
    short = [key(0, steps="x", repeat="toggle", interval=100), dict(key=14, profile="Long")]
    large = [key(n, steps='"' + 'a' * 5200 + '"') for n in range(14)]
    large[0] = key(0, steps="b")
    large.append(dict(key=14, profile="Short"))
    s.save(dict(profiles=[dict(name="Short", keys=short), dict(name="Long", keys=large)],
                plugins=[dict(name="macro")]))
    deck = s.plug_in()
    app = s.start("--hidden")
    assert until(lambda: len(deck.images) == 15 and deck.images[0] != deck.images[1])
    first = s.processes("--plugin macro")
    deck.tap(0)
    assert until(lambda: typed.stat().st_size >= 192)
    deck.tap(14)
    assert until(lambda: deck.images[1] != deck.images[14] and deck.images[1] == deck.images[0])
    time.sleep(.25)
    before = typed.stat().st_size
    time.sleep(.45)
    s.check("a large profile stops the old toggle macro", typed.stat().st_size == before)
    deck.tap(0)
    s.check("the large profile works", until(lambda: typed.stat().st_size == before + 96))
    deck.tap(14)
    assert until(lambda: deck.images[0] != deck.images[1])
    deck.tap(0)
    s.check("returning restores the original macro without restarting",
            until(lambda: typed.stat().st_size >= before + 288) and s.processes("--plugin macro") == first)
    deck.unplug()
    time.sleep(.3)
    stopped = typed.stat().st_size
    time.sleep(.45)
    s.check("unplugging stops a macro that needs another press to stop", typed.stat().st_size == stopped)
    deck = s.plug_in()
    assert until(lambda: len(deck.images) == 15)
    s.check("reconnecting alone does not resume playback", typed.stat().st_size == stopped)
    before = typed.stat().st_size
    deck.tap(0)
    s.check("a fresh press starts playback after reconnecting", until(lambda: typed.stat().st_size >= before + 192))
    deck.tap(0)
