# Security

Please don't open a public issue for a security problem.
[Report it privately](https://github.com/gcaton/blooddeck/security/advisories/new) instead. Only you and
the maintainers can see the report. You need a GitHub account.

Say what someone could do with the problem, how to make it happen, and which version and build (Flatpak or native)
you used. Leave out real passwords and tokens.

Fixes go into `main` and the next release. Older versions don't get separate fixes.

## What to expect from the app

Keys and plugins run programs with your full user rights, including from the Flatpak, which starts them
outside its sandbox. That is how the app works, so only use plugins and configs you trust.

These are examples of what is worth reporting:

- A config import that runs something before you confirm it, or that the preview doesn't show.
- A password or token that ends up in `config.json`, an exported deck or the plugin socket.
- Another user on the computer, or a device or server on the network, making the app run something or reading its credentials.
