"""Key backgrounds, reported state and foreground contrast on the pretend deck."""
import io
import time

from PIL import Image

from harness import Session, Window, until


COLORS = "side/form/colors/"


def image(deck, key):
    return Image.open(io.BytesIO(deck.images[key])).convert("RGB")


def background(deck, key, hex_value):
    pixel = image(deck, key).getpixel((3, 3))
    return max(abs(x - y) for x, y in zip(pixel, bytes.fromhex(hex_value[1:]))) < 18


with Session() as s:
    # Both audio controls watch the same stand-in. Changing this file is
    # like muting the device outside blooddeck, with no deck press.
    audio = s.folder / "audio"
    audio.write_text("Volume: 0.50\n")
    wpctl = s.folder / "wpctl"
    wpctl.write_text("""#!/bin/sh
case "$1" in
get-volume) cat "$AUDIO" ;;
set-mute) echo 'Volume: 0.50 [MUTED]' > "$AUDIO" ;;
esac
""")
    wpctl.chmod(0o755)
    s.env.update(AUDIO=str(audio), PATH=f"{s.folder}:{s.env['PATH']}")
    s.save(dict(profiles=[dict(name="main", keys=[
        dict(key=0, plugin="microphone", color="#27458f"),
        dict(key=1, plugin="mute", color_on="#ffffff", color_off="#7d1f30", settings=dict(style="number")),
        dict(key=2, plugin="timer", color_on="#1f6136", color_off="#5a2e86", settings=dict(style="ring")),
        dict(key=3, label="App", run=["true"])])],
        plugins=[dict(name=name) for name in ("microphone", "mute", "timer")]))
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15 and background(deck, 1, "#ffffff"))
    w.click_key(1)
    w.click_on(COLORS + "states/on")
    w.click_on("side/form/looks/row0/look0")
    # The MK.2 picture is sent upside down. Check the filled half,
    # clear of the label, against the light blue used in the preview.
    s.check("a white key uses a light fill under dark type", until(lambda: background(deck, 1, "#8fc1e3")))
    w.shot("meter-light.png")
    w.click_on("side/form/looks/row1/look4")
    assert until(lambda: background(deck, 1, "#ffffff"))
    w.click_key(0)
    w.click_on(COLORS + "head/more")
    w.shot("controls.png")
    w.click_on(COLORS + "states/on")
    w.click_on(COLORS + "light/color4")
    s.check("pick a light on colour", until(lambda: s.entry(0).get("color_on") == "#95e9b5" and background(deck, 0, "#95e9b5")), s.entry(0))
    s.check("dark ink on the light key", image(deck, 0).getextrema()[1][0] < 70)
    w.click_on(COLORS + "states/off")
    w.fill(COLORS + "custom/hex-off", "#812a45")
    w.press("Return")
    s.check("a custom off colour leaves the live mic alone", until(lambda: s.entry(0).get("color_off") == "#812a45")
            and s.entry(0)["color"] == "#27458f" and background(deck, 0, "#95e9b5"), s.entry(0))
    w.shot("palette.png")
    deck.tap(0)
    s.check("mute switches both a glyph and a full-key drawing", until(lambda: background(deck, 0, "#812a45") and background(deck, 1, "#7d1f30")))
    s.check("light ink on the dark key", image(deck, 0).getextrema()[1][1] > 200)
    saved = s.config.read_text()
    audio.write_text("Volume: 0.50\n")
    s.check("unmute outside the app repaints without saving", until(lambda: background(deck, 0, "#95e9b5") and background(deck, 1, "#ffffff"))
            and s.config.read_text() == saved)
    audio.write_text("")
    s.check("a missing microphone uses the default colour", until(lambda: background(deck, 0, "#27458f")))
    w.click_on(COLORS + "custom/reset")
    s.check("reset one state", until(lambda: "color_off" not in s.entry(0)) and s.entry(0)["color_on"] == "#95e9b5")
    w.click_on("deck/top/undo-cell/undo")
    s.check("undo restores the pair", until(lambda: s.entry(0).get("color_off") == "#812a45"))
    deck.tap(2)
    s.check("a running timer has its own colour", until(lambda: background(deck, 2, "#1f6136")))
    deck.tap(2)
    s.check("reset restores the stopped colour", until(lambda: background(deck, 2, "#5a2e86")))
    w.click_key(2)
    w.click_on("side/form/option1/swatches/color4")
    s.check("a meter has its own palette", until(lambda: s.entry(2)["settings"].get("color") == "green")
            and s.entry(2)["color_off"] == "#5a2e86")
    w.click_on("side/form/option1/head/auto")
    s.check("return to automatic meter colours", until(lambda: s.entry(2)["settings"].get("color") == "levels"))
    w.click_key(3)
    s.check("ordinary keys have one palette", not w.place(COLORS + "states"))
    w.click_on(COLORS + "head/more")
    w.fill(COLORS + "custom/hex-base", "#oops")
    w.press("Return")
    time.sleep(.2)
    s.check("invalid hex stays out of the config", w.place("side/actions/error") is not None and "color" not in s.entry(3))
    w.click_on(COLORS + "bright/color1")
    s.check("a swatch corrects a bad hex code", until(lambda: s.entry(3).get("color") == "#d7263d"))
