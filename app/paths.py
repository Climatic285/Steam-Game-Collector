"""Közös útvonalak; a régi helyen maradt gyorsítótárakat a data mappába költözteti."""
from pathlib import Path

APP = Path(__file__).resolve().parent
ROOT = APP.parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
for old in [*ROOT.glob("*_cache.json"), *APP.glob("*_cache.json")]:
    if not (DATA / old.name).exists():
        old.replace(DATA / old.name)
