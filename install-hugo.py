#!/usr/bin/env python3
"""install-hugo.py — detect the latest stable Hugo release, install it for the
current user if not already present, and render the wrapper template so the
pinned version runs from anywhere.

Layout (Linux / macOS):
    binary   ~/.local/share/hugo-tool/<version>/hugo
    wrapper  ~/.local/bin/hugo  (rendered from scripts/nix/hugo)

Layout (Windows):
    binary   %LOCALAPPDATA%\\hugo-tool\\<version>\\hugo.exe
    wrapper  %LOCALAPPDATA%\\Programs\\hugo.cmd  (rendered from scripts/windows/hugo.cmd)

Supported: Linux amd64/arm64, macOS (universal binary), Windows amd64.
Other platforms fail with an explicit message.

Requires only the Python standard library (Python 3.8+).

Usage: python3 install-hugo.py
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import zipfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import NamedTuple

API_URL = "https://api.github.com/repos/gohugoio/hugo/releases/latest"
RELEASE_BASE = "https://github.com/gohugoio/hugo/releases/download"
USER_AGENT = "hugo-tool-installer"
TOOL_NAME = "hugo-tool"
BINARY_NAME = "hugo"

REPO_DIR = Path(__file__).resolve().parent
GITIGNORE_PATH = REPO_DIR / ".gitignore"
GITIGNORE_LINES = ["[0-9]*.[0-9]*.[0-9]*/"]

# (platform.system(), platform.machine()) -> Hugo release asset platform segment
ASSET_PLATFORMS = {
    ("Linux", "x86_64"): "linux-amd64",
    ("Linux", "aarch64"): "linux-arm64",
    ("Darwin", "x86_64"): "darwin-universal",
    ("Darwin", "arm64"): "darwin-universal",
    ("Windows", "AMD64"): "windows-amd64",
}


class Paths(NamedTuple):
    bin_dir: Path       # directory on PATH where the wrapper lives
    tool_dir: Path      # root of versioned binary store
    wrapper: Path       # full path to the rendered wrapper
    template: Path      # wrapper template in the repo
    is_windows: bool


def platform_paths() -> Paths:
    system = platform.system()
    if system == "Windows":
        local = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        bin_dir = local / "Programs"
        tool_dir = local / TOOL_NAME
        wrapper = bin_dir / f"{BINARY_NAME}.cmd"
        template = REPO_DIR / "scripts" / "windows" / f"{BINARY_NAME}.cmd"
        return Paths(bin_dir, tool_dir, wrapper, template, is_windows=True)
    else:
        xdg_bin = Path(os.environ.get("XDG_BIN_HOME", Path.home() / ".local" / "bin"))
        xdg_data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        bin_dir = xdg_bin
        tool_dir = xdg_data / TOOL_NAME
        wrapper = bin_dir / BINARY_NAME
        template = REPO_DIR / "scripts" / "nix" / BINARY_NAME
        return Paths(bin_dir, tool_dir, wrapper, template, is_windows=False)


def log(message: str) -> None:
    print(f"[hugo-install] {message}")


def fail(message: str) -> None:
    print(f"[hugo-install] ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def detect_asset_platform() -> str:
    key = (platform.system(), platform.machine())
    asset_platform = ASSET_PLATFORMS.get(key)
    if asset_platform is None:
        fail(
            f"platform {key[0]}/{key[1]} is not supported; "
            f"supported platforms are: {', '.join(f'{s}/{m}' for s, m in ASSET_PLATFORMS)}"
        )
    return asset_platform


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read()
    except (urllib.error.URLError, OSError) as error:
        fail(f"download failed for {url}: {error}")
    raise AssertionError("unreachable")


def latest_version() -> str:
    log("querying GitHub for the latest stable release")
    try:
        release = json.loads(fetch(API_URL))
    except json.JSONDecodeError as error:
        fail(f"could not parse the GitHub API response: {error}")
    tag = release.get("tag_name", "")
    if not tag.startswith("v") or len(tag) < 2:
        fail(f"unexpected tag_name in API response: {tag!r}")
    return tag[1:]


def expected_checksum(checksums_text: str, asset_name: str) -> str:
    for line in checksums_text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == asset_name:
            return parts[0]
    fail(f"{asset_name} is not listed in the published checksums file")
    raise AssertionError("unreachable")


def binary_ok(binary_path: Path, version: str) -> bool:
    if not binary_path.is_file():
        return False
    if platform.system() != "Windows" and not os.access(binary_path, os.X_OK):
        return False
    try:
        result = subprocess.run(
            [str(binary_path), "version"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except OSError:
        return False
    return result.returncode == 0 and f"v{version}" in result.stdout


def render_wrapper(paths: Paths, version: str) -> str:
    if not paths.template.is_file():
        fail(f"wrapper template not found at {paths.template}")
    template = paths.template.read_text(encoding="utf-8")
    if "__HUGO_VERSION__" not in template:
        fail(f"{paths.template} does not contain the __HUGO_VERSION__ placeholder")
    return template.replace("__HUGO_VERSION__", version)


def ensure_gitignore() -> None:
    existing = ""
    if GITIGNORE_PATH.is_file():
        existing = GITIGNORE_PATH.read_text(encoding="utf-8")
    existing_lines = existing.splitlines()
    missing = [line for line in GITIGNORE_LINES if line not in existing_lines]
    if not missing:
        return
    log(f"adding {len(missing)} entr{'y' if len(missing) == 1 else 'ies'} to {GITIGNORE_PATH}")
    with GITIGNORE_PATH.open("a", encoding="utf-8") as handle:
        if existing and not existing.endswith("\n"):
            handle.write("\n")
        for line in missing:
            handle.write(line + "\n")


def install_binary(version: str, asset_platform: str, binary_path: Path, is_windows: bool) -> None:
    is_win_asset = is_windows
    ext = "zip" if is_win_asset else "tar.gz"
    binary_filename = "hugo.exe" if is_win_asset else "hugo"
    asset_name = f"hugo_{version}_{asset_platform}.{ext}"
    checksums_name = f"hugo_{version}_checksums.txt"
    base = f"{RELEASE_BASE}/v{version}"

    log(f"downloading {base}/{asset_name}")
    asset_bytes = fetch(f"{base}/{asset_name}")

    log("downloading published checksums")
    checksums_text = fetch(f"{base}/{checksums_name}").decode("utf-8")

    log("verifying SHA-256 checksum")
    expected = expected_checksum(checksums_text, asset_name)
    actual = hashlib.sha256(asset_bytes).hexdigest()
    if actual != expected:
        fail("checksum verification failed; do not install this artefact")

    log("extracting hugo binary")
    with tempfile.TemporaryDirectory() as workdir_name:
        workdir = Path(workdir_name)
        archive_path = workdir / asset_name
        archive_path.write_bytes(asset_bytes)

        if is_win_asset:
            with zipfile.ZipFile(archive_path) as archive:
                names = archive.namelist()
                if binary_filename not in names:
                    fail(f"the archive does not contain a member named '{binary_filename}'")
                archive.extract(binary_filename, path=workdir)
        else:
            with tarfile.open(archive_path, "r:gz") as archive:
                try:
                    member = archive.getmember(binary_filename)
                except KeyError:
                    fail(f"the archive does not contain a member named '{binary_filename}'")
                archive.extract(member, path=workdir, filter="data")

        log(f"installing binary to {binary_path}")
        binary_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(workdir / binary_filename, binary_path)

        if not is_windows:
            binary_path.chmod(stat.S_IRWXU)

    if not binary_ok(binary_path, version):
        fail(f"installed binary does not report v{version}")


def install_wrapper(paths: Paths, wrapper_content: str, version: str) -> None:
    log(f"writing wrapper {paths.wrapper}")
    paths.bin_dir.mkdir(parents=True, exist_ok=True)
    paths.wrapper.write_text(wrapper_content, encoding="utf-8")
    if not paths.is_windows:
        paths.wrapper.chmod(stat.S_IRWXU)
    if not binary_ok(paths.wrapper, version):
        fail(f"wrapper does not resolve hugo v{version}")


def post_install_notes(paths: Paths) -> None:
    path_dirs = os.environ.get("PATH", "").split(os.pathsep)
    if str(paths.bin_dir) not in path_dirs:
        if paths.is_windows:
            log(
                f"NOTE: {paths.bin_dir} is not in the current PATH; "
                f"add it with: setx PATH \"%PATH%;{paths.bin_dir}\""
            )
        else:
            log(
                f"NOTE: {paths.bin_dir} is not in the current PATH; "
                f"on modern Linux distributions ~/.local/bin is added automatically "
                f"at next login, or run: export PATH=\"{paths.bin_dir}:$PATH\""
            )
    resolved = shutil.which(BINARY_NAME)
    if resolved and Path(resolved) != paths.wrapper:
        log(
            f"WARNING: the shell currently resolves {BINARY_NAME} to {resolved}; remove the "
            f"competing installation or adjust PATH so {paths.wrapper} takes precedence"
        )


def wrapper_matches(wrapper_path: Path, expected_content: str) -> bool:
    if not wrapper_path.is_file():
        return False
    try:
        return wrapper_path.read_text(encoding="utf-8") == expected_content
    except (UnicodeDecodeError, OSError):
        return False


def main() -> None:
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        fail("this script installs to the invoking user's home directory; do not run with sudo")

    if platform.system() == "Windows":
        try:
            import ctypes
            if ctypes.windll.shell32.IsUserAnAdmin():
                log("WARNING: running from an elevated shell; install targets user paths, not system paths")
        except Exception:
            pass

    paths = platform_paths()

    if paths.wrapper.exists() and not paths.wrapper.is_file():
        fail(f"{paths.wrapper} exists but is not a regular file; inspect and remove it, then rerun")

    if paths.wrapper.is_file():
        try:
            paths.wrapper.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            log(
                f"WARNING: {paths.wrapper} exists but is not a text file "
                f"(likely a binary installed by another method); "
                f"move or remove it before continuing, e.g.: "
                f"mv {paths.wrapper} {paths.wrapper}.bak"
            )
            fail("wrapper path is occupied by a non-text file; see warning above")

    asset_platform = detect_asset_platform()
    version = latest_version()
    log(f"latest stable version is v{version}")

    binary_filename = "hugo.exe" if paths.is_windows else "hugo"
    binary_path = paths.tool_dir / version / binary_filename
    wrapper_content = render_wrapper(paths, version)

    ensure_gitignore()

    binary_current = binary_ok(binary_path, version)
    wrapper_current = wrapper_matches(paths.wrapper, wrapper_content)

    if binary_current and wrapper_current:
        log(f"hugo v{version} is already installed and active; nothing to do")
        return

    if binary_current:
        log(f"hugo v{version} already present at {binary_path}; updating wrapper only")
    else:
        install_binary(version, asset_platform, binary_path, paths.is_windows)

    install_wrapper(paths, wrapper_content, version)

    result = subprocess.run(
        [str(paths.wrapper), "version"], capture_output=True, text=True, check=False
    )
    log(f"active: {result.stdout.strip()}")

    post_install_notes(paths)


if __name__ == "__main__":
    main()
