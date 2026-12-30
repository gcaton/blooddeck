"""Plugins saving their keys' settings."""
import json
import signal
import time

from harness import PLUGIN, Session, until

with Session() as s:
    log = s.folder / "p.log"
    s.save({"profiles": [{"name": "main", "keys": [{"key": 0, "label": "P", "plugin": "p", "settings": {"n": 0}}, {"key": 1, "label": "other"}]},
                         {"name": "more", "keys": [{"key": 0, "plugin": "p", "settings": {"n": 100}}]}],
            "plugins": [{"name": "p", "run": ["python3", str(PLUGIN), "p", str(log)]}]})
    deck = s.plug_in()
    app = s.start("--hidden")
    appears = lambda: [m for m in map(json.loads, log.read_text().splitlines()) if m["event"] == "appear"] if log.exists() else []
    until(appears)
    until(lambda: len(deck.drawn) == 15)

    def ask(*messages):
        """Has the plugin send `messages`."""
        s.folder.joinpath("p.log.do").write_text("\n".join(map(json.dumps, messages)))
        deck.tap(0)

    settings = lambda key=0, profile=0: s.entry(key, profile).get("settings")
    save = lambda value, key=0: {"event": "set_settings", "key": key, "settings": value}
    ask({"event": "set_label", "key": 0, "label": "mine"}, *[save({"n": n, "deep": [1, {"a": None}]}) for n in range(1, 51)])
    s.check("settings are saved", until(lambda: settings() == {"n": 50, "deep": [1, {"a": None}]}), settings())
    s.check("nothing else changes", s.entry(1) == {"key": 1, "label": "other"} and settings(0, 1) == {"n": 100} and s.entry(0)["label"] == "P")
    drawn = deck.drawn[0]
    time.sleep(1.5)
    s.check("saving doesn't reset the plugin's label or repeat appear", deck.drawn[0] == drawn and len(appears()) == 1, len(appears()))
    before = s.config.read_text()
    ask(save({"n": 1}, key=1), save([1]), save("x"), {"event": "set_settings", "key": 0})
    time.sleep(1.5)
    s.check("other keys and anything but an object are refused", s.config.read_text() == before)

    s.save(before[:-9])
    time.sleep(1.3)
    ask(save({"n": 7}))
    time.sleep(1.5)
    s.check("a broken file is not overwritten", s.config.read_text() == before[:-9])
    edited = json.loads(before)
    edited["profiles"][0]["keys"][1]["label"] = "edited"
    s.save(edited)
    s.check("once it is fixed both changes are kept", until(lambda: settings() == {"n": 7}) and s.entry(1)["label"] == "edited", s.load())
    s.check("the plugin never sees old settings", until(lambda: len(appears()) == 2) and appears()[-1]["keys"][0]["settings"] == {"n": 7}, appears())

    ask(save({"n": 8}))
    app.process.send_signal(signal.SIGTERM)
    s.check("settings are saved when quitting at once", app.exit_code() == 0 and settings() == {"n": 8}, settings())
    app = s.start("--hidden")
    s.check("and passed on at the next start", until(lambda: len(appears()) == 3) and appears()[-1]["keys"][0]["settings"] == {"n": 8}, appears()[-1:])
    ask(save({}))
    s.check("an empty object removes them", until(lambda: settings() is None), s.entry(0))
    s.check("still running", app.alive(), app.process.poll())
