"""Use a private curl command. Only validated, rounded coordinates get to it."""
import json
import time

from harness import Session, Window, until

with Session() as s:
    tools = s.folder / "tools"
    tools.mkdir()
    log = tools / "calls"
    log.touch()
    curl = tools / "curl"
    curl.write_text("""#!/bin/sh
echo "$*" >> "$TOOLS/calls"
/bin/cat "$TOOLS/response"
""")
    curl.chmod(0o755)
    (tools / "response").write_text(json.dumps(dict(
        current=dict(temperature_2m=21, weather_code=2, is_day=1),
        daily=dict(temperature_2m_min=[13, 15], temperature_2m_max=[20, 22], weather_code=[3, 61]))))
    s.env.update(TOOLS=str(tools), PATH=f"{tools}:{s.env['PATH']}")
    visible = [dict(key=0, plugin="weather", settings=dict(location="")),
               dict(key=1, plugin="weather", settings=dict(location="0,1&extra=2")),
               dict(key=2, profile="there")]
    there = [dict(key=0, plugin="weather", settings=dict(location="-27.4698, 153.0251")),
             dict(key=1, plugin="weather", settings=dict(location="-27.47,153.03", shows="tomorrow", unit="f")),
             dict(key=2, profile="main")]
    s.save(dict(profiles=[dict(name="main", keys=visible), dict(name="there", keys=there)], plugins=[dict(name="weather")]))
    deck, app = s.plug_in(), s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.drawn) == 15)
    time.sleep(.7)
    s.check("invalid or missing coordinates make no request", not log.read_text())
    deck.tap(2)
    assert until(lambda: log.read_text())
    time.sleep(.5)
    args = log.read_text()
    s.check("only the shared city coordinates reach Open-Meteo", len(args.splitlines()) == 1 and
            "https://api.open-meteo.com/v1/forecast?latitude=-27.47&longitude=153.03&" in args and
            "--proto =https" in args and "-27.4698" not in args, args)
    s.check("current and forecast differ", deck.images[0] != deck.images[1])
    w.click_key(0)
    s.check("display credits the provider and shows a live reading",
            w.place("side/form/source") is not None and w.place("side/form/forecast") is not None)
    w.press("Escape")
    deck.tap(2)
    deck.tap(2)
    time.sleep(.7)
    s.check("a quick profile change reuses the forecast", log.read_text() == args)
