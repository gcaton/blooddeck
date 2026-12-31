"""Private Open-Meteo forecasts and explicit place searches."""
import json
import time

from harness import Session, Window, until

with Session() as s:
    tools = s.folder / "tools"
    tools.mkdir()
    opened = tools / "opened"
    opened.touch()
    (tools / "xdg-open").write_text('#!/bin/sh\necho "$1" >> "$TOOLS/opened"\n')
    (tools / "xdg-open").chmod(0o755)
    log = tools / "calls"
    log.touch()
    curl = tools / "curl"
    curl.write_text("""#!/bin/sh
echo "$*" >> "$TOOLS/calls"
case "$*" in
    *geocoding-api*) /bin/cat "$TOOLS/results"; exit ;;
esac
/bin/cat "$TOOLS/response"
""")
    curl.chmod(0o755)
    (tools / "response").write_text(json.dumps(dict(
        current=dict(temperature_2m=21, weather_code=2, is_day=1, relative_humidity_2m=70, wind_speed_10m=16),
        daily=dict(temperature_2m_min=[13, 15], temperature_2m_max=[20, 22], weather_code=[3, 61],
                   wind_speed_10m_max=[22, 37]))))
    results = tools / "results"
    results.write_text(json.dumps(dict(results=[
        dict(name="Brisbane", admin1="Queensland", country="Australia", latitude=-27.46794, longitude=153.02809),
        dict(name="Brisbane", admin1="California", country="United States", latitude=37.68077, longitude=-122.39997)])))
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
    s.check("no credit above the deck without readings", not w.place("deck/top/weather"))
    deck.tap(2)
    assert until(lambda: log.read_text())
    time.sleep(.5)
    args = log.read_text()
    s.check("only the shared city coordinates reach Open-Meteo", len(args.splitlines()) == 1 and
            "https://api.open-meteo.com/v1/forecast?latitude=-27.47&longitude=153.03&" in args and
            "--proto =https" in args and "-27.4698" not in args, args)
    s.check("current and forecast differ", deck.images[0] != deck.images[1])
    w.click_key(0)
    s.check("the editor shows a live reading", until(lambda: w.place("side/form/forecast")))
    for link, url in [
        ("deck/top/weather", "https://open-meteo.com/"),
        ("side/form/credits/source", "https://open-meteo.com/"),
        ("side/form/credits/licence", "https://creativecommons.org/licenses/by/4.0/"),
        ("side/form/place/geonames", "https://www.geonames.org/"),
    ]:
        opened.write_text("")
        w.click_on(link)
        s.check(f"{link} opens the right attribution", until(lambda: opened.read_text().strip() == url))
    w.press("Escape")
    deck.tap(2)
    deck.tap(2)
    time.sleep(.7)
    s.check("a quick profile change reuses the forecast", log.read_text() == args)
    deck.tap(2)
    w.click_key(0)
    field = "side/form/place/find/query"
    first = "side/form/place/results/pick0"
    w.fill(field, "Brisbane")
    s.check("typing a search is private and leaves the key unchanged",
            log.read_text() == args and s.entry(0)["settings"] == {"location": ""})
    w.press("Return")
    s.check("an explicit search offers cities in different regions", until(lambda: w.place(first))
            and w.place("side/form/place/results/pick1") and "geocoding-api.open-meteo.com/v1/search?name=Brisbane&" in log.read_text())
    w.shot("locations.png")
    w.click_on(first)
    s.check("selecting a city saves only the place and rounded coordinates and reuses the existing forecast",
            until(lambda: s.entry(0)["settings"].get("place") == "Brisbane, Queensland, Australia")
            and s.entry(0)["settings"]["location"] == "-27.47,153.03" and until(lambda: w.place("side/form/forecast"))
            and len(log.read_text().splitlines()) == 2)
    old = deck.images[0]
    w.pick("side/form/option2", 3)
    s.check("humidity changes the key, hides degrees and needs no extra request",
            until(lambda: deck.images[0] != old) and s.entry(0)["settings"]["metric"] == "humidity"
            and not w.place("side/form/option3") and len(log.read_text().splitlines()) == 2)
    w.pick("side/form/option2", 4)
    w.pick("side/form/option4", 1)
    w.pick("side/form/option1", 2)
    s.check("forecast wind has its own units", until(lambda: s.entry(0)["settings"].get("shows") == "tomorrow")
            and s.entry(0)["settings"]["wind_unit"] == "mph" and len(log.read_text().splitlines()) == 2)
    w.shot("wind.png")
    results.write_text("{}")
    w.fill(field, "Nowhere")
    w.click_on("side/form/place/find/search")
    s.check("empty search results leave the previous selection alone",
            until(lambda: len(log.read_text().splitlines()) == 3) and until(lambda: w.place("side/form/place/status"))
            and not w.place(first) and s.entry(0)["settings"]["location"] == "-27.47,153.03")
    w.click_on("side/form/place/coordinates")
    w.fill("side/form/option0", "1")
    w.press("comma")
    w.type("2")
    w.press("Return")
    s.check("manual coordinates clear the old city name and fetch a new forecast",
            until(lambda: "latitude=1.0&longitude=2.0&" in log.read_text()) and not s.entry(0)["settings"].get("place"))
