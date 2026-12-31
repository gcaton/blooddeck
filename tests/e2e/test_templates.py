"""Preview and add ordinary profiles on a Mini and Music on an MK.2, with isolated audio tools."""
from harness import Model, Session, Window, until

MINI = Model("0063", 3, 2, 80, "mini")
OPEN = "side/form/templates"
UNDO = "deck/top/undo-cell/undo"


def preview(window, index):
    card = f"side/form/card-{index}/"
    window.click_on(OPEN)
    window.click_on(card + f"template-{index}")
    assert until(lambda: window.place(card + "return"))
    return card


def fake_wpctl(s):
    """The folder of a wpctl that notes changes in a file, and that file."""
    tools = s.folder / "tools"
    tools.mkdir()
    wpctl = tools / "wpctl"
    wpctl.write_text(r"""#!/bin/sh
case "$1" in
    list) printf '21\tmic\tAudio/Source\t*\n' ;;
    get-volume) echo 'Volume: 0.58' ;;
    *) echo "$*" >> "$CHANGES" ;;
esac
""")
    wpctl.chmod(0o755)
    return tools, s.folder / "changes"


with Session(MINI) as s:
    tools, changes = fake_wpctl(s)
    path = s.env["PATH"]
    s.env.update(PATH=str(tools), CHANGES=str(changes))
    original = dict(profiles=[dict(name="Meeting", keys=[dict(key=0, color="#ff0000")]),
                              dict(name="Work", keys=[dict(key=0, color="#00ff00")])],
                    plugins=[dict(name="counter")])
    s.save(original)
    before = s.config.read_bytes()
    deck = s.plug_in()
    app = s.start()
    s.env["PATH"] = path
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 6)
    w.click_on("deck/strip/profile1")
    assert until(lambda: deck.middle(0)[1] > 220)
    work = deck.images[0]

    card = preview(w, 0)
    w.shot("templates.png")
    s.check("preview fits five controls and a way back", w.place(card + "key-4") and not w.place(card + "key-5"))
    w.press("Escape")
    s.check("browsing and leaving change nothing", until(lambda: w.place(OPEN)) and s.config.read_bytes() == before
            and not s.processes("--plugin microphone"))

    for index, name in enumerate(("Meeting 2", "Streaming", "System Monitor", "Productivity")):
        card = preview(w, index)
        w.click_on(card + "add")
        assert until(lambda: len(s.load()["profiles"]) == 3)
        saved = s.load()
        added = saved["profiles"][-1]
        s.check(name + " keeps existing profiles and the startup setting",
                added["name"] == name and saved["profiles"][:2] == original["profiles"] and "startup_profile" not in saved)
        keys = added["keys"]
        s.check(name + " uses only the plugins that fit",
                [k["key"] for k in keys] == list(range(6)) and keys[5]["profile"] == "Work"
                and {p["name"] for p in saved["plugins"]} == {"counter"} | {k["plugin"] for k in keys[:5]})
        assert until(lambda: deck.images[0] != work)
        if index == 0:
            s.check("fixed mic buttons do not touch audio until pressed",
                    [k["settings"]["press"] for k in keys[:2]] == ["mute", "unmute"]
                    and until(lambda: s.processes("--plugin microphone")) and not changes.exists())
            deck.tap(5)
            s.check("the last key goes back to the starting profile", until(lambda: deck.images[0] == work))
        if index == 1:
            s.check("recording is explicit and stream status is read-only",
                    [k["settings"]["action"] for k in keys[:3]] == ["start-recording", "stop-recording", "live"])
        if index == 3:
            s.check("the focus timer alternates work and breaks",
                    keys[0]["settings"] == dict(style="ring", minutes=25, then="focus", **{"break": 5}, press="pause"))
            w.click_key(0)
            w.rename("Focus")
            s.check("template keys can be edited", until(lambda: s.entry(0, 2).get("label") == "Focus"))
            w.press("Escape")
            w.click_on(UNDO)
            assert until(lambda: s.load() == saved)
        w.click_on(UNDO)
        s.check("one Undo removes " + name + " and only its additions",
                until(lambda: s.config.read_bytes() == before and deck.images[0] == work))
    s.check("no audio setting changed", not changes.exists() and app.alive())

    # Replacing a bundled plugin is supported, but templates must never bind to it.
    original["plugins"].append(dict(name="microphone", run=["/usr/bin/true"]))
    s.save(original)
    card = preview(w, 0)
    s.check("a conflicting external plugin disables Add", until(lambda: w.place(card + "error"))
            and not w.place(card + "add") and s.load() == original)

with Session() as s:
    tools, changes = fake_wpctl(s)
    path = s.env["PATH"]
    s.env.update(PATH=f"{tools}:{s.folder}/no-sound", CHANGES=str(changes))
    s.save(dict(profiles=[dict(name="Work", keys=[dict(key=0, color="#00ff00")])], plugins=[]))
    before = s.config.read_bytes()
    deck = s.plug_in()
    app = s.start()
    s.env["PATH"] = path
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15)
    work = deck.images[0]
    w.resize(900, 600)
    card = preview(w, 4)
    w.middle(card + "add")
    w.shot("music-template.png")
    w.click_on(card + "add")
    assert until(lambda: len(s.load()["profiles"]) == 2)
    saved = s.load()["profiles"][1]
    s.check("Music brings its own theme", saved["name"] == "Music"
            and (saved["theme"]["palette"], saved["theme"]["effect"]) == ("spectrum", "music"))
    s.check("its controls and the way back fill the bottom row",
            [(k["key"], k.get("plugin") or k["profile"]) for k in saved["keys"]]
            == list(enumerate(("previous-track", "play-pause", "next-track", "mute", "Work"), 10)))
    s.check("the deck shows it and its helper runs", until(lambda: deck.images[0] != work and s.processes("--plugin visual:music")))
    w.resize(1200, 860)
    w.shot("music-added.png")
    w.click_on(UNDO)
    s.check("one Undo removes Music and stops its helper", until(lambda: s.config.read_bytes() == before and deck.images[0] == work
                                                                  and not s.processes("--plugin visual:music")))
    s.check("no volume changed", not changes.exists() and app.alive())
