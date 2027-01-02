"""Choosing how the music animation looks. The sound is a stand-in's tone of 100 Hz."""
import subprocess
import sys
import time

from harness import Helper, Session, Window, install, replace_helper, settled, until

THEME = "side/form/theme/"
STYLES = THEME + "styles/"
UNDO = "deck/top/undo-cell/undo"
TRAIL, CREST = bytes.fromhex("315bea"), bytes.fromhex("bc81cf")  # the spectrum palette


def config(*styles):
    """A profile for each style, each with a key to the next, and a still one last."""
    names = [style.title() for style in styles] + ["Still"]
    profiles = []
    for i, name in enumerate(names):
        theme = dict(palette="spectrum", effect="still")
        if i < len(styles):
            theme["effect"] = "music"
            if styles[i] != "bars":
                theme["style"] = styles[i]
        profiles.append(dict(name=name, theme=theme, keys=[dict(key=14, label="Next", profile=names[(i + 1) % len(names)])]))
    return dict(profiles=profiles, plugins=[])


def start(s, *styles, failing=False):
    """Starts the app with a recorder that plays the tone. Returns the folder that controls it too."""
    tools = s.folder / "tools"
    tools.mkdir()
    install(tools, "sys.exit(1)" if failing else "")
    s.env["PATH"] = f"{tools}:{s.env['PATH']}"
    s.save(config(*styles))
    deck, app = s.plug_in(), s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15)
    return deck, app, w, tools


def near(pixel, color):
    return max(abs(a - b) for a, b in zip(pixel, color)) < 30


def segment(deck, key, bar, row, color):
    """Whether a segment has a colour. Rows are counted from the top of the key."""
    return near(deck.picture(key).getpixel((72 * (2 * bar + 1) // 6, 12 * row + 7)), color)


def dark(deck):
    """Whether nothing is lit on the keys above the bottom row."""
    return all(max(high for _, high in deck.picture(k).getextrema()) < 90 for k in range(10))


# The third bar on keys 0 and 5 holds 100 Hz. It is the loudest there is, so it is full.
def bars(deck):
    return segment(deck, 5, 2, 5, TRAIL) and segment(deck, 0, 2, 0, CREST)


def mirror(deck):
    return segment(deck, 0, 2, 5, TRAIL) and segment(deck, 5, 2, 0, TRAIL) and segment(deck, 5, 2, 5, CREST)


def pads(deck):
    """Key 6 has the notes around 100 Hz, and key 4 the highest."""
    return near(deck.picture(6).getpixel((3, 3)), CREST) and not near(deck.picture(4).getpixel((3, 3)), CREST)


def bright(deck, key):
    return max(high for _, high in deck.picture(key).getextrema()) > 150


def scope(deck):
    """The tone swings twice from left to right, through both rows."""
    return all(bright(deck, k) or bright(deck, k + 5) for k in range(5)) and bright(deck, 1) and bright(deck, 6) and not resting(deck)


def resting(deck):
    """A still line between the two rows."""
    return all(near(deck.picture(k).getpixel((36, 71)), TRAIL) and not near(deck.picture(k).getpixel((36, 60)), TRAIL)
               and near(deck.picture(k + 5).getpixel((36, 0)), TRAIL) for k in range(5))


def waterfall(deck):
    """The tone has come all the way down in the third column."""
    return segment(deck, 0, 2, 0, CREST) and segment(deck, 5, 2, 5, CREST) and not segment(deck, 4, 2, 0, CREST)


def style(s, profile=0):
    return s.load()["profiles"][profile]["theme"].get("style")


def choose(s):
    deck, app, w, tools = start(s, "bars", "mirror")
    s.check("bars show at first", until(lambda: bars(deck)))
    w.click_on("deck/strip/profile0")
    s.check("the form offers the styles", until(lambda: w.place(STYLES + "row0/bars")) and w.place(STYLES + "row0/mirror"))
    w.shot("styles.png")
    w.click_on(STYLES + "row0/mirror")
    s.check("a style is saved", until(lambda: style(s) == "mirror"))
    (tools / "quiet").touch()
    s.check("it goes dark in silence", until(lambda: dark(deck)))
    (tools / "quiet").unlink()
    s.check("and lights both ways from the middle", until(lambda: mirror(deck)))
    w.shot("mirror.png")
    w.click_on(UNDO)
    s.check("undo brings the bars back", until(lambda: style(s) is None) and until(lambda: bars(deck)))
    w.click_on("deck/strip/profile0")
    w.click_on(STYLES + "row0/mirror")
    assert until(lambda: style(s) == "mirror")
    w.click_on(STYLES + "row0/bars")
    s.check("bars leave nothing in the file", until(lambda: style(s) is None))
    w.click_on(THEME + "effect/segments/pick1")
    s.check("other animations have no styles", until(lambda: not w.place(STYLES + "row0/bars")))
    s.check("the app is well", app.alive())


def switch(s):
    deck, app, w, tools = start(s, "mirror", "bars")
    recorders = lambda: s.processes("pw-record")
    s.check("one profile has its style", until(lambda: mirror(deck)))
    deck.tap(14)
    s.check("another has its own", until(lambda: bars(deck)) and recorders())
    deck.tap(14)
    s.check("a still one ends the recording", until(lambda: not recorders()))
    deck.tap(14)
    s.check("and the first goes on in its style", until(lambda: mirror(deck)))
    s.check("the app is well", app.alive())


def late(s):
    """With a pretend helper, which goes on in the style before."""
    s.save(config("bars"))
    deck = s.plug_in()
    s.start()
    replace_helper(s)
    assert until(lambda: len(deck.images) == 15)
    helper = Helper(s)
    assert until(helper.told)
    helper.frame([100] * 30)
    assert until(lambda: segment(deck, 5, 0, 5, TRAIL))
    s.save(config("pads"))
    s.check("the helper is told the new style", until(lambda: helper.told()[-1]["style"] == "pads"), helper.views)
    rest = settled(deck)
    s.check("its old frame is gone", not segment(deck, 5, 0, 5, TRAIL))
    helper.frame([100] * 30)
    s.check("and a late one draws nothing", settled(deck) == rest)
    helper.frame([100] * 10)
    s.check("until one fits", until(lambda: near(deck.picture(0).getpixel((3, 3)), CREST)))


def sounds(s):
    """Every other style with real sound, one profile after the other."""
    deck, app, w, tools = start(s, *SOUNDS)
    for name, shows in SOUNDS.items():
        if name == "waterfall":
            s.check("the waterfall starts at the top", until(lambda: segment(deck, 0, 2, 0, CREST)) and not segment(deck, 5, 2, 5, CREST))
        s.check(f"{name} follows the sound", until(lambda: shows(deck)))
        w.shot(f"{name}.png")
        (tools / "quiet").touch()
        s.check(f"{name} rests in silence", until(lambda: RESTS.get(name, dark)(deck)))
        before = settled(deck)
        time.sleep(0.5)
        s.check(f"{name} then draws nothing", deck.drawn == before, deck.drawn - before)
        (tools / "quiet").unlink()
        deck.tap(14)
    s.check("the app is well", app.alive())


def pulse(s):
    deck, app, w, tools = start(s, "pulse")
    time.sleep(1.5)
    steady = settled(deck)
    s.check("a steady tone has no beats", dark(deck) and bool(s.processes("pw-record")), steady)
    (tools / "beat").touch()
    lit = lambda key: until(lambda: bright(deck, key))
    faded = lambda key: until(lambda: max(high for _, high in deck.picture(key).getextrema()) < 110)
    s.check("a beat lights the middle and fades, again and again", all(lit(7) and faded(7) for _ in range(3)))
    s.check("its ring reaches the corners", until(lambda: all(deck.drawn[k] > steady[k] + 2 for k in range(10))))
    lit(7)
    w.shot("pulse.png")
    (tools / "quiet").touch()
    s.check("the last ring runs out", until(lambda: dark(deck), 2))
    time.sleep(1)
    before = deck.drawn.copy()
    time.sleep(0.5)
    s.check("and then nothing is drawn", dark(deck) and deck.drawn == before, deck.drawn - before)
    s.check("the app is well", app.alive())


def unheard(s):
    """Nothing can record."""
    deck, app, w, tools = start(s, "scope", failing=True)
    s.check("a scope that can't listen rests in the middle", until(lambda: resting(deck)))
    w.click_on("deck/strip/profile0")
    s.check("and the form says why", until(lambda: w.place(THEME + "visual/error")))


SOUNDS = dict(pads=pads, scope=scope, waterfall=waterfall)
RESTS = dict(scope=resting)
TESTS = dict(choose=choose, switch=switch, late=late, pulse=pulse, sounds=sounds, unheard=unheard)
if len(sys.argv) == 1:
    running = [subprocess.Popen([sys.executable, __file__, name]) for name in TESTS]
    sys.exit(max(p.wait() for p in running))
with Session() as s:
    TESTS[sys.argv[1]](s)
