# Packaging

Run `just prereqs` and then `just flatpak` for a per-user install. The build first runs
`just prereqs --check` so a missing SDK extension is reported before downloading and compiling.
Start the app from the menu or with `flatpak run io.github.gcaton.blooddeck`.

The Flatpak keeps its config in `~/.var/app/io.github.gcaton.blooddeck/config/blooddeck`.
Keys and your own plugins start programs outside the sandbox.

## Prerequisites

Use `just prereqs --help` for options. Add `--check` to check without installing. It exits with
status 1 if anything selected is missing. Run as your usual user. System packages, files under
`/usr/local` and udev rules use `sudo`. On systems without DNF or APT, install the listed host
packages yourself and run the command again.

- **Flatpak** is the default. The checker reads the manifest with `flatpak-builder`. It accepts
  system and user installs of `org.freedesktop.Platform`, `org.freedesktop.Sdk` and
  `org.freedesktop.Sdk.Extension.llvm20` on branch `25.08`. If any are missing, it adds
  [Flathub](https://docs.flatpak.org/en/latest/using-flatpak.html#add-a-remote) for your user if
  needed and installs just the missing ones.
- **Native** (`just prereqs native`) uses the same archives and SHA-256 checksums as the Flatpak,
  in `blood.json` and `wgpu-native.json`, for x86_64 and aarch64. It honours `BLOOD` and
  `BLOOD_CC`. A new compiler goes under `~/.blood` and wgpu-native under `/usr/local`.
  It checks for Vulkan driver files and offers Mesa if none are found. Use your card's own
  driver if it needs one.
- **Plugin tools** (`--plugins`) run on the host, even with the Flatpak. This checks commands
  and Python's HTTPS support for Hue and WebSocket module for OBS and Home Assistant. It leaves service setup, accounts and hardware-specific tools
  such as `nvidia-smi` to you. `just prereqs all` covers both builds and plugin tools.
- **Device rules** (`--udev`) are a separate choice, including with `all`. A Flatpak can't install
  these itself. The bundled file gives the active local user access to Elgato decks, virtual input
  and display I²C. Skip this if your rules already cover them. The installer leaves a different
  `/etc/udev/rules.d/60-blooddeck.rules` alone. Reconnect the deck or reboot after installation.

## Launcher

The scalable launcher artwork in `io.github.gcaton.blooddeck.svg` also ships in
`src/desktop/logo.blood` for unpackaged builds and tray pixmaps. Update both together.
The unit tests compare the two. Native builds can use `just install-desktop` after building the
window. The launcher uses the Wayland app ID as its filename and the X11 class in `StartupWMClass`.

## Before sending it to Flathub

- The repository has to be public, with a `v0.1.0` tag. The links and the screenshot in the metainfo
  file point there.
- In the manifest, replace the `dir` source with that repository, tag and commit.
- Flathub builds have no network, but Blood fetches its packages with git and ignores redirects to a
  local copy. Either Blood gets an offline source, or a cache made by `blood pkg fetch` goes in as an
  archive. Then drop `--share=network` from `build-args`.
- Flathub prefers source builds. wgpu-native and the Blood compiler are downloaded as binaries here.
- Expect questions about `--talk-name=org.freedesktop.Flatpak`, which lets the app start anything, and
  `--device=all`. The manifest says what each is for.
- Set `BUILT_IN` in `src/plugins/discord.blood`, or say that Discord needs an app of the user's own.

## A new version

Change it in `package.blood`, `src/app/about.blood` and the metainfo file; `just e2e about` compares them.
