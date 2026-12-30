# Packaging

`just flatpak` builds the Flatpak and installs it for you alone. It needs `flatpak-builder`, and from
Flathub `org.freedesktop.Sdk//25.08` and `org.freedesktop.Sdk.Extension.llvm20//25.08`.

A Flatpak can't install udev rules, so its users have to copy `60-blooddeck.rules` themselves. It
keeps its config in `~/.var/app/io.github.gcaton.blooddeck/config/blooddeck`. Keys and your own
plugins start programs outside the sandbox.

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
