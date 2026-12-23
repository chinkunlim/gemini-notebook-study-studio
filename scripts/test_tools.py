#!/usr/bin/env python3
"""Download k6, OWASP ZAP and a Java runtime into the project's `.tools/` folder (TEMPLATE_FEEDBACK F10).

These three are not Python or npm packages, so uv and pnpm cannot install them, and core rule 8 forbids
global installs. Each download is pinned to an official GitHub release with its published SHA-256,
checked before use, and unpacked only after every archive member is confirmed to stay inside the
target folder (lesson of ISSUE-100). `.tools/` is ignored by git. Running `install` again skips what
is already installed.

Usage:
    uv run python scripts/test_tools.py install            # all: k6, zap, jre
    uv run python scripts/test_tools.py install k6
    uv run python scripts/test_tools.py status
    uv run python scripts/test_tools.py run k6 -- version
    uv run python scripts/test_tools.py run zap -- -cmd -quickurl http://127.0.0.1:8770 -quickout zap.html
"""

from __future__ import annotations

import hashlib
import logging
import os
import shutil
import subprocess
import sys
import tarfile
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = ROOT / ".tools"
ALLOWED_HOSTS = ("github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com")
CHUNK = 1024 * 1024


@dataclass(frozen=True)
class Tool:
    """One pinned download.

    Attributes:
        url: Official release asset URL.
        sha256: SHA-256 published with the release.
        kind: Archive type, `zip` or `tar.gz`.
        entry: Executable path relative to the tool's folder after unpacking.
    """

    url: str
    sha256: str
    kind: str
    entry: str


TOOLS: dict[str, Tool] = {
    "k6": Tool(
        "https://github.com/grafana/k6/releases/download/v2.4.0/k6-v2.4.0-macos-arm64.zip",
        "5715745adf4e5ebc92965b26b7785e54e685a370466448cb587b383330a24f20",
        "zip",
        "k6-v2.4.0-macos-arm64/k6",
    ),
    "zap": Tool(
        "https://github.com/zaproxy/zaproxy/releases/download/v2.17.1/ZAP_2.17.1_Crossplatform.zip",
        "128968bed4afebc7bc4d6170d34d31927f69e2b52913b164450c8567eef7100e",
        "zip",
        "ZAP_2.17.1/zap.sh",
    ),
    "jre": Tool(
        "https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/"
        "OpenJDK21U-jre_aarch64_mac_hotspot_21.0.13.1_2.tar.gz",
        "848feb1906c7de79de4f8391636042193fbd46eff86e26299506c4656f62c260",
        "tar.gz",
        "jdk-21.0.13.1+2-jre/Contents/Home/bin/java",
    ),
}


def verify_sha256(path: Path, expected: str) -> None:
    """Check a file's SHA-256; delete the file when it does not match.

    Args:
        path: File to check.
        expected: Lower-case hex SHA-256.

    Raises:
        ValueError: The checksum does not match (the file is removed).
    """
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        path.unlink(missing_ok=True)
        raise ValueError(f"checksum mismatch for {path.name}: got {digest.hexdigest()}")
    logger.info("checksum ok file=%s", path.name)


def _inside(dest: Path, name: str) -> bool:
    """Tell whether an archive path stays inside the target folder.

    Args:
        dest: Target folder.
        name: Member path from the archive.

    Returns:
        True when the resolved path is inside `dest`.
    """
    return (dest / name).resolve().is_relative_to(dest.resolve())


def _check_tar(members: list[tarfile.TarInfo], dest: Path) -> None:
    """Refuse tar members that would leave the folder or are not files, folders or inside links.

    Args:
        members: Archive members.
        dest: Target folder.

    Raises:
        ValueError: An unsafe member was found.
    """
    for member in members:
        if not _inside(dest, member.name):
            raise ValueError(f"unsafe path in archive: {member.name}")
        if member.issym() or member.islnk():
            target = str(Path(member.name).parent / member.linkname) if member.issym() else member.linkname
            if Path(member.linkname).is_absolute() or not _inside(dest, target):
                raise ValueError(f"link leaves the folder: {member.name} -> {member.linkname}")
        elif not (member.isfile() or member.isdir()):
            raise ValueError(f"unsupported member type: {member.name}")


def safe_extract(archive: Path, dest: Path, kind: str) -> None:
    """Unpack an archive after confirming every member stays inside `dest`.

    Args:
        archive: Archive file.
        dest: Target folder (created when missing).
        kind: `zip` or `tar.gz`.

    Raises:
        ValueError: An unsafe member was found; nothing is written.
    """
    dest.mkdir(parents=True, exist_ok=True)
    if kind == "zip":
        with zipfile.ZipFile(archive) as zf:
            bad = [n for n in zf.namelist() if Path(n).is_absolute() or not _inside(dest, n)]
            if bad:
                raise ValueError(f"unsafe path in archive: {bad[0]}")
            zf.extractall(dest)
        return
    with tarfile.open(archive, "r:gz") as tf:
        members = tf.getmembers()
        _check_tar(members, dest)
        tf.extractall(dest, members=members, filter="tar")


def download(url: str, target: Path, sha256: str) -> None:
    """Download a release asset with progress logs, then verify it.

    Args:
        url: Official https URL.
        target: Where to save the file.
        sha256: Expected SHA-256.

    Raises:
        ValueError: The URL or a redirect leaves the allowed hosts, or the checksum does not match.
    """
    with urllib.request.urlopen(url, timeout=60) as response:  # nosec B310 - fixed https URLs only
        host = urllib.parse.urlparse(response.geturl()).hostname or ""
        if not host.endswith(ALLOWED_HOSTS):
            raise ValueError(f"download redirected to an unexpected host: {host}")
        total = int(response.headers.get("Content-Length", 0))
        done, next_log = 0, 0.1
        with target.open("wb") as out:
            for block in iter(lambda: response.read(CHUNK), b""):
                out.write(block)
                done += len(block)
                if total and done / total >= next_log:
                    percent, mb, total_mb = done * 100 // total, done >> 20, total >> 20
                    logger.info("downloading %s %d%% (%d/%d MB)", target.name, percent, mb, total_mb)
                    next_log += 0.1
    verify_sha256(target, sha256)


def install(name: str) -> Path:
    """Install one tool into `.tools/<name>/` unless it is already there.

    Args:
        name: Key of `TOOLS`.

    Returns:
        Path of the tool's executable.
    """
    tool, folder = TOOLS[name], TOOLS_DIR / name
    entry = folder / tool.entry
    if entry.exists():
        logger.info("skip %s: already installed at %s", name, entry)
        return entry
    downloads = TOOLS_DIR / "downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    archive = downloads / tool.url.rsplit("/", 1)[-1]
    logger.info("install %s from %s", name, tool.url)
    download(tool.url, archive, tool.sha256)
    staging = TOOLS_DIR / f".{name}.staging"
    shutil.rmtree(staging, ignore_errors=True)
    safe_extract(archive, staging, tool.kind)
    shutil.rmtree(folder, ignore_errors=True)
    staging.rename(folder)
    entry.chmod(entry.stat().st_mode | 0o111)
    archive.unlink()
    logger.info("installed %s at %s", name, entry)
    return entry


def tool_env(name: str, base: dict[str, str]) -> dict[str, str]:
    """Environment for running a tool (ZAP gets the project's Java).

    Args:
        name: Key of `TOOLS`.
        base: Starting environment (usually `os.environ`).

    Returns:
        A new environment mapping.
    """
    env = dict(base)
    if name == "zap":
        java_home = str(TOOLS_DIR / "jre" / Path(TOOLS["jre"].entry).parents[1])
        env["JAVA_HOME"] = java_home
        env["PATH"] = f"{java_home}/bin{os.pathsep}{env.get('PATH', '')}"
    return env


def tool_args(name: str, extra: list[str]) -> list[str]:
    """Arguments for running a tool (ZAP keeps its home in `.tools/zap-home`, ISSUE-110).

    Args:
        name: Key of `TOOLS`.
        extra: Arguments the user passed after `--`.

    Returns:
        The arguments to pass to the tool.
    """
    if name == "zap" and "-dir" not in extra:  # never ~/Library/Application Support/ZAP
        return ["-dir", str(TOOLS_DIR / "zap-home"), *extra]
    return list(extra)


def status() -> int:
    """Print which tools are installed.

    Returns:
        0 when every tool is installed, 1 otherwise.
    """
    missing = 0
    for name, tool in TOOLS.items():
        entry = TOOLS_DIR / name / tool.entry
        print(f"{name:4} {'installed' if entry.exists() else 'missing  '} {entry.relative_to(ROOT)}")
        missing += not entry.exists()
    return 1 if missing else 0


def main(argv: list[str]) -> int:
    """Command-line entry point.

    Args:
        argv: Arguments after the script name.

    Returns:
        Process exit code.
    """
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if not argv or argv[0] not in {"install", "status", "run"}:
        print(__doc__)
        return 2
    if argv[0] == "status":
        return status()
    if argv[0] == "install":
        for name in argv[1:] or list(TOOLS):
            install(name)
        return status()
    name, extra = argv[1], [a for a in argv[2:] if a != "--"]
    if name == "zap":
        install("jre")
    command = [str(install(name)), *tool_args(name, extra)]
    return subprocess.call(command, env=tool_env(name, dict(os.environ)))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
