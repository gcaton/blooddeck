"""Open pretend coding agents in a pretend terminal and follow their state on the key."""
import json
import os
from pathlib import Path
import signal
import socket
import subprocess

from harness import BUILDS, Session, Window, until

# Runs its command on a pty of its own, as a terminal does, and keeps what it shows.
TERMINAL = r"""#!/usr/bin/python3 -I
import os, pty, sys
log = os.open(os.environ["LOG"] + ".screen", os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
def read(fd):
    data = os.read(fd, 4096)
    os.write(log, data)
    return data
os.environ["TERMINAL_USED"] = os.path.basename(sys.argv[0])
pty.spawn([a for a in sys.argv[1:] if a not in ("-e", "--")], read)
"""
# Notes how it was started, then does what the test writes to its control file: runs the hooks of an event, or ends.
AGENT = r"""#!/usr/bin/python3 -I
import json, os, subprocess, sys, time
log = os.environ["LOG"]
args = sys.argv[1:]
with open(log, "a") as f:
    f.write(json.dumps([os.path.basename(sys.argv[0]), args, os.getcwd(), os.environ.get("KEY_FROM_RC"),
                        os.isatty(0), os.environ["TERMINAL_USED"], os.environ.get("BLOODDECK_SOCKET")]) + "\n")
hooks = json.loads(args[args.index("--settings") + 1])["hooks"] if "--settings" in args else {}
while True:
    time.sleep(.05)
    try:
        with open(log + ".do") as f: event = f.read()
        os.unlink(log + ".do")
    except FileNotFoundError:
        continue
    if event.startswith("exit"): sys.exit(int(event[4:]))
    name, _, kind = event.partition(" ")
    for group in hooks[name]:
        if group.get("matcher") and kind not in group["matcher"].split("|"): continue
        for h in group["hooks"]: subprocess.run(["sh", "-c", h["command"]], check=True)
"""


def program(path, text):
    path.write_text(text)
    path.chmod(0o755)


with Session() as s:
    home, log = s.folder / "home", s.folder / "log"
    log.touch()
    tools, agents, project = s.folder / "tools", home / "agents of mine", home / "it's a project"
    for folder in (tools, agents, project):
        folder.mkdir()
    for name in ("xdg-terminal-exec", "ghostty"):
        program(tools / name, TERMINAL)
    program(agents / "claude", AGENT)
    program(agents / "codex", AGENT)
    # Like nvm, only an interactive shell knows where the agents are.
    (home / ".bashrc").write_text(f'echo noise\nPATH="{agents}:$PATH"\nexport KEY_FROM_RC=secret\n')
    (home / ".bash_profile").write_text('. ~/.bashrc\n')
    git = lambda *args: subprocess.run(["git", "-C", project, "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                                       check=True, capture_output=True, text=True, env=s.env).stdout
    git("init", "-b", "trunk")
    git("commit", "--allow-empty", "-m", "x")
    s.env.update(PATH=f"{tools}:/usr/bin:/bin", LOG=str(log), SHELL="/bin/bash")
    started = lambda: [json.loads(line) for line in log.read_text().splitlines()]
    states = s.folder / "run/blooddeck-agents"
    do = lambda event: ((s.folder / "log.new").write_text(event), os.rename(s.folder / "log.new", s.folder / "log.do"))

    address = str(s.folder / "probe.sock")
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(address)
        listener.listen(1)
        listener.settimeout(5)
        with subprocess.Popen([BUILDS / "blooddeck-window", "--plugin", "coding-agent"],
                              env=dict(s.env, BLOODDECK_SOCKET=address)) as child:
            with listener.accept()[0] as conn, conn.makefile("r") as stream:
                conn.settimeout(10)
                assert json.loads(stream.readline())["name"] == "coding-agent"
                send = lambda **m: conn.sendall((json.dumps(m) + "\n").encode())
                folder = "~/it's a project"
                hostile = "$(touch gone) `touch gone` 'and' \"so on\""
                keys = [dict(folder=folder, prompt=hostile, model="opus"),
                        dict(agent="codex", folder=folder, start="continue", terminal="ghostty", args="--search"),
                        dict(agent="gemini"), dict(agent="codex", folder="/nowhere"),
                        dict(agent="codex", folder=folder, worktree=True)]
                send(event="appear", keys=[dict(key=i, context=10 + i, settings=k) for i, k in enumerate(keys)])
                labels, choices, readings = {}, {}, {}

                def wait(test):
                    while not test():
                        m = json.loads(stream.readline())
                        if m["event"] == "set_label":
                            labels[m["key"]] = m["label"]
                        elif m["event"] == "set_reading":
                            readings[m["key"]] = m["reading"]
                        elif m["event"] == "set_devices":
                            choices[m["name"]] = {d["id"]: d["title"] for d in m["devices"]}
                    return True

                def press(key):
                    send(event="key_down", key=key)
                    send(event="key_up", key=key)

                shows = lambda key, text: wait(lambda: labels.get(key) == f"it's a project\n{text}")
                wait(lambda: len(labels) == 5)
                s.check("agents only the login shell finds are found", choices["agent"]["claude"] == "Claude Code"
                        and choices["agent"]["gemini"] == "Gemini CLI (not installed)", choices)
                s.check("only terminals that are there are offered", "ghostty" in choices["terminal"] and "foot" not in choices["terminal"])
                s.check("a key shows its branch, a missing agent or a missing folder",
                        labels[0] == "it's a project\ntrunk" and "Not installed" in labels[2] and "No folder" in labels[3], labels)

                press(0)
                press(0)
                shows(0, "Running")
                assert until(started)
                name, args, cwd, secret, tty, used, sock = started()[0]
                s.check("the agent starts in the project with the shell's environment",
                        (name, cwd, secret, tty, used, sock) == ("claude", str(project), "secret", True, "xdg-terminal-exec", None))
                s.check("model and prompt arrive as they were typed", args[:2] == ["--model", "opus"] and args[-1] == hostile)
                s.check("nothing in a prompt is run by a shell", not list(home.rglob("gone")))
                for event, text, busy in (("UserPromptSubmit", "Working", True), ("PermissionRequest", "Needs you", False), ("PostToolUse", "Working", True),
                                          ("Stop", "Done", False), ("Notification permission_prompt", "Needs you", False), ("Interrupt", "Done", False)):
                    do(event)
                    s.check(f"{event} shows {text}", shows(0, text) and wait(lambda: readings[0].get("on") == busy))
                s.check("a second quick press opens nothing more", len(started()) == 1)
                do("exit0")
                s.check("the key goes back to the branch at the end", shows(0, "trunk") and until(lambda: not list(states.iterdir())), list(states.iterdir()))

                press(1)
                shows(1, "Running")
                assert until(lambda: len(started()) == 2)
                s.check("the last Codex session goes on in the chosen terminal",
                        started()[1][1] == ["--search", "resume", "--last"] and started()[1][5] == "ghostty", started()[1])
                do("exit3")
                shows(1, "trunk")
                screen = s.folder / "log.screen"
                s.check("a failure is explained and leaves a shell", until(lambda: "Codex ended with code 3" in screen.read_text())
                        and until(lambda: s.processes("/bin/bash")), screen.read_text())

                press(4)
                assert until(lambda: len(started()) == 3)
                tree = Path(started()[2][2])
                s.check("a worktree of its own is added beside the project", tree.parent == home and tree.name.startswith("it's a project-agent-")
                        and tree.name.removeprefix("it's a project-") in git("branch"), tree)
                shows(4, "Running")
                pid = int(next(f for f in states.iterdir() if "." in f.name).name.rpartition(".")[2])
                os.kill(pid, signal.SIGKILL)
                s.check("a killed terminal doesn't stay on the key", shows(4, "trunk"))
                conn.shutdown(socket.SHUT_WR)
                assert child.wait(timeout=4) == 0
    for pid in s.processes("agents of mine"):
        os.kill(pid, signal.SIGKILL)

    # The whole app: from the library to the deck, and what a press opens outlives the app.
    log.write_text("")
    s.save(dict(profiles=[dict(name="A", keys=[dict(key=0, plugin="coding-agent", settings=dict(agent="codex", folder=str(project)))])],
                plugins=[dict(name="coding-agent")]))
    deck = s.plug_in()
    app = s.start()
    w = Window(s, app)
    assert until(lambda: len(deck.images) == 15)
    # A press before the plugin has connected goes nowhere, so wait for its first reading to reach the form.
    w.click_key(0)
    s.check("the form tells about the agent", until(lambda: w.place("side/form/option0/detail") is not None, 15))
    before = deck.images[0]
    deck.tap(0)
    s.check("a press on the deck opens the agent and changes the key", until(lambda: len(started()) == 1 and deck.images[0] != before, 10), started())
    w.shot("coding-agent.png")
    os.kill(app.pid, signal.SIGTERM)
    until(lambda: not s.processes("--plugin coding-agent"))
    s.check("quitting the app leaves the agent open", bool(s.processes("agents of mine/codex")))
