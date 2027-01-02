"""Work out the next version from the commits since the last release, and write it into the files that hold it.

Prints `tag` and `previous` for the Flatpak workflow. Versions come from the tags, because `main` keeps an old one.
"""

import datetime
from pathlib import Path
import re
import subprocess
import sys
from xml.sax.saxutils import escape

PACKAGE = "package.blood"
ABOUT = "src/app/about.blood"
METAINFO = "packaging/io.github.gcaton.blooddeck.metainfo.xml"

VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
SUBJECT = re.compile(r"([a-z]+)(?:\([^)]*\))?!?: *(.*)")
# Squashed pull requests list their commits as bullets.
BREAKING = re.compile(r"^(?:(?:\* )?[a-z]+(?:\([^)]*\))?!:|BREAKING[ -]CHANGE:)", re.MULTILINE)
RELEASES = re.compile(r"(?<=<releases>\n).*(?=  </releases>)", re.DOTALL)
# People using the app don't notice these.
QUIET = {"build", "chore", "ci", "docs", "refactor", "style", "test"}


def parse(text):
    match = VERSION.fullmatch(text)
    return tuple(map(int, match.groups())) if match else None


def show(version):
    return ".".join(map(str, version))


def git(top, *args):
    return subprocess.run(["git", "-C", top, *args], check=True, stdout=subprocess.PIPE, text=True).stdout


def kind(message):
    """The type and description in a commit's first line."""
    subject = message.partition("\n")[0]
    match = SUBJECT.fullmatch(subject)
    return match.groups() if match else ("", subject)


def noticeable(message):
    return kind(message)[0] not in QUIET or BREAKING.search(message)


def next_version(last, messages):
    """The version after `last`, or None if nobody would notice the changes."""
    major, minor, patch = last
    messages = [m for m in messages if noticeable(m)]
    if not messages:
        return None
    breaking = any(BREAKING.search(m) for m in messages)
    if breaking and major:
        return major + 1, 0, 0
    if breaking or any(kind(m)[0] == "feat" for m in messages):
        return major, minor + 1, 0
    return major, minor, patch + 1


def notes(messages):
    lines = []
    for message in filter(noticeable, messages):
        text = re.sub(r" \(#[0-9]+\)$", "", kind(message)[1])
        lines.append(f"          <li>{escape(text[:1].upper() + text[1:])}</li>\n")
    if not lines:
        return "        <p>Maintenance release.</p>\n"
    return "        <ul>\n" + "".join(lines) + "        </ul>\n"


def replace(pattern, new, text, name):
    text, count = re.subn(pattern, lambda _: new, text)
    if not count:
        sys.exit(f"Could not find where to write the version in {name}")
    return text


def prepare(top, wanted, today):
    """Write the next version into the files. Returns it, and the tag before it or an empty string."""
    tags = [v for v in (parse(t[1:]) for t in git(top, "tag", "--list", "v*").split()) if v]
    last = max(tags, default=None)
    previous = f"v{show(last)}" if last else ""
    package = (top / PACKAGE).read_text()
    messages = []
    if last:
        # The tag is one commit beside main, so this is what main gained since.
        log = git(top, "log", "-z", "--format=%B", f"{previous}..HEAD")
        messages = [m.strip() for m in log.split("\0") if m.strip()]

    if wanted:
        version = parse(wanted)
        if not version:
            sys.exit("The version must look like 1.2.3")
        if last and version <= last:
            sys.exit(f"The version must be higher than {show(last)}")
    elif last:
        version = next_version(last, messages)
        if not version:
            sys.exit(f"Nothing to release since {previous}. Enter a version to release anyway.")
    else:
        version = parse(re.search(r'version: "([^"]+)"', package)[1])
    text = show(version)

    about = (top / ABOUT).read_text()
    metainfo = (top / METAINFO).read_text()
    package = replace(r'(?<=version: ")[^"]+', text, package, PACKAGE)
    about = replace(r'(?<=VERSION: str = ")[^"]+', text, about, ABOUT)
    metainfo = replace(r"(?<=/blooddeck/)v[0-9.]+(?=/packaging/)", f"v{text}", metainfo, METAINFO)
    # main doesn't have the entries of earlier releases, but the last tag does.
    source = git(top, "show", f"{previous}:{METAINFO}") if last else metainfo
    entries = RELEASES.search(source)[0]
    if f'<release version="{text}"' in entries:
        entries = replace(rf'(?<=<release version="{re.escape(text)}" date=")[^"]+', today, entries, METAINFO)
    else:
        entries = (f'    <release version="{text}" date="{today}">\n      <description>\n{notes(messages)}'
                   f"      </description>\n    </release>\n{entries}")
    metainfo = replace(RELEASES, entries, metainfo, METAINFO)

    (top / PACKAGE).write_text(package)
    (top / ABOUT).write_text(about)
    (top / METAINFO).write_text(metainfo)
    return text, previous


def main(args, top=Path(__file__).resolve().parents[1]):
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    version, previous = prepare(top, args[0] if args else "", today)
    print(f"tag=v{version}\nprevious={previous}")


if __name__ == "__main__":
    main(sys.argv[1:])
