"""Move a deck, including custom art, to a new config directory through the Settings panel."""
import base64
import hashlib
import io
import json
import threading
import time

from PIL import Image

from harness import Gio, GLib, PLUGIN, Session, Window, until

FORM = "side/form/transfer/"
EXPORT = FORM + "actions/export"
IMPORT = FORM + "actions/import"
CONFIRM = FORM + "confirm/restore"
UNDO = "deck/top/undo-cell/undo"
SETTINGS = "deck/top/settings"


class Chooser:
    """The file chooser portal on the private bus. Deliver the response just after its method reply."""

    def __init__(self, desktop):
        self.path = None
        self.calls = []
        self.ready = threading.Event()
        self.desktop = desktop
        desktop.loop.get_context().invoke_full(GLib.PRIORITY_DEFAULT, self.serve)
        assert self.ready.wait(4)

    def serve(self):
        method = ('<method name="{}"><arg type="s" direction="in"/><arg type="s" direction="in"/>'
                  '<arg type="a{{sv}}" direction="in"/><arg type="o" direction="out"/></method>')
        service = Gio.DBusNodeInfo.new_for_xml(
            '<node><interface name="org.freedesktop.portal.FileChooser">' +
            method.format("OpenFile") + method.format("SaveFile") + '</interface></node>')
        self.desktop.bus.register_object("/org/freedesktop/portal/desktop", service.interfaces[0], self.selected, None, None)
        self.desktop._call("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "RequestName",
                           GLib.Variant("(su)", ("org.freedesktop.portal.Desktop", 0)))
        self.ready.set()
        return False

    def selected(self, bus, sender, _path, _interface, method, args, invocation):
        _, title, options = args.unpack()
        self.calls.append((method, title, options))
        handle = "/org/freedesktop/portal/desktop/request/" + sender[1:].replace(".", "_") + "/" + options["handle_token"]
        invocation.return_value(GLib.Variant("(o)", (handle,)))
        results = {} if self.path is None else {"uris": GLib.Variant("as", [self.path.as_uri()])}
        bus.emit_signal(sender, handle, "org.freedesktop.portal.Request", "Response",
                        GLib.Variant("(ua{sv})", (int(self.path is None), results)))


with Session() as s:
    origin = s.config.parent
    (origin / "icons").mkdir()
    photo = origin / "icons/office.png"
    Image.new("RGBA", (96, 96), (0, 245, 0, 255)).save(photo)
    (origin / "hue.json").write_text('{"secret":"bridge-private"}')
    (origin / "obs.json").write_text('{"secret":"stream-private"}')
    (origin / "unused.svg").write_text("<svg></svg>")
    s.save({"profiles": [
        {"name": "main", "keys": [{"key": 1, "run": ["true"]}, {"key": 4, "profile": "office"}]},
        {"name": "office", "keys": [{"key": 0, "icon": "icons/office.png"}, {"key": 2, "label": "Now", "color": "#253270",
                                    "sequence": [{"profile": "main", "key": 1}]},
                                   {"key": 6, "plugin": "counter", "settings": {"count": 17}}]}],
            "plugins": [{"name": "counter"}]})
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.drawn) == 15)
    w.click_on(SETTINGS)
    w.click_on("side/form/startup/startup-profile")
    w.click_on("side/form/startup/profiles/pick3")
    w.click_on("side/form/close/segments/pick1")
    s.check("startup and close preferences are saved", until(lambda: s.load().get("startup_profile") == "office"
                                                              and s.load().get("quit_on_close")))
    s.check("picking the startup profile leaves the running profile alone", deck.middle(0)[1] < 100)

    # There is no file chooser in this session yet.
    w.click_on(EXPORT)
    plain = s.folder / "manual.json"
    w.fill(FORM + "path", str(plain))
    w.click_on(FORM + "actions/use")
    s.check("a typed path works without a portal", until(plain.exists))
    assert until(lambda: w.place(EXPORT))
    s.check("the snapshot and temporary files are cleaned up", not list(origin.glob(".transfer-*")))

    picker = Chooser(s.desktop)
    w.click_on(IMPORT)
    s.check("cancelling the dialog leaves settings usable", until(lambda: picker.calls and w.place(IMPORT)))
    picker.path = s.config
    before = s.config.read_bytes()
    w.click_on(EXPORT)
    s.check("exporting over the running config is refused", until(lambda: w.place(FORM + "error")) and s.config.read_bytes() == before)

    backup = picker.path = s.folder / "My #1 deck + extras.json"
    w.click_on("side/form/model/brightness")
    w.click_on(EXPORT)
    assert until(backup.exists)
    assert until(lambda: w.place(FORM + "note"))
    s.check("SaveFile supplies a JSON name", picker.calls[-1][0] == "SaveFile" and picker.calls[-1][2]["current_name"] == "blooddeck.json")
    s.check("the single file is private and excludes logins and unused images",
            backup.stat().st_mode & 0o077 == 0 and "private" not in backup.read_text() and "unused.svg" not in backup.read_text())
    snapshot = json.loads(backup.read_text())
    assert until(lambda: "brightness" in s.load())
    s.check("the backup has every key and setting, including the latest brightness", snapshot["config"] == s.load())
    s.check("only the picture in use went with it", [p["icon"] for p in snapshot["pictures"]] == ["icons/office.png"])
    w.close()
    s.check("the close preference quits with a tray", app.exit_code() == 0)

    # Another PC, with an unrelated profile, a picture sharing the old file name, and its own login.
    s.env["XDG_CONFIG_HOME"] = str(s.folder / "pc2")
    s.config = s.folder / "pc2/blooddeck/config.json"
    root = s.config.parent
    (root / "icons").mkdir(parents=True)
    (root / "icons/office.png").write_text("keep this file")
    (root / "hue.json").write_text("another login")
    s.save({"profiles": [{"name": "original", "keys": [{"key": 0, "label": "Hi"}]}], "brightness": 75})
    prior = s.config.read_bytes()
    app = s.start()
    w = Window(s, app)
    w.click_on(SETTINGS)

    def preview(path):
        picker.path = path
        w.click_on(IMPORT)
        assert until(lambda: w.place(CONFIRM)), picker.calls[-1:]

    def staged():
        return list(root.glob(".transfer-*"))

    saved = root / "backups"

    def copies():
        return set(saved.glob("before-import-*.json"))

    broken = picker.path = s.folder / "broken.json"
    broken.write_text('{"profiles":[{"name":"oops","keys":[{"key":909}]}]}')
    w.click_on(IMPORT)
    s.check("a broken config never reaches confirmation", until(lambda: w.place(FORM + "error")) and not w.place(CONFIRM)
            and s.config.read_bytes() == prior and not staged())

    scheduled = s.folder / "scheduled.json"
    scheduled.write_text(json.dumps(dict(plugins=[dict(name="speed-test")],
                                         profiles=[dict(name="Main", theme=dict(effect="music"),
                                                        keys=[dict(key=0, plugin="speed-test")])])))
    preview(scheduled)
    s.check("preview explains replacement, backup and scheduled data use",
            w.place(FORM + "replace") and w.place(FORM + "review/speed") and s.config.read_bytes() == prior)
    s.check("and that the music animation listens", w.place(FORM + "review/listens"))
    w.middle(FORM + "review/listens")
    w.shot("listens.png")
    w.click_on(FORM + "confirm/cancel")

    typing = s.folder / "typing.json"
    typing.write_text(json.dumps(dict(plugins=[dict(name="macro")], profiles=[dict(name="Main", keys=[
        dict(key=0, hotkey="ctrl+c"), dict(key=1, label="Mute", plugin="macro", settings=dict(steps='super, 800ms, "hello", enter'))])])))
    preview(typing)
    s.check("the preview lists a hotkey, and a macro with its steps hidden",
            w.place(FORM + "review/program-0/executable") and not w.place(FORM + "review/program-0/details")
            and w.place(FORM + "review/program-1/details") and not w.place(FORM + "review/program-1/arguments"))
    w.click_on(FORM + "review/program-1/details")
    s.check("the steps can be inspected", w.place(FORM + "review/program-1/arguments"))
    w.shot("typing.png")
    w.click_on(FORM + "confirm/cancel")

    preview(backup)
    time.sleep(0.25)
    s.check("a deck without it doesn't mention listening", not w.place(FORM + "review/listens"))
    w.shot("preview.png")
    s.check("OpenFile only previews the deck", picker.calls[-1][0] == "OpenFile" and s.config.read_bytes() == prior
            and not list((root / "icons").glob("deck-*")))
    w.click_on(FORM + "confirm/cancel")
    s.check("cancel discards all staged files without saving a backup",
            until(lambda: not staged()) and s.config.read_bytes() == prior and not saved.exists())

    saved.write_text("leave this here")
    preview(backup)
    w.click_on(CONFIRM)
    s.check("failed backup stops replacement before installing pictures",
            until(lambda: w.place(FORM + "error")) and not list((root / "icons").glob("deck-*"))
            and saved.read_text() == "leave this here" and s.config.read_bytes() == prior and not staged())
    saved.rename(root / "obstruction")

    # A different file shows up under the second picture's destination while the preview is open.
    two = json.loads(backup.read_text())
    blue = io.BytesIO()
    Image.new("RGB", (64, 64), "blue").save(blue, "PNG")
    two["pictures"].append({"icon": "blue.png", "data": base64.b64encode(blue.getvalue()).decode()})
    two["config"]["profiles"][0]["keys"][0]["icon"] = "blue.png"
    both = s.folder / "two.json"
    both.write_text(json.dumps(two))
    preview(both)
    conflict = root / "icons" / ("deck-" + hashlib.sha256(blue.getvalue()).hexdigest() + ".png")
    conflict.write_text("added during review")
    w.click_on(CONFIRM)
    s.check("a late conflict rolls back the first picture without overwriting the second",
            until(lambda: w.place(FORM + "error")) and list((root / "icons").glob("deck-*")) == [conflict]
            and conflict.read_text() == "added during review" and not staged() and s.config.read_bytes() == prior)
    conflict.rename(root / "added-during-review")

    earlier = copies()
    preview(backup)
    backup.write_text('{"profiles":[{"name":"switched","keys":[]}]}')
    w.click_on(CONFIRM)
    s.check("confirmation imports the checked snapshot, even if the source file changed",
            until(lambda: s.load().get("startup_profile") == "office"))
    copy, = copies() - earlier
    s.check("a fresh private backup preserves the exact previous config",
            not copy.stat().st_mode & 0o077 and not saved.stat().st_mode & 0o077 and copy.read_bytes() == prior)
    s.check("the deck switches to that startup profile and displays its picture", until(lambda: deck.middle(0)[1] > 200))
    imported = s.entry(0, 1)["icon"]
    s.check("the picture has its own name and its original bytes",
            imported.startswith("icons/deck-") and (root / imported).read_bytes() == photo.read_bytes())
    s.check("unrelated files and the local login survive", (root / "icons/office.png").read_text() == "keep this file"
            and (root / "hue.json").read_text() == "another login" and not staged())
    s.check("multi-actions and settings are present", s.entry(2, 1)["sequence"] == [{"profile": "main", "key": 1}]
            and s.entry(6, 1)["settings"] == {"count": 17})
    w.shot("restored.png")
    w.click_on("side/form/model/brightness")
    w.click_on(UNDO)
    s.check("Undo restores the previous PC's config, including brightness", until(lambda: s.config.read_bytes() == prior))

    # A standalone config can start programs. The explicit review must happen before that.
    bare = s.folder / "config.json"
    log = s.folder / "external.log"
    checks = s.folder / "checks"
    check = s.folder / "check"
    check.write_text(f'#!/bin/sh\necho "$1" >> {checks}\necho ready\n')
    check.chmod(0o755)
    def status(index, arg):
        return dict(key=index, plugin="command-status", settings=dict(command=f"{check} '{arg}'", interval=3600))
    active = status(0, "on import")
    active["run"] = [str(check), "only on press", "x" * 550]
    bare.write_text(json.dumps({"profiles": [{"name": "old", "keys": [active, status(1, "on import"),
                                                                        {"key": 4, "plugin": "ext"}, status(35, "wide")]},
                                              {"name": "later", "keys": [status(0, "later")]}],
                                "plugins": [{"name": "ext", "run": ["python3", str(PLUGIN), "ext", str(log)]},
                                            {"name": "command-status"}]}))
    preview(bare)
    review = FORM + "review/"
    s.check("the preview lists an external plugin and a check with private arguments hidden",
            w.place(review + "program-0/executable") and w.place(review + "program-1/interval")
            and not w.place(review + "program-0/arguments"))
    w.click_on(review + "program-0/details")
    s.check("the external program can be inspected", w.place(review + "program-0/arguments"))
    w.click_on(review + "program-1/details")
    s.check("opening another command hides the first one",
            w.place(review + "program-1/arguments") and not w.place(review + "program-0/arguments"))
    w.shot("commands.png")
    w.click_on(review + "pages/next")
    w.click_on(review + "program-4/details")
    w.click_on(review + "program-4/parts/next")
    s.check("even long arguments are available to inspect", w.place(review + "program-4/parts/prev"))
    s.check("previewing does not run programs or checks", not log.exists() and not checks.exists())
    w.click_on(CONFIRM)
    s.check("confirmation installs and launches the plugin", until(log.exists) and s.load() == json.loads(bare.read_text()))
    s.check("only the shared visible check starts on import", until(checks.exists) and
            checks.read_text().splitlines() == ["on import"])
    preview(bare)
    w.click_on("side/form/model/brightness")
    w.click_on(CONFIRM)
    s.check("changing the current config turns a no-op into a fresh preview",
            until(lambda: w.place(FORM + "error")) and w.place(CONFIRM) and "brightness" in s.load())
    w.click_on(UNDO)
    s.check("Undo stops the plugin and cancels a preview that counted it as retained",
            until(lambda: not s.processes(str(log))) and s.config.read_bytes() == prior
            and not w.place(CONFIRM) and not staged())
    preview(plain)
    s.save({"profiles": [{"name": "edited", "keys": []}]})
    s.check("an external edit cancels a pending replacement", until(lambda: not w.place(CONFIRM))
            and s.load()["profiles"][0]["name"] == "edited" and not staged())

    preview(plain)
    w.click_on(CONFIRM)
    s.check("the same backup can be restored again without duplicating pictures",
            until(lambda: s.load().get("startup_profile") == "office") and len(list((root / "icons").glob("deck-*"))) == 1)
    w.close()
    assert app.exit_code() == 0
    seen = deck.drawn[0]
    app = s.start()
    w = Window(s, app)
    s.check("the restored startup profile works after a restart",
            until(lambda: deck.drawn[0] > seen and deck.middle(0)[1] > 200) and app.alive())
    w.close()
    assert app.exit_code() == 0
    (root / imported).rename(root / "saved-picture.png")
    seen = deck.drawn[0]
    app = s.start()
    w = Window(s, app)
    assert until(lambda: deck.drawn[0] > seen and deck.middle(0)[1] < 100)
    w.click_on(SETTINGS)
    unchanged = s.config.read_bytes()
    previous = copies()
    preview(plain)
    w.click_on(CONFIRM)
    s.check("restoring just a missing picture also redraws its key",
            until(lambda: deck.middle(0)[1] > 200) and s.config.read_bytes() == unchanged)
    s.check("no backup for a picture repair and earlier backups survive", copies() == previous and copy.read_bytes() == prior)
    preview(copy)
    w.click_on(CONFIRM)
    s.check("an automatic backup can be imported after restarting",
            until(lambda: s.load() == {"plugins": [], **json.loads(prior)}) and len(copies() - previous) == 1)
