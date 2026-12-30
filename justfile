blood := env("BLOOD", home_directory() / ".blood/bin/blood")
bin := "build/blooddeck"
window_bin := "build/blooddeck-window"
counter_bin := "build/blooddeck-counter"
e2e_builds := cache_directory() / "blooddeck-e2e"

# List recipes
default:
    @just --list

_folder:
    @mkdir -p build

# Compile an optimised binary
build: _folder
    {{blood}} build -o {{bin}}

# Compile the window app (needs wgpu-native v29 in /usr/local)
build-window: _folder
    @test -f /usr/local/lib/libwgpu_native.so -a -f /usr/local/include/webgpu/webgpu.h || { echo "wgpu-native v29 is missing from /usr/local, see README.md"; exit 1; }
    {{blood}} build blooddeck.window.main -o {{window_bin}}

# Open a window that mirrors the deck
window: build-window
    {{window_bin}}

# Compile the example plugin, which counts key presses
build-counter: _folder
    {{blood}} build blooddeck.counter.main -o {{counter_bin}}

# Start the window app at login, hidden in the tray
autostart-on: build build-window
    {{bin}} autostart on "$(realpath {{window_bin}})"

# Stop starting at login
autostart-off: build
    {{bin}} autostart off

# Compile a debug binary
build-dev: _folder
    {{blood}} build --dev -o {{bin}}

# Compile, then run with ARGS, e.g. `just run draw 3`
run *ARGS: build
    {{bin}} {{ARGS}}

# Build the Flatpak and install it for this user, see packaging/README.md
flatpak:
    flatpak-builder --user --install --force-clean --state-dir={{cache_directory()}}/blooddeck-flatpak/state {{cache_directory()}}/blooddeck-flatpak/build packaging/io.github.gcaton.blooddeck.yml

# Show the connected deck and its firmware
info: (run "info")

# Set brightness, 0 to 100
brightness PERCENT: (run "brightness" PERCENT)

# Draw the drop picture on KEY, counted from 0
draw KEY: (run "draw" KEY)

# Draw every key, then light each one while it is pressed
watch SECONDS="30": (run "watch" SECONDS)

# Run tests, e.g. `just test -k brightness`
test *ARGS:
    {{blood}} test {{ARGS}}

# Run end-to-end tests with a pretend deck on a hidden desktop, e.g. `just e2e --repeat 5 deck`
e2e *ARGS:
    mkdir -p {{e2e_builds}}
    {{blood}} build blooddeck.window.main -o {{e2e_builds}}/blooddeck-window & \
    {{blood}} build blooddeck.counter.main -o {{e2e_builds}}/blooddeck-counter && wait $!
    BLOODDECK_E2E_BUILDS={{e2e_builds}} python3 tests/e2e/run.py {{ARGS}}

# Type-check everything
check:
    {{blood}} check

# Lint
lint:
    {{blood}} lint

# Everything that should pass before a commit
ci: check lint test build build-counter

# Remove the built programs
clean:
    rm -f {{bin}} {{window_bin}} {{counter_bin}}
