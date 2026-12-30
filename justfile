blood := env("BLOOD", home_directory() / ".blood/bin/blood")
bin := "./blooddeck"

# List recipes
default:
    @just --list

# Compile an optimised binary
build:
    {{blood}} build -o {{bin}}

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
    rm -f {{bin}}
