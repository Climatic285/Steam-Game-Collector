"""Kiadási csomag: dist/SteamGameCollector-vX.Y.Z.zip és .sha256"""
import hashlib, zipfile
from pathlib import Path
import sys

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "app"))
from version import VERSION

out = root / "dist" / f"SteamGameCollector-v{VERSION}.zip"
out.parent.mkdir(exist_ok=True)
files = [*root.glob("app/*.py"), *root.glob("app/lang/*.json"), *root.glob("README_*.txt"),
         *(root / n for n in ("start.bat", "app/requirements.txt", "app/update_config.json"))]
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in files:
        z.write(f, f.relative_to(root).as_posix())
Path(f"{out}.sha256").write_text(f"{hashlib.sha256(out.read_bytes()).hexdigest()}  {out.name}\n")
print(out)
