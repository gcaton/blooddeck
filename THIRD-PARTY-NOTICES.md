# Credits and licences

blooddeck is free software under the [GNU GPL, version 3 or later](LICENSE.md).
It comes without warranty. The Flatpak includes this file and the licence texts in
`/app/share/licenses/io.github.gcaton.blooddeck/`.

For the source that matches a download, open the [release](https://github.com/gcaton/blooddeck/releases)
for that version and follow **Source code** and **Build instructions**. The source includes
the deck files below, the Flatpak manifest and the dependency versions.

## Stream Deck support

[OpenDeck](https://github.com/nekename/OpenDeck) (GPL-3.0-or-later) was a reference for
how the app behaves. Thanks to its authors and contributors.

The wire protocol in `src/deck/protocol.blood` and the model data in `src/deck/devices.blood`
are adapted from [elgato-streamdeck](https://github.com/OpenActionAPI/rust-elgato-streamdeck)
by TheJebForge, nekename and contributors. Both source files are available under the
[Mozilla Public License 2.0](LICENSES/MPL-2.0.txt). They are also distributed as part of
blooddeck under GPL-3.0-or-later in accordance with section 3.3 of the MPL.

The Rust driver credits Dean Camera's [python-elgato-streamdeck](https://github.com/abcminiuser/python-elgato-streamdeck)
([permission notice](LICENSES/python-elgato-streamdeck.txt)) and Ryan Kurte's
[rust-streamdeck](https://github.com/ryankurte/rust-streamdeck) (MPL-2.0).

blooddeck is independent of Elgato.

## Typefaces

[Sofia Sans and Sofia Sans Semi Condensed](https://github.com/lettersoup/Sofia-Sans)
are copyright 2019 The Sofia Sans Project Authors. The window uses subsets of the fonts
and the keys use outlines generated from them. Both are distributed under the SIL Open
Font License 1.1. See `packaging/fonts/OFL.txt` in the source or `OFL.txt` beside this
file in the Flatpak.

## Libraries in the Flatpak

- [Blood 0.0.26](https://github.com/anomalyco/blood/tree/v0.0.26) supplies the standard
  library and packages compiled into the app. Copyright 2026 Anomaly.
  See the [MIT licence](LICENSES/blood/LICENSE), [third-party notices](LICENSES/blood/THIRD-PARTY-NOTICES.md)
  and [Unicode licence](LICENSES/blood/UNICODE-LICENSE.txt). Blood's notices cover the full
  distribution, including packages blooddeck does not use.
- [wgpu-native v29.0.1.1](https://github.com/gfx-rs/wgpu-native/tree/v29.0.1.1) provides
  `libwgpu_native.so`. Copyright 2021 The gfx-rs developers. We use the
  [MIT licence](LICENSES/wgpu-native/LICENSE.MIT) option. See the
  [Rust dependency notices](LICENSES/wgpu-native/DEPENDENCIES.txt) and the
  [WebGPU header licence](LICENSES/wgpu-native/webgpu-headers.txt)
  (copyright 2019–2023 WebGPU-Native developers).
- The graphics library includes code from the [Rust 1.93.1 standard library](https://github.com/rust-lang/rust/tree/1.93.1/library).
  See the [MIT licence](LICENSES/wgpu-native/rust-MIT.txt) and
  [standard library notices](LICENSES/wgpu-native/COPYRIGHT-library.html).

## Data in plugins

[Weather data by Open-Meteo](https://open-meteo.com/) and
[location data by GeoNames](https://www.geonames.org/) via
[Open-Meteo's geocoding API](https://open-meteo.com/en/docs/geocoding-api) are provided
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
blooddeck rounds coordinates and readings, converts units and shows weather codes as
words and icons. The [free API](https://open-meteo.com/en/terms) is for non-commercial use.

The speed test uses [Cloudflare's speed test service](https://speed.cloudflare.com/).
The Bing wallpaper plugin downloads images on request or on a schedule and shows the
photo credit supplied by Bing in the key editor. The downloads are separate from the app.
