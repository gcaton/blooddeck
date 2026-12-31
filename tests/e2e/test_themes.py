"""Choose deck and profile themes, and follow a moving band on the wire."""
import io
import time

from PIL import Image

from harness import Session, Window, until

THEME = "side/form/theme/"
PALETTE = THEME + "palettes/"
EFFECT = THEME + "effect/"
SETTINGS = "deck/top/settings"
CARD = "deck/strip/profile"
UNDO = "deck/top/undo-cell/undo"


def matches(pixel, color):
    return max(abs(a - b) for a, b in zip(pixel, bytes.fromhex(color))) < 10


def key_image(deck, key):
    return Image.open(io.BytesIO(deck.images[key])).convert("RGB")


def recorder(s, does):
    """Replaces the stand-in for pw-record in one step, since the helper may be starting it."""
    new = s.folder / "recorder"
    new.write_text(f"#!/bin/sh\n{does}\n")
    new.chmod(0o755)
    new.rename(s.folder / "no-sound/pw-record")


with Session() as s:
    recorder(s, "exit 1")
    s.save(dict(profiles=[
        dict(name="Studio", keys=[
            dict(key=0, icon="blooddeck:folder", label="Files"),
            dict(key=1, label="Notes"),
            dict(key=2, icon="blooddeck:play-pause", label="Music"),
            dict(key=3, label="Focus", profile="Focus"),
            dict(key=4, color="#cc3355", label="Live"),
            dict(key=5, plugin="timer", settings=dict(style="ring")),
            dict(key=6, icon="blooddeck:mute"),
        ]),
        dict(name="Focus", keys=[dict(key=0, label="Studio", profile="Studio")])
    ], plugins=[dict(name="timer")]))
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15)
    w.click_on(SETTINGS)
    w.click_on(PALETTE + "row0/aurora")
    s.check("a default palette reaches empty keys across the deck",
            until(lambda: matches(deck.middle(14), "07543e") and s.load().get("theme", {}).get("palette") == "aurora"))
    s.check("a manual colour wins", matches(key_image(deck, 4).getpixel((3, 3)), "cc3355"))
    w.shot("theme.png")
    w.click_on(CARD + "1")
    s.check("the other profile inherits the deck palette", until(lambda: matches(deck.middle(14), "07543e")))
    w.click_on(CARD + "1")
    w.click_on(PALETTE + "row0/sunset")
    s.check("a palette for just one profile", until(lambda: matches(deck.middle(14), "9a5616"))
            and s.load()["profiles"][1]["theme"]["palette"] == "sunset")
    w.shot("profile-theme.png")
    w.click_on(SETTINGS)
    w.click_on(PALETTE + "row1/ocean")
    s.check("changing the default keeps that override", until(lambda: s.load()["theme"]["palette"] == "ocean")
            and matches(deck.middle(14), "9a5616"))
    w.click_on(THEME + "scope/head/all")
    s.check("apply to all removes overrides", until(lambda: matches(deck.middle(14), "05676a"))
            and all("theme" not in p for p in s.load()["profiles"]))
    w.click_on(UNDO)
    s.check("undo restores the profile theme", until(lambda: matches(deck.middle(14), "9a5616")))
    w.click_on(CARD + "1")
    w.click_on(THEME + "scope/head/inherit")
    s.check("one profile can follow the deck again", until(lambda: matches(deck.middle(14), "05676a"))
            and "theme" not in s.load()["profiles"][1])
    w.click_on(CARD + "0")
    w.click_on(SETTINGS)
    w.click_on(PALETTE + "row0/aurora")
    w.click_on(EFFECT + "segments/pick1")
    w.click_on(THEME + "interval/segments/pick0")
    s.check("animation and repeat interval are saved", until(lambda: s.load()["theme"] == dict(palette="aurora", effect="sweep", interval=6, edges=False)))
    saved = s.config.read_text()
    w.click_on(EFFECT + "head/replay")
    start = time.monotonic()
    before = deck.drawn.copy()
    # Key 1 receives several frames before the far corner receives any.
    s.check("a sweep travels from left to right", until(lambda: deck.drawn[1] > before[1] + 2, 3)
            and deck.drawn[14] == before[14], deck.drawn)
    w.shot("sweep.png")
    s.check("type remains visible", max(key_image(deck, 1).getextrema()[0]) > 205)
    s.check("the wave reaches the far corner", until(lambda: not matches(deck.middle(14), "07543e"), 4))
    s.check("a complete pass covers every unpainted key", all(deck.drawn[i] > before[i] for i in range(15) if i != 4))
    # The centre returns to the base colour before the last pixel. Allow
    # the entire 3.2 second pass to finish, including the trailing edge.
    time.sleep(max(0, start + 3.6 - time.monotonic()))
    s.check("the last tile is back to its resting colour", matches(deck.middle(14), "07543e"))
    rest = deck.drawn.copy()
    time.sleep(.5)
    s.check("the deck rests between passes", deck.drawn == rest, deck.drawn - rest)
    s.check("a new pass starts by itself", until(lambda: deck.drawn[1] > rest[1], 5))
    s.check("the animation leaves custom keys and the file untouched", deck.drawn[4] == before[4] and s.config.read_text() == saved)
    w.click_on(THEME + "edges/segments/pick1")
    assert until(lambda: s.load()["theme"].get("edges"))
    s.check("edge lighting visits custom keys too", until(lambda: not matches(key_image(deck, 4).getpixel((2, 2)), "cc3355"), 4))
    s.check("the status colour is preserved inside the key", matches(key_image(deck, 4).getpixel((36, 15)), "cc3355"))
    w.shot("edges.png")
    w.click_on(CARD + "0")
    w.click_on(EFFECT + "segments/pick2")
    s.check("a profile can change the effect and keep the shared palette",
            until(lambda: s.load()["profiles"][0].get("theme", {}).get("effect") == "ripple") and
            s.load()["profiles"][0]["theme"]["palette"] == "aurora" and s.load()["theme"]["effect"] == "sweep")
    time.sleep(1.1)
    w.shot("ripple.png")
    w.resize(900, 600)
    w.click_on(EFFECT + "segments/pick0")
    w.shot("small-theme.png")
    assert until(lambda: s.load()["profiles"][0].get("theme", {}).get("effect") == "still")
    time.sleep(.4)
    still = deck.drawn.copy()
    time.sleep(.6)
    s.check("one profile can opt out of motion", deck.drawn == still)
    deck.tap(3)
    s.check("a physical profile change starts the inherited animation", until(lambda: deck.drawn[1] > still[1] + 3, 3))

    w.click_on(SETTINGS)
    w.click_on(EFFECT + "segments/pick4")
    s.check("the fifth animation is music", until(lambda: s.load()["theme"]["effect"] == "music"))
    s.check("it says what it does", until(lambda: w.place(THEME + "visual/tip")))
    s.check("and offers nothing that needs a clock", not any(w.places(
        THEME + "interval", THEME + "edges", EFFECT + "head/replay")))
    s.check("it says why it can't listen", until(lambda: w.place(THEME + "visual/error")))
    w.middle(THEME + "visual/error")
    w.shot("music-problem.png")
    recorder(s, "exec /usr/bin/sleep infinity")
    s.check("until it can", until(lambda: not w.place(THEME + "visual/error"), 12) and w.place(THEME + "visual/tip"))
    w.middle(THEME + "visual/tip")
    w.shot("music-theme.png")
    w.click_on(EFFECT + "segments/pick1")
    s.check("a sweep has its choices back", until(lambda: w.place(THEME + "interval")) and w.place(THEME + "edges")
            and not w.place(THEME + "visual"))
    s.check("the window stays responsive", app.alive())
