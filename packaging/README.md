# Packaging

Run `just prereqs` and then `just flatpak` for a per-user install. The build first runs
`just prereqs --check` so a missing SDK extension is reported before downloading and compiling.
Start the app from the menu or with `flatpak run io.github.gcaton.blooddeck`. Reopening shows the
window of the running copy. After an update, choose **Quit** in the tray before starting the new build.
Use `just e2e-flatpak` to test the installed launcher and tray on a [private desktop](../README.md#tests).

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

The manifest here builds a local checkout. A successful `just flatpak` still leaves the following
[Flathub requirements](https://docs.flathub.org/docs/for-app-authors/requirements) to check.

### Authorship

Read the [generative AI policy](https://docs.flathub.org/docs/for-app-authors/requirements#generative-ai-policy)
before preparing any submission files. A human must write the Flathub manifest without AI assistance.
Check the provenance of any material reused from local packaging. Disclosure cannot make AI-assisted
manifest content eligible. A human must also handle the submission PR, its commit messages, description,
review comments and replies. Don't request AI reviews.

Audit the whole project, including code, documentation, assets and packaging. Disclose which parts
are known or reasonably believed to include AI-generated material and roughly how much. Reviewers
decide whether to accept it. Research or debugging alone is exempt when no generated material is used.

### Upstream release

- The ID maps to [gcaton/blooddeck](https://github.com/gcaton/blooddeck). Check the repository,
  issues, help and screenshot links while signed out. A private repository returns 404. The screenshots
  also need the published tag named in the metainfo.
- Publish a stable release with a tag and matching commit. Flathub looks for sustained development,
  real-world use and ongoing maintenance. A very new project is unlikely to qualify on a first tag alone.
- Keep the desktop entry, icon and [metainfo](https://docs.flathub.org/docs/for-app-authors/metainfo-guidelines)
  upstream. Check the [device instructions](../README.md#device-access-and-plugin-tools) on a clean host.
  Flatpak can't install udev rules directly. Check which plugins need host tools, accounts or a user's
  own [Discord app](../README.md#discord). Requiring host components or complicated setup for core
  features can prevent acceptance.

### Build and permissions

- `flatpak-builder --sandbox` rejects the local `..` source outside the manifest directory. Flathub
  needs public, pinned sources available before compilation. There is no build network for the local
  recipe's Blood package downloads.
- The app and its runtime dependencies must build from source. The local build downloads a precompiled
  wgpu-native library and a build-only Blood compiler. Test on both x86_64 and aarch64 with the latest
  Flathub runtime. The local build uses 25.08 and the compiler wrapper expects LLVM 20.
- Inspect the exported `share/licenses/io.github.gcaton.blooddeck` for each module. The local export
  has the app and font licences. Check the missing Blood and wgpu-native notices and the licences of
  bundled dependencies and [derived code](../README.md#licence).
- Minimise static permissions and use a portal wherever it covers the use case. The linter flags
  `org.freedesktop.Flatpak` because it allows arbitrary host commands. Review command keys, external
  plugins, host tools and the monitor setup that calls `pkexec` to write a host udev rule.
  Also review unrestricted device access, the X11 requirement,
  host icon and launcher directories, Discord sockets and network access. Test the affected features
  and document why each remaining permission is needed.

### Offline build checks

In a separate x86_64 test on Freedesktop 26.08, LLVM 22 and Rust Stable, the following worked with
the network disabled after fetching the sources. The local manifest still uses the build described above.

- The [wgpu-native v29.0.1.1 sources](https://github.com/gfx-rs/wgpu-native/tree/v29.0.1.1),
  including the WebGPU headers submodule and locked Cargo dependencies, built a working shared library.
  Its headers matched the release archive.
- The existing Blood 0.0.26 binary bootstrapped a fresh compiler from the same tag using
  [Blood's bootstrap workspace](https://github.com/anomalyco/blood/blob/v0.0.26/tools/stage-bootstrap-ws.sh).
  The new compiler built its standard library from source. Confirm the build-only seed is acceptable
  before submission.
- [Blood 0.0.26](https://github.com/anomalyco/blood/blob/v0.0.26/docs/guide/packages.md) accepted
  a local Git mirror containing `v0.0.26` via `BLOOD_PKG_OFFICIAL_REPO`. From an empty cache,
  `blood pkg fetch` followed by `blood --frozen pkg fetch --offline` verified all 14 locked packages.
  The frozen window build left `package.lock` unchanged.
- The window linked to the locally compiled library. It opened, closed to the tray, reopened on the
  same panel and quit on the 26.08 runtime. This checks launching on a private desktop. Device access,
  host integrations and aarch64 still need testing on release builds.

### Validation and submission

Run `desktop-file-validate packaging/*.desktop` and
`appstreamcli validate --strict --no-net packaging/*.metainfo.xml` for local checks. These skip
public reachability. Follow the [submission guide](https://docs.flathub.org/docs/for-app-authors/submission)
to build and run the release with `org.flatpak.Builder`. Run its
[linter](https://docs.flathub.org/docs/for-app-authors/linter) on the manifest, AppStream file and
exported repository. Verify the screenshots made it into the catalogue. The local build can succeed
even when all screenshot downloads fail.

Use the GitHub web interface and the submission template with `flathub/flathub`'s `new-pr` base.
Keep application sources and binaries out of that PR. Enable GitHub two-factor authentication
to accept the maintainer invitation.

## A new version

Change it in `package.blood`, `src/app/about.blood` and the metainfo file. Set the actual release
date, write release notes and update the screenshot URLs to the release tag. Refresh the
[window captures](https://docs.flathub.org/docs/for-app-authors/metainfo-guidelines/quality-guidelines#screenshots)
when the interface changes. `just e2e about` checks the versions, captions and local screenshot paths.

To try the [Flatpak workflow](../.github/workflows/flatpak.yml) before a release, choose
**Actions → Flatpak → Run workflow** on GitHub. Each runner builds the checked-out manifest,
installs its bundle and checks for the window program and wgpu-native. Download the two
`.flatpak` files from the run's **Artifacts**. Manual runs never publish a release.

To publish, push a new tag matching `v` and the version in `package.blood`, for example
`v0.1.0`. Once both builds pass, the workflow creates a GitHub release with generated notes,
`blooddeck-x86_64.flatpak`, `blooddeck-aarch64.flatpak` and `SHA256SUMS`. If the release already
exists, it attaches the files without replacing existing assets. The release job uses GitHub's
built-in token. Downloads require repository access while the repository is private.

See the [installation instructions](../README.md#flatpak). To check a single download, put
`SHA256SUMS` beside it and run `sha256sum --check --ignore-missing SHA256SUMS` in that folder.
