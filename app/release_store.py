"""Stable Windows launcher protocol. Keep API 1 compatible with the v4.2.2 EXE."""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import tempfile
import zipfile

REPO = "Climatic285/Steam-Game-Collector"
BASE = "4.2.2"
MAX_ZIP = 8 * 1024 * 1024
MAX_CONTENT = 32 * 1024 * 1024
REQUIRED = {
    "app/steam_game_collector.py", "app/version.py", "app/paths.py", "app/inventory.py",
    "app/ownership_tree.py", "app/sales.py", "app/updater.py", "app/release_store.py",
    "app/apply_update.py", "app/update_config.json", "app/requirements.txt", "start.bat",
    "app/lang/en.json", "app/lang/hu.json", "app/lang/ru.json",
    "README_hu.txt", "README_en.txt", "README_ru.txt",
}


def version_number(version):
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", version):
        raise ValueError("up_invalid")
    return tuple(map(int, version.split(".")))


def validate_archive(raw: bytes, version: str) -> dict[str, bytes]:
    """Only application files are accepted. Never extract paths supplied by ZipFile directly."""
    version_number(version)
    if len(raw) > MAX_ZIP:
        raise ValueError("up_invalid")
    files = {}
    seen = set()
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            if len(entries) > 400 or sum(f.file_size for f in entries) > MAX_CONTENT:
                raise ValueError("up_invalid")
            for f in entries:
                name = f.filename
                if (name.casefold() in seen or f.orig_filename != name or f.flag_bits & 1
                        or stat.S_ISLNK(f.external_attr >> 16)
                        or f.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                        or (name not in REQUIRED and not re.fullmatch(
                            r"app/(?:lang/[a-z]{2}(?:_[A-Z]{2})?\.json|sgc_[a-z0-9_]+\.py)", name))):
                    raise ValueError("up_invalid")
                seen.add(name.casefold())
                files[name] = archive.read(f)
        if not REQUIRED.issubset(files):
            raise ValueError("up_invalid")
        for name, body in files.items():
            if name.endswith(".py"):
                compile(body, name, "exec")
            elif name.endswith(".json") and not isinstance(json.loads(body), dict):
                raise ValueError("up_invalid")
        config = json.loads(files["app/update_config.json"])
        if f"{config.get('owner')}/{config.get('repo')}" != REPO:
            raise ValueError("up_invalid")
        declared = files["app/version.py"].decode("utf-8").splitlines()
        if declared != [f'VERSION = "{version}"', "LAUNCHER_API = 1"]:
            raise ValueError("up_invalid")
    except (zipfile.BadZipFile, RuntimeError, SyntaxError, UnicodeError, json.JSONDecodeError,
            EOFError, NotImplementedError) as error:
        raise ValueError("up_invalid") from error
    return files


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            handle.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def read_record(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def checked_record(record):
    if (not isinstance(record, dict) or not isinstance(record.get("digest"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", record["digest"])
            or version_number(record.get("version")) <= version_number(BASE)):
        raise ValueError("up_invalid")
    return record


def restart(*args):
    # A new one-file instance must have its own extraction folder.
    if not getattr(sys, "frozen", False):
        raise RuntimeError("Not a frozen app")
    return subprocess.Popen([sys.executable, *args],
                            env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})


class ReleaseStore:
    """The previous process stays alive until the candidate confirms its first window."""

    def __init__(self, root=None):
        self.root = root or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "SteamGameCollector" / "updates"
        self.state = self.root / "installed.json"
        self.pending = self.root / "pending.json"

    def active(self):
        return read_record(self.state).get("active")

    def _archive(self, record):
        return self.root / (checked_record(record)["digest"] + ".zip")

    def stage(self, file, version, digest):
        record = checked_record({"version": version, "digest": digest})
        current = self.active()
        if current and version_number(version) <= version_number(checked_record(current)["version"]):
            raise ValueError("up_current")
        data = file.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("up_hash")
        validate_archive(data, version)
        token = secrets.token_hex(16)
        atomic(self._archive(record), data)
        atomic(self.pending, json.dumps({"token": token, "candidate": record}).encode())
        return token

    def candidate(self, token):
        data = read_record(self.pending)
        if not token or data.get("token") != token:
            raise ValueError("up_invalid")
        return checked_record(data.get("candidate"))

    def unpack(self, record, directory):
        package = self._archive(record)
        if package.stat().st_size > MAX_ZIP:
            raise ValueError("up_invalid")
        data = package.read_bytes()
        if hashlib.sha256(data).hexdigest() != record["digest"]:
            raise ValueError("up_hash")
        files = validate_archive(data, record["version"])
        directory.mkdir()
        for name, content in files.items():
            if name.startswith("app/") or name.startswith("README_"):
                target = directory / name
                target.parent.mkdir(exist_ok=True, parents=True)
                target.write_bytes(content)
        return directory / "app"

    def confirm(self, token, record):
        if self.candidate(token) != record:
            raise ValueError("up_invalid")
        state = read_record(self.state)
        current = state.get("active")
        if current and version_number(record["version"]) <= version_number(checked_record(current)["version"]):
            raise ValueError("up_current")
        new = {"active": record, "previous": current, "confirmed": token}
        atomic(self.state, json.dumps(new).encode())
        try:
            self.cancel(token)
            old = state.get("previous")
            if old and old not in (record, current):
                self._archive(old).unlink(missing_ok=True)
        except (OSError, ValueError):
            pass  # The commit is durable even if removal of an old archive fails.

    def confirmed(self, token):
        return bool(token) and read_record(self.state).get("confirmed") == token

    def cancel(self, token):
        if read_record(self.pending).get("token") == token:
            self.pending.unlink(missing_ok=True)

    def rollback(self, failed):
        state = read_record(self.state)
        if state.get("active") != failed:
            return
        previous = state.get("previous")
        try:
            if previous == failed:
                previous = None
            if previous:
                checked_record(previous)
        except ValueError:
            previous = None
        atomic(self.state, json.dumps({"active": previous, "previous": None}).encode())
