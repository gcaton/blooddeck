"""Check and install what blooddeck needs, without starting the app or touching the deck."""

import argparse
import ctypes
import ctypes.util
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "io.github.gcaton.blooddeck.yml"
RULES = HERE / "60-blooddeck.rules"
SYSTEM_RULES = Path("/etc/udev/rules.d") / RULES.name
PREFIX = Path("/usr/local")
WGPU = ("lib/libwgpu_native.so", "include/webgpu/webgpu.h", "include/webgpu/wgpu.h")
BLOOD = os.environ.get("BLOOD", str(Path.home() / ".blood/bin/blood"))
VERSION = re.search(r'\btoolchain:\s*"([^"]+)"', (HERE.parent / "package.blood").read_text())[1]


def succeeds(*command, source=None):
    return shutil.which(command[0]) is not None and subprocess.run(
        command, input=source, text=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    ).returncode == 0


def run(*command):
    print("+", *command, flush=True)
    subprocess.run(command, check=True)


def admin(*command):
    if os.geteuid():
        run("sudo", *command)
    else:
        run(*command)


# The window's shaders use C23 #embed. A Clang that can build the CLI may still lack it.
PROBE = """\
#ifndef __clang__
#error Clang required
#endif
static const unsigned char data[] = {
#embed "package.blood"
};
"""


def missing_packages(args):
    """Map failed checks to Fedora and Debian package names."""
    missing = {}

    def need(test, label, rpm, deb=None):
        if not test:
            missing[label] = (rpm, deb or rpm)

    def tool(name, rpm=None, deb=None):
        need(shutil.which(name), name, rpm or name, deb)

    desktops = set(os.getenv("XDG_CURRENT_DESKTOP", "").split(":"))
    gnome = "GNOME" in desktops
    tool("xdg-open", "xdg-utils")
    if os.getenv("WAYLAND_DISPLAY") and (args.flatpak or gnome):
        tool("Xwayland", "xorg-x11-server-Xwayland", "xwayland")
    if args.udev:
        tool("udevadm", "systemd-udev", "udev")
    if args.flatpak:
        for name in ("flatpak", "flatpak-builder", "unzip", "tar", "gzip"):
            tool(name)
    if args.native:
        tool("git")
        tool("setsid", "util-linux-core", "util-linux")
        tool("ld", "binutils")
        cc = os.getenv("BLOOD_CC", "clang")
        need(succeeds(cc, "-std=c23", "-fsyntax-only", "-x", "c", "-", source=PROBE),
             f"{cc} with C23 #embed support", "clang")
        tool("pkg-config", "pkgconf-pkg-config", "pkg-config")
        for library, rpm, deb in (
            ("wayland-client", "wayland-devel", "libwayland-dev"),
            ("xcb", "libxcb-devel", "libxcb1-dev"),
            ("xcb-randr", "libxcb-devel", "libxcb-randr0-dev"),
            ("xkbcommon", "libxkbcommon-devel", "libxkbcommon-dev"),
            ("freetype2", "freetype-devel", "libfreetype-dev"),
            ("harfbuzz", "harfbuzz-devel", "libharfbuzz-dev"),
            ("fontconfig", "fontconfig-devel", "libfontconfig-dev"),
        ):
            need(succeeds("pkg-config", "--exists", library), library, rpm, deb)
        need(ctypes.util.find_library("vulkan"), "Vulkan loader", "vulkan-loader", "libvulkan1")
        paths = os.getenv("VK_DRIVER_FILES") or os.getenv("VK_ICD_FILENAMES")
        roots = ("/etc", "/usr/share", "/usr/local/share", Path.home() / ".local/share")
        drivers = (Path(p) for p in paths.split(":")) if paths else (
            driver for root in roots for driver in Path(root).glob("vulkan/icd.d/*.json"))
        need(any(driver.is_file() for driver in drivers), "Vulkan driver", "mesa-vulkan-drivers")
    if args.plugins:
        tool("curl")
        tool("df", "coreutils")
        tool("/bin/cat", "coreutils")
        if args.native:
            tool("/usr/bin/date", "coreutils")
            need(Path("/usr/share/zoneinfo/UTC").is_file(), "time zone data", "tzdata")
        tool("wpctl", "wireplumber")
        tool("pw-record", "pipewire-utils", "pipewire-bin")
        for name in ("busctl", "systemd-inhibit", "systemctl"):
            tool(name, "systemd")
        tool("notify-send", "libnotify", "libnotify-bin")
        tool("avahi-browse", "avahi-tools", "avahi-utils")
        tool("avahi-resolve-host-name", "avahi-tools", "avahi-utils")
        need(shutil.which("avahi-daemon") or Path("/usr/sbin/avahi-daemon").is_file(),
             "avahi-daemon", "avahi", "avahi-daemon")
        tool("pkexec", "polkit", "pkexec")
        if desktops & {"GNOME", "Unity", "Cinnamon", "X-Cinnamon"}:
            tool("gsettings", "glib2", "libglib2.0-bin")
        if "KDE" in desktops:
            tool("plasma-apply-wallpaperimage", "plasma-workspace")
            tool("kscreen-doctor", "libkscreen", "libkscreen-bin")
        if not gnome and os.getenv("XDG_CURRENT_DESKTOP"):
            tool("dunstctl", "dunst")
        need(succeeds("python3", "-I", "-c", "import http.client, ssl"), "Python 3 HTTPS for Hue", "python3")
        need(succeeds("python3", "-I", "-c", "from websocket import ABNF, create_connection"),
             "Python websocket-client", "python3-websocket-client", "python3-websocket")
    return missing


def install_packages(missing):
    if shutil.which("dnf"):
        manager, index = "dnf", 0
    elif shutil.which("apt-get"):
        manager, index = "apt-get", 1
    else:
        sys.exit("Install the listed host dependencies with your distribution's package manager.")
    admin(manager, "install", *sorted({names[index] for names in missing.values()}))


def missing_refs():
    # --show-manifest creates .flatpak-builder in its working directory.
    with tempfile.TemporaryDirectory() as temp:
        manifest = json.loads(subprocess.check_output(
            ["flatpak-builder", "--show-manifest", MANIFEST], cwd=temp))
    branch = manifest["runtime-version"]
    refs = [f"{name}//{branch}" for name in
            (manifest["runtime"], manifest["sdk"], *manifest["sdk-extensions"])]
    # Both system and per-user installations are visible to the builder.
    return [ref for ref in refs if not succeeds("flatpak", "info", "--show-ref", ref)]


def install_refs(refs):
    run("flatpak", "remote-add", "--user", "--if-not-exists", "flathub",
        "https://dl.flathub.org/repo/flathub.flatpakrepo")
    run("flatpak", "install", "--user", "flathub", *refs)


def archive(name, folder):
    """Use the same sources and SHA-256 pins as flatpak-builder."""
    sources = json.loads((HERE / f"{name}.json").read_text())
    source = next(s for s in sources if os.uname().machine in s["only-arches"])
    url, digest = source["url"], source["sha256"]
    path = Path(folder) / url.split("/")[-1]
    cache = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache")
    cached = cache / "blooddeck-flatpak/state/downloads" / digest / path.name
    if cached.is_file():
        shutil.copyfile(cached, path)
    else:
        print("Downloading", url, flush=True)
        with urllib.request.urlopen(url, timeout=60) as response, path.open("wb") as out:
            shutil.copyfileobj(response, out)
    checksum = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            checksum.update(block)
    if checksum.hexdigest() != digest:
        sys.exit(f"SHA-256 mismatch for {path.name}. Refusing to install it.")
    return path


def has_blood():
    if not shutil.which(BLOOD):
        return False
    result = subprocess.run([BLOOD, "--version"], capture_output=True, text=True)
    return result.returncode == 0 and result.stdout.split()[:2] == ["blood", VERSION]


def install_blood():
    root = Path.home() / ".blood"
    compiler = Path(BLOOD)
    if "BLOOD" in os.environ or compiler.exists() or compiler.is_symlink():
        sys.exit(f"Set BLOOD to a working Blood {VERSION} compiler. Leaving {compiler} alone.")
    tools = root / "toolchains"
    tools.mkdir(parents=True, exist_ok=True)
    target = tools / f"v{VERSION}"
    if not target.exists():
        if not hasattr(tarfile, "data_filter"):
            sys.exit("Update Python 3 for safe archive extraction before installing Blood.")
        with tempfile.TemporaryDirectory(dir=tools) as temp:
            staging = Path(temp) / "compiler"
            with tarfile.open(archive("blood", temp)) as bundle:
                bundle.extractall(staging, filter="data")
            staging.rename(target)
    if not os.access(target / "blood", os.X_OK):
        sys.exit(f"Missing compiler in {target}. Check your Blood installation.")
    compiler.parent.mkdir(parents=True, exist_ok=True)
    compiler.symlink_to(target / "blood")


def has_wgpu():
    if not all((PREFIX / f).is_file() for f in WGPU):
        return False
    try:
        return ctypes.CDLL(str(PREFIX / WGPU[0])).wgpuGetVersion() >> 24 == 29
    except (OSError, AttributeError):
        return False


def install_wgpu():
    with tempfile.TemporaryDirectory() as temp:
        with zipfile.ZipFile(archive("wgpu-native", temp)) as bundle:
            for name in WGPU:
                bundle.extract(name, temp)
        for name in WGPU:
            dest = PREFIX / name
            if dest.is_symlink() or (dest.exists() and dest.read_bytes() != (Path(temp) / name).read_bytes()):
                sys.exit(f"Refusing to replace a different {dest}. Move it aside or install wgpu-native v29.")
        for name in WGPU:
            if not (PREFIX / name).exists():
                mode = "-Dm755" if name.endswith(".so") else "-Dm644"
                admin("install", mode, Path(temp) / name, PREFIX / name)


def install_rules():
    if SYSTEM_RULES.exists() or SYSTEM_RULES.is_symlink():
        sys.exit(f"Review {SYSTEM_RULES} and merge changes by hand. Leaving it alone.")
    print("Granting the active local user access to Elgato decks, virtual input and display I²C.")
    admin("install", "-Dm644", RULES, SYSTEM_RULES)
    admin("udevadm", "control", "--reload")
    print("Reconnect the deck or reboot to apply the rules to existing devices.")


def main(argv):
    parser = argparse.ArgumentParser(prog="just prereqs", description=__doc__, allow_abbrev=False)
    parser.add_argument("target", choices=("flatpak", "native", "all"), nargs="?", default="flatpak",
                        help="default is flatpak, all includes both builds and plugin tools")
    parser.add_argument("--check", action="store_true", help="only report missing prerequisites")
    parser.add_argument("--plugins", action="store_true", help="include host tools for bundled plugins")
    parser.add_argument("--udev", action="store_true",
                        help="include device rules for decks, virtual input and display I²C")
    args = parser.parse_args(argv)
    args.flatpak = args.target != "native"
    args.native = args.target != "flatpak"
    args.plugins = args.plugins or args.target == "all"
    if sys.platform != "linux" or os.uname().machine not in ("x86_64", "aarch64"):
        sys.exit("Blooddeck's pinned archives support Linux x86_64 and aarch64.")

    missing = []

    def ensure_group(probe, install):
        items = probe()
        if items:
            print("Missing", ", ".join(items), flush=True)
            if not args.check:
                install(items)
                items = probe()
            missing.extend(items)
        return not items

    def ensure(label, ready, install):
        return ensure_group(lambda: [] if ready() else [label], lambda _: install())

    ensure_group(lambda: missing_packages(args), install_packages)
    if args.flatpak and shutil.which("flatpak-builder"):
        ensure_group(missing_refs, install_refs)
    if args.native:
        if ensure(f"Blood {VERSION}", has_blood, install_blood):
            # Like the Flatpak build, fetch against package.lock before using --frozen.
            # --frozen also forbids filling an empty package cache.
            ensure("locked Blood packages", lambda: succeeds(BLOOD, "--frozen", "pkg", "fetch", "--offline"),
                   lambda: run(BLOOD, "pkg", "fetch"))
        ensure("wgpu-native v29 in /usr/local", has_wgpu, install_wgpu)
    if args.udev:
        ensure(str(SYSTEM_RULES), lambda: SYSTEM_RULES.is_file() and
               SYSTEM_RULES.read_bytes() == RULES.read_bytes(), install_rules)
    if missing:
        if args.check:
            fix = " ".join(["just prereqs"] + [arg for arg in argv if arg != "--check"])
            sys.exit(f"Run '{fix}' to install missing prerequisites.")
        sys.exit("Still missing " + ", ".join(missing))
    selected = [name for name, enabled in (("Flatpak", args.flatpak), ("native builds", args.native),
                ("plugin tools", args.plugins), ("device rules", args.udev)) if enabled]
    print("Prerequisites ready for", ", ".join(selected))
    if not args.udev and not SYSTEM_RULES.exists():
        target = " native" if not args.flatpak else ""
        print(f"If your existing rules don't cover the deck, run 'just prereqs{target} --udev'.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, subprocess.CalledProcessError, tarfile.TarError, zipfile.BadZipFile) as error:
        sys.exit(str(error))
