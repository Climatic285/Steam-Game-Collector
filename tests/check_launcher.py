"""Offline end-to-end check of the actual one-file launcher in an isolated profile."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from release_store import BASE, ReleaseStore
from version import VERSION

# These temporary copies open the real GUI in offline test mode. They never
# contact Steam or publish a release and are kept outside the dist folder.
TEST_MAIN = '''
def main(on_ready=None):
    if VERSION == "4.2.4":
        raise RuntimeError("Simulated startup failure")
    app = App(offline_test=True)
    app.cfg["language"] = "hu"
    app.games = [Game(111, "Example DLC", "", kind="dlc", free_dlc=True)]
    app.build()
    app.update_idletasks()
    assert app.tree.set("111", "original") == "-"
    assert "v4.2.2" in app.t("up_launcher")
    assert (ROOT / "README_en.txt").is_file()
    assert (BUNDLE / "collector.ico").is_file()
    assert app.updater.slug == "Climatic285/Steam-Game-Collector"
    assert (DATA / "untouched.txt").read_text() == "saved"
    on_ready()
    (DATA / "started.txt").write_text(VERSION)
    app.destroy()
'''


def package(source, target, version):
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as out:
        for name in src.namelist():
            content = src.read(name)
            if name == "app/version.py":
                content = f'VERSION = "{version}"\nLAUNCHER_API = 1\n'.encode()
            elif name == "app/steam_game_collector.py":
                content = content.split(b"def main(on_ready=")[0] + TEST_MAIN.encode("utf-8")
            out.writestr(name, content)
    return hashlib.sha256(target.read_bytes()).hexdigest()


def verify(exe, source, temp):
    env = dict(os.environ, APPDATA=str(temp), LOCALAPPDATA=str(temp),
               PYINSTALLER_RESET_ENVIRONMENT="1")
    store = ReleaseStore(temp / "SteamGameCollector" / "updates")
    data = store.root.parent / "data"
    data.mkdir(parents=True)
    (data / "untouched.txt").write_text("saved")
    marker = data / "started.txt"
    original = hashlib.sha256(exe.read_bytes()).hexdigest()

    def run(*args):
        # A restarted Windows process holds its working directory until exit.
        return subprocess.run([str(exe), *args], env=env, cwd=exe.parent, timeout=90).returncode

    candidate = temp / "candidate.zip"
    for version in ("4.2.3", "4.2.4", "4.2.5"):
        digest = package(source, candidate, version)
        token = store.stage(candidate, version, digest)
        status = run("--activate", token)
        if version == "4.2.4":
            assert status != 0 and not store.confirmed(token)
            assert store.active()["version"] == "4.2.3"
            print("Startup failure kept the previous version.", flush=True)
        else:
            assert status == 0 and store.confirmed(token), f"Launch error {status} for {version}"
            assert marker.read_text() == version
            print("Activation confirmed:", version, flush=True)
        marker.unlink(missing_ok=True)
        assert run() == 0
        assert marker.read_text() == store.active()["version"]
    marker.unlink()
    store._archive(store.active()).write_bytes(b"damaged")
    assert run() == 0
    for _ in range(300):
        if marker.is_file() and marker.read_text() == "4.2.3":
            break
        time.sleep(0.1)
    assert marker.read_text() == "4.2.3" == store.active()["version"]
    assert original == hashlib.sha256(exe.read_bytes()).hexdigest()
    assert (data / "untouched.txt").read_text() == "saved"
    print("Corrupted active package rolled back. Launcher and saved data unchanged.")


if __name__ == "__main__":
    exe = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "dist" / f"SteamGameCollector-v{BASE}.exe"
    source = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ROOT / "dist" / f"SteamGameCollector-v{VERSION}.zip"
    with tempfile.TemporaryDirectory() as folder:
        verify(exe, source, Path(folder))
