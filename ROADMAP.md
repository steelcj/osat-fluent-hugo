# osat-fluent-hugo — Roadmap

## Windows amd64 — validation required

The installer includes a Windows amd64 branch (`("Windows", "AMD64"): "windows-amd64"` in `ASSET_PLATFORMS`). The logic covers `.zip` extraction, `hugo.exe` naming, `%LOCALAPPDATA%` path resolution, `hugo.cmd` wrapper rendering, and `winreg`-based PATH registration. This has not yet been validated on real Windows hardware. Acceptance criteria:

- `python3 install-hugo.py` completes without error on Windows 10 or 11 (amd64)
- `hugo version` reports the expected version from a new Command Prompt
- Rerunning the installer reports "nothing to do"
- The wrapper at `%LOCALAPPDATA%\Programs\hugo.cmd` resolves correctly
- `%LOCALAPPDATA%\Programs` is present in the user PATH after install

## macOS — Gatekeeper validation required

macOS is supported via the `darwin-universal` asset. Quarantine by Gatekeeper is not expected when downloading via `urllib.request` (quarantine is normally applied by browsers and download managers, not Python's HTTP stack), but this should be confirmed on real hardware. Acceptance criteria:

- `python3 install-hugo.py` completes without error on macOS (Intel and Apple Silicon)
- No quarantine extended attribute is applied to the installed binary
- `~/.local/bin` is on `PATH` in the user's preferred shell profile (zsh default on modern macOS)

## Windows arm64 — not yet planned

Hugo publishes a `windows-arm64` asset. Windows arm64 hardware is not currently available for testing. This will be added to `ASSET_PLATFORMS` when hardware is available. No speculative addition has been made.

## macOS PATH advisory

On macOS, `~/.local/bin` is not added to `PATH` automatically by the system the way it is on modern Linux distributions. The post-install note covers this, but a follow-up task is to confirm the exact shell profile file (`~/.zprofile`, `~/.zshrc`, or `~/.profile`) that should be advised for the most common macOS configurations.
