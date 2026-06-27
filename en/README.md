# osat-fluent-hugo

Version: 0.1.1
Status: Draft
Style Guide: style-guide--technical-documentation-for-technologists-v0.2.0
Pattern: osat-fluent--archetype-5--self-contained-binary-v0-1-0

## Description

An OSAT Fluent installer for [Hugo](https://gohugo.io/), the static site generator. Installs Hugo for the current user without elevation, verifies every download against the published SHA-256 checksum, and places a rendered wrapper on PATH so the installed version runs from anywhere. Follows the OSAT Fluent Archetype 5 pattern for self-contained binaries distributed via GitHub Releases.

## Requirements

- Python 3.8 or later (standard library only; no packages to install)
- Linux (amd64 or arm64), macOS (Intel or Apple Silicon), or Windows (amd64)
- Network access to `api.github.com` and `github.com` on first install

## Install

```bash
git clone https://github.com/steelcj/osat-fluent-hugo.git
cd osat-fluent-hugo
python3 install-hugo.py
```

On Linux and macOS, `~/.local/bin` is added to `PATH` automatically at next login on most distributions. If `hugo` is not found immediately, open a new terminal or run:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

On Windows, the installer will advise the `setx` command to register the wrapper directory on the user `PATH`.

## Upgrade

Rerun the installer at any time. It detects the latest stable release, does nothing if that version is already active, and otherwise installs it alongside existing versions and repoints the wrapper.

```bash
python3 install-hugo.py
```

## Rollback

Installed versions are kept side by side. To roll back, edit the version string in the wrapper file to a previously installed version, then rerun the installer to repoint it to the latest release when ready.

Linux / macOS wrapper: `~/.local/bin/hugo`
Windows wrapper: `%LOCALAPPDATA%\Programs\hugo.cmd`

## Layout

### Linux and macOS

```text
~/.local/bin/hugo                                  wrapper
~/.local/share/hugo-tool/<version>/hugo            versioned binary
~/.config/hugo-tool/env                            env file (optional, user-created)
```

### Windows

```text
%LOCALAPPDATA%\Programs\hugo.cmd                   wrapper
%LOCALAPPDATA%\hugo-tool\<version>\hugo.exe        versioned binary
%APPDATA%\hugo-tool\env.cmd                        env file (optional, user-created)
```

Installed version directories are excluded from git by `.gitignore`, which the installer maintains.

## See also

- [Hugo documentation](https://gohugo.io/documentation/)
- [OSAT Fluent governance repository](https://github.com/steelcj/osat-fluent)
- [Archetype 5 pattern document](https://github.com/steelcj/osat-fluent/blob/main/en/docs/osat-fluent--archetype-5--self-contained-binary-v0-1-0.md)

## License

This software, *osat-fluent-hugo*, by **Christopher Steel**, with AI assistance from **Claude Sonnet 4.6 (Anthropic)**, is licensed under the [GNU General Public License v3.0 or later (GPL-3.0-or-later)](https://www.gnu.org/licenses/gpl-3.0.html).

## Changelog

| Version | Status | Notes |
|---------|--------|-------|
| 0.1.1 | Draft | Hardened wrapper path check against non-text files at install location |
| 0.1.0 | Draft | Initial release, OSAT Fluent Archetype 5 convention |
