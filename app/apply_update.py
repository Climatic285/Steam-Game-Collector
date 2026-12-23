"""Különálló telepítő (csak standard könyvtár). Hiba vagy megszakadás esetén visszaállít."""
import json, os, py_compile, shutil, subprocess, sys, time, zipfile
from pathlib import Path

KEEP = {"app/update_config.json", "README_hu.txt"}


def recover(app: Path):
    backup = app / "_backup"
    marker = backup / "files.json"
    if marker.exists():
        for name, existed in json.loads(marker.read_text("utf-8")).items():
            if existed:
                shutil.copy2(backup / name, app / name)
            else:
                (app / name).unlink(missing_ok=True)
    shutil.rmtree(backup, ignore_errors=True)


def install(package: Path, app: Path):
    recover(app)
    backup = app / "_backup"
    with zipfile.ZipFile(package) as z:
        names = [n for n in z.namelist() if not n.endswith("/") and n not in KEEP
                 and not n.endswith("_cache.json")]
        if "app/steam_game_collector.py" not in names or any(
                not (app / n).resolve().is_relative_to(app.resolve()) for n in names):
            raise ValueError("hibas csomag")
        state = {}
        for n in names:
            state[n] = (app / n).exists()
            if state[n]:
                (backup / n).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(app / n, backup / n)
        backup.mkdir(exist_ok=True)
        (backup / "files.tmp").write_text(json.dumps(state), "utf-8")
        os.replace(backup / "files.tmp", backup / "files.json")   # innentől visszaállítható
        try:
            for n in names:
                target = app / n
                target.parent.mkdir(parents=True, exist_ok=True)
                temp = target.with_name(target.name + ".new")
                temp.write_bytes(z.read(n))
                os.replace(temp, target)
            for n in names:
                if n.endswith(".py"):
                    py_compile.compile(str(app / n), doraise=True)
            if "app/requirements.txt" in names:
                subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(app / "app" / "requirements.txt")], check=True)
        except BaseException:
            recover(app)
            raise
    (backup / "files.json").unlink()
    shutil.rmtree(backup, ignore_errors=True)


if __name__ == "__main__":
    if sys.argv[1] == "--recover":
        recover(Path(__file__).resolve().parent.parent)
    else:
        package, app = Path(sys.argv[1]), Path(sys.argv[2])
        time.sleep(3)            # a program bezárulásának megvárása
        try:
            install(package, app)
        except Exception as exc:
            (app / "data").mkdir(exist_ok=True)
            (app / "data" / "update_error.txt").write_text(str(exc), "utf-8")
        subprocess.Popen([sys.executable, "-X", "utf8", str(app / "app" / "steam_game_collector.py")], cwd=app)
