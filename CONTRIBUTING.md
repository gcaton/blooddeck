# Contributing

Bug reports, deck reports, ideas and pull requests are all welcome.

## Reporting something

[Open an issue](https://github.com/gcaton/blooddeck/issues/new/choose) and pick the form that fits.
Check the [existing issues](https://github.com/gcaton/blooddeck/issues?q=is%3Aissue) and
[known limits](README.md#limits) first.

**Only the MK.2 has been tried on real hardware**, so a report from any [other deck](README.md#decks)
helps, even if everything worked.

For a security problem, [report it privately](SECURITY.md) instead.

Issues are public. `config.json` can hold commands, macro text, addresses and folder names, so paste only the
part that matters and read it through first. Never post `discord.json`, `discord-token.json` or other
files with passwords or tokens.

## Changing the code

For a new plugin, a new deck protocol or a change to how something works, open an issue first so we can agree on
it before you put in the time. Small fixes can go straight to a pull request.

1. Fork the repository and make a branch.
2. Set up the [native build](README.md#native-build). `just` lists every command.
3. Make the change, with tests. Unit tests sit beside the code as `NAME_tests.blood`, and end-to-end
   tests are in [`tests/e2e/`](tests/e2e/).
4. Run `just test` as you go, then everything under [Tests](README.md#tests) before you open the pull request.
   GitHub checks, lints, runs the unit tests and builds each pull request, but doesn't run `just e2e`, so say if you did.

`just e2e` uses a pretend deck and leaves yours alone. `just window` and the deck commands use your real one.

These help you find your way around:

- [Layout](README.md#layout) says what is in each folder, and how to add a deck model.
- [Writing a plugin](docs/writing-plugins.md) covers your own plugins and [adding one to the app](docs/writing-plugins.md#adding-one-to-the-app).
- [AGENTS.md](AGENTS.md) explains how the parts fit together. It is written for coding agents, but
  [that section](AGENTS.md#how-it-fits-together) is useful to anyone.

## Pull requests

- Keep each one to a single change.
- Pull requests are squashed into one commit, so give yours a
  [conventional](https://www.conventionalcommits.org/) title, such as `fix: keep the timer running on unplug`.
- Say what changed, why, and how you tested it. Name the deck if you used a real one, and add a screenshot if
  the window or keys look different.
- Update `README.md` and `docs/writing-plugins.md` when what they describe changes.
- Add the source and licence of any code, data, fonts or artwork you bring in to
  [Credits and licences](THIRD-PARTY-NOTICES.md).

Contributions are distributed under the project's [licence](README.md#licence), GPL-3.0-or-later. `protocol.blood` and
`devices.blood` in `src/deck/` stay under MPL-2.0.
