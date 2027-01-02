blood := env("BLOOD", home_directory() / ".blood/bin/blood")
bin := "build/blooddeck"
window_bin := "build/blooddeck-window"
counter_bin := "build/blooddeck-counter"
e2e_builds := cache_directory() / "blooddeck-e2e"

_banner := '''
    .----------------.       __    __                __    __          __
    | [] [] [] [] [] |      / /_  / /___  ____  ____/ /___/ /__  _____/ /__
    | [] [] [] [] [] |     / __ \/ / __ \/ __ \/ __  / __  / _ \/ ___/ //_/
    | [] [] [] [] [] |    / /_/ / / /_/ / /_/ / /_/ / /_/ /  __/ /__/ ,<
    '----------------'   /_.___/_/\____/\____/\__,_/\__,_/\___/\___/_/|_|

    '''

[private]
default:
    @just --list --unsorted --list-heading {{quote(_banner)}}

_folder:
    @mkdir -p build

# Set up flatpak, native or all. --check only reports
[group('setup')]
[positional-arguments]
prereqs *ARGS:
    @python3 -I packaging/prereqs.py "$@"

# Build and install the Flatpak for your user
[group('setup')]
flatpak: (prereqs "--check")
    flatpak-builder --user --install --force-clean \
        --state-dir={{quote(cache_directory() / "blooddeck-flatpak/state")}} \
        {{quote(cache_directory() / "blooddeck-flatpak/build")}} packaging/io.github.gcaton.blooddeck.yml
    @flatpak ps --columns=application,commit | awk '\
        $1 == "io.github.gcaton.blooddeck" && $2 ~ /^[[:xdigit:]]+$/ { \
            print "blooddeck is still running. Choose Quit in its tray menu before starting the new build."; exit \
        }'
    @echo "Open blooddeck from the application menu or run 'flatpak run io.github.gcaton.blooddeck'."

# Add the native launcher after `just build-window`
[group('setup')]
install-desktop:
    #!/usr/bin/env bash
    set -eu
    program=$(realpath -e "{{window_bin}}")
    test -x "$program" || { echo "Build the window first." >&2; exit 1; }
    case "$program" in
        *'\'*|*'"'*|*'`'*|*'$'*|*'%'*|*$'\n'*|*$'\r'*) echo "This path cannot be used in a desktop file." >&2; exit 1 ;;
    esac
    data="${XDG_DATA_HOME:-$HOME/.local/share}"
    id=io.github.gcaton.blooddeck
    install -Dm644 "packaging/$id.svg" -t "$data/icons/hicolor/scalable/apps"
    mkdir -p "$data/applications"
    # The Wayland app id comes from the window title. X11 uses StartupWMClass.
    while IFS= read -r line; do
        if [[ $line == Exec=* ]]; then printf 'Exec="%s"\n' "$program"; else printf '%s\n' "$line"; fi
    done < "packaging/$id.desktop" > "$data/applications/blooddeck.desktop"

# Build and open the native window
[group('app')]
window: build-window
    {{window_bin}}

# Start the native app in the tray at login
[group('app')]
autostart-on: build build-window
    {{bin}} autostart on "$(realpath {{window_bin}})"

# Stop the native app from starting at login
[group('app')]
autostart-off: build
    {{bin}} autostart off

# Show the connected deck and its firmware
[group('deck')]
info: (run "info")

# Set the deck brightness from 0 to 100
[group('deck')]
brightness PERCENT: (run "brightness" PERCENT)

# Draw a drop on a key, counting from 0
[group('deck')]
draw KEY: (run "draw" KEY)

# Draw all keys and light each one while held
[group('deck')]
watch SECONDS="30": (run "watch" SECONDS)

# Build and run the CLI, e.g. `just run draw 3`
[group('deck')]
run *ARGS: build
    {{bin}} {{ARGS}}

# Compile the optimised CLI
[group('build')]
build: _folder
    {{blood}} build -o {{bin}}

# Compile the CLI with debug information
[group('build')]
build-dev: _folder
    {{blood}} build --dev -o {{bin}}

# Compile the native window app
[group('build')]
build-window: _folder
    @for file in lib/libwgpu_native.so include/webgpu/webgpu.h include/webgpu/wgpu.h; do \
        test -f "/usr/local/$file" || { echo "Missing /usr/local/$file. Run 'just prereqs native'."; exit 1; }; \
    done
    {{blood}} build blooddeck.window.main -o {{window_bin}}

# Compile the example counter plugin
[group('build')]
build-counter: _folder
    {{blood}} build blooddeck.counter.main -o {{counter_bin}}

# Remove the compiled programs
[group('build')]
clean:
    rm -f {{bin}} {{window_bin}} {{counter_bin}}

# Type-check the project
[group('checks')]
check:
    {{blood}} check

# Check for lint warnings
[group('checks')]
lint:
    {{blood}} lint

# Run unit tests, e.g. `just test -k brightness`
[group('checks')]
[positional-arguments]
test *ARGS:
    {{blood}} test "$@"
    @if [ "$#" -eq 0 ]; then python3 -B packaging/test_prereqs.py && python3 -B packaging/test_release.py; fi

# Test with a pretend deck, e.g. `just e2e plugins`
[group('checks')]
e2e *ARGS:
    mkdir -p {{e2e_builds}}
    {{blood}} build blooddeck.window.main -o {{e2e_builds}}/blooddeck-window & \
    {{blood}} build blooddeck.counter.main -o {{e2e_builds}}/blooddeck-counter && wait $!
    BLOODDECK_E2E_BUILDS={{e2e_builds}} python3 tests/e2e/run.py {{ARGS}}

# Check the installed Flatpak on a private desktop without a deck
[group('checks')]
e2e-flatpak:
    BLOODDECK_E2E_BUILDS={{quote(e2e_builds)}} python3 tests/e2e/flatpak.py

# Check, lint, test and build the CLI and counter
[group('checks')]
ci: check lint test build build-counter
