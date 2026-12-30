blood := env("BLOOD", home_directory() / ".blood/bin/blood")
bin := "./blooddeck"
window_bin := "./blooddeck-window"

# List recipes
default:
    @just --list

# Compile an optimised binary
build:
    {{blood}} build -o {{bin}}

# Compile the window app (needs wgpu-native v29 in /usr/local)
build-window:
    @test -f /usr/local/lib/libwgpu_native.so -a -f /usr/local/include/webgpu/webgpu.h || { echo "wgpu-native v29 is missing from /usr/local, see README.md"; exit 1; }
    {{blood}} build blooddeck.window.main -o {{window_bin}}

# Open a window that mirrors the deck
window: build-window
    {{window_bin}}

# Compile a debug binary
build-dev:
    {{blood}} build --dev -o {{bin}}

# Compile, then run with ARGS, e.g. `just run draw 3`
run *ARGS: build
    {{bin}} {{ARGS}}

# Show the connected deck and its firmware
info: (run "info")

# Set brightness, 0 to 100
brightness PERCENT: (run "brightness" PERCENT)

# Draw the drop picture on KEY, 0 to 14
draw KEY: (run "draw" KEY)

# Draw every key, then light each one while it is pressed
watch SECONDS="30": (run "watch" SECONDS)

# Run tests, e.g. `just test -k brightness`
test *ARGS:
    {{blood}} test {{ARGS}}

# Type-check everything
check:
    {{blood}} check

# Lint
lint:
    {{blood}} lint

# Everything that should pass before a commit
ci: check lint test build

# Remove the built binary
clean:
    rm -f {{bin}} {{window_bin}}
