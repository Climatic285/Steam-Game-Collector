"""Közös útvonalak; a régi helyen maradt gyorsítótárakat a data mappába költözteti."""
import os
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
FROZEN = getattr(sys, "frozen", False)
BUNDLE = Path(sys._MEIPASS).resolve() if FROZEN else None
ROOT = APP if APP == BUNDLE else APP.parent
if FROZEN:
    # A PyInstaller ideiglenes mappája a program bezárásakor megszűnik.
    DATA = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "SteamGameCollector" / "data"
else:
    DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)
if not FROZEN:
    for old in [*ROOT.glob("*_cache.json"), *APP.glob("*_cache.json")]:
        if not (DATA / old.name).exists():
            old.replace(DATA / old.name)
