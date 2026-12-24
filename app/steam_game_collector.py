# -*- coding: utf-8 -*-
"""Steam Game Collector - az ingyenes Steam-játékok összevetése a saját könyvtáraddal."""
from __future__ import annotations

import csv
import json
import locale
import os
import queue
import re
import sys
import threading
import time
import tkinter as tk
import webbrowser
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from tkinter import filedialog, font, messagebox, ttk
from ownership_tree import OwnershipTree, OWNED_COLOR, MISSING_COLOR

try:
    import requests
    from bs4 import BeautifulSoup
    from openpyxl import Workbook
    from inventory import Inventory, InventoryTab, GAMES, parse_price
    from sales import SaleTab, active_sale, no_sale_text
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
except ImportError:
    sys.exit("Hiányzó csomag. Futtasd: py -m pip install -r requirements.txt")

SEARCH_URL = "https://store.steampowered.com/search/results/"
API_URL = "https://api.steampowered.com"
from paths import APP as BASE_DIR, BUNDLE, DATA, FROZEN, ROOT


def desktop_dir() -> Path:
    """Az asztal valódi helye (OneDrive-ra átirányítva is). Ha nem található: a program mappája."""
    folder = Path.home() / "Desktop"
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows"
                                r"\CurrentVersion\Explorer\User Shell Folders") as reg:
                folder = Path(os.path.expandvars(winreg.QueryValueEx(reg, "Desktop")[0]))
        except OSError:
            pass
    return folder if folder.is_dir() else (Path.home() if FROZEN else ROOT)


EXCEL_PATH = desktop_dir() / "Steam_jatekgyujtemeny.xlsx"
CONFIG_PATH = Path(os.environ.get("APPDATA") or Path.home()) / "SteamGameCollector" / "config.json"

PAGE_SIZE = 100
PROGRESS = None      # az ablak itt kapja meg az oldalakat, ahogy megérkeznek
INTERVAL = 0.7       # ennyi időnként indulhat új áruházi kérés (másodperc)
WORKERS = 3          # egyszerre futó kérések száma
CACHE_HOURS = 12     # ennyi ideig használjuk újra az ingyenes játékok listáját
CACHE_PATH = DATA / "katalogus_cache.json"
GAMES_CACHE = DATA / "jatekok_cache.json"
MAX_TRIES = 5
KEY_URL = "https://steamcommunity.com/dev/apikey"
SUPPORT_URL = "https://ko-fi.com/climatic285"

OWNED, MISSING, UNKNOWN = "Megvan", "Nincs meg", "Nem ellenőrizhető"
# Kiegészítő védelem: a kereső category1=998 (Játékok) szűrője mellett
NOT_FULL_GAME = re.compile(r"(\bdemo\)?$|\bsoundtrack\b|\bplaytest$|\bdedicated server$)", re.I)


class CollectorError(Exception):
    """Felhasználónak szóló, magyar nyelvű hiba."""


@dataclass
class Game:
    appid: int
    name: str
    release: date | str
    discounted: bool = False   # időszakos 100%-os akcióból származik
    kind: str = "free"   # free | paid | dlc
    price: str = ""
    original: str = ""
    free_dlc: bool = False

    @property
    def is_free(self):
        return (self.kind == "free" or self.discounted or
                (self.kind == "dlc" and (self.free_dlc or parse_price(self.price) == 0)))

    @property
    def original_display(self):
        # A helykitöltő csak megjelenítéshez kell, nem számít akciónak.
        return self.original or ("-" if self.kind == "dlc" and (self.is_free or not self.price) else "")


# ---------------------------------------------------------------- Beállítások (kulcs SOSEM kerül bele)

def load_config() -> dict:
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return cfg if isinstance(cfg, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(cfg: dict) -> None:
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except OSError:
        print("Figyelem: a beállításokat nem sikerült elmenteni.")


def purge_saved_key() -> None:
    """A korábbi verzió által elmentett API-kulcs törlése."""
    cfg = load_config()
    if cfg.pop("api_key", None) is not None:
        save_config(cfg)


# ---------------------------------------------------------------- Hálózat

_lock = threading.Lock()
_next_slot = 0.0


def throttle(penalty: float = 0) -> None:
    """Közös ütemező a szálaknak. 'penalty': 429 után mindenki ennyit vár."""
    global _next_slot
    with _lock:
        now = time.monotonic()
        if penalty:
            _next_slot = max(_next_slot, now + penalty)
            return
        slot = max(_next_slot, now)
        _next_slot = slot + INTERVAL
    time.sleep(slot - now)

def request_json(session: requests.Session, url: str, params: dict, what: str) -> dict:
    """GET kérés újrapróbálkozással. A hibaüzenetbe SOHA nem kerül URL (benne lehet a kulcs)."""
    reason = "ismeretlen hiba"
    for attempt in range(1, MAX_TRIES + 1):
        wait = 3 * 2 ** (attempt - 1)
        try:
            if url == SEARCH_URL:
                throttle()
            resp = session.get(url, params=params, timeout=30)
            if resp.status_code in (401, 403) and "key" in params:
                raise CollectorError("A Steam elutasította az API-kulcsot. "
                                     "Ellenőrizd a kulcsot, és add meg újra.")
            if resp.status_code == 429:
                reason, wait = "túl sok kérés (429)", 60 * attempt
                throttle(wait)
            elif resp.status_code != 200:
                reason = f"HTTP {resp.status_code}"
            else:
                data = resp.json()
                if isinstance(data, dict):
                    return data
                reason = "váratlan válasz"
        except requests.RequestException as exc:
            reason = f"hálózati hiba ({type(exc).__name__})"
        except ValueError:
            reason = "hibás (nem JSON) válasz"
        if attempt < MAX_TRIES:
            print(f"\n  {what}: {reason}. Újrapróbálom {wait} mp múlva ({attempt}/{MAX_TRIES})...")
            time.sleep(wait)
    raise CollectorError(f"{what} sikertelen: {reason}.")


# ---------------------------------------------------------------- Profil és könyvtár

def parse_profile(text: str) -> tuple[str, str]:
    """Visszaad: ('id', SteamID64) vagy ('vanity', profilnév)."""
    text = text.strip().strip('"')
    if re.fullmatch(r"7656119\d{10}", text):
        return "id", text
    m = re.fullmatch(r"(?:https?://)?(?:www\.)?steamcommunity\.com/(id|profiles)/([^/?#]+)/?(?:[?#/].*)?",
                     text, re.I)
    if m:
        kind, value = m.group(1).lower(), m.group(2)
        if kind == "id":
            return "vanity", value
        if re.fullmatch(r"7656119\d{10}", value):
            return "id", value
    raise CollectorError("Nem felismerhető profil. Adj meg profil-URL-t vagy 17 jegyű SteamID64-et.")


def resolve_steamid(session, key: str, profile: str) -> str:
    kind, value = parse_profile(profile)
    if kind == "id":
        return value
    data = request_json(session, f"{API_URL}/ISteamUser/ResolveVanityURL/v1/",
                        {"key": key, "vanityurl": value}, "Profilnév feloldása")
    result = data.get("response", {})
    if result.get("success") != 1 or "steamid" not in result:
        raise CollectorError(f"Nincs ilyen egyéni profilnév: {value}")
    return result["steamid"]


def get_owned(session, key: str, steamid: str) -> set[int]:
    params = {"key": key, "steamid": steamid, "format": "json",
              "include_appinfo": 1, "include_played_free_games": 1,
              "include_free_sub": 1, "skip_unvetted_apps": "false"}
    data = request_json(session, f"{API_URL}/IPlayerService/GetOwnedGames/v1/",
                        params, "Könyvtár lekérése")
    response = data.get("response")
    games = response.get("games") if isinstance(response, dict) else None
    if not isinstance(games, list) or not games:
        raise CollectorError(
            "A könyvtár nem kérhető le: a játékadatok valószínűleg privátak (vagy a fiók üres).\n"
            "Steam: Profil > Profil szerkesztése > Adatvédelmi beállítások > "
            "„Játékadatok”: Nyilvános.")
    try:
        ids = {int(g["appid"]) for g in games}
        if any(appid <= 0 for appid in ids) or int(response.get("game_count", len(games))) != len(ids):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise CollectorError("A Steam hiányos könyvtárat küldött. Próbáld újra később.") from None
    return ids


# ---------------------------------------------------------------- Áruházi keresés

def parse_release(text: str) -> date | str | None:
    """Dátum, üres/ismeretlen szöveg, vagy None, ha a játék még nem jelent meg."""
    text = " ".join(text.split())
    for fmt in ("%b %d, %Y", "%d %b, %Y", "%B %d, %Y", "%d %B, %Y"):
        try:
            day = datetime.strptime(text, fmt).date()
            return None if day > date.today() else day
        except ValueError:
            pass
    if re.search(r"coming soon|to be announced|^q[1-4] \d{4}$|^\d{4}$", text, re.I):
        return None
    return text


def parse_rows(html: str, discounted: bool, free: bool = True, dlc: bool = False) -> tuple[list[Game], int]:
    """A találati HTML feldolgozása. Visszaadja a játékokat és a nyers sorok számát."""
    rows = BeautifulSoup(html, "html.parser").select("a.search_result_row")
    games = []
    for row in rows:
        appid = str(row.get("data-ds-appid", ""))
        # csomagoknál / bundle-öknél nincs egyetlen AppID, ezeket kihagyjuk
        if not appid.isdigit() or "/app/" not in row.get("href", ""):
            continue
        price = row.select_one("[data-price-final]")
        if free and price is not None and price.get("data-price-final") != "0":
            continue
        title = row.select_one("span.title")
        name = title.get_text(strip=True) if title else ""
        released = row.select_one(".search_released")
        release = parse_release(released.get_text(strip=True) if released else "")
        if release is None or NOT_FULL_GAME.search(name):
            continue
        now = row.select_one(".discount_final_price")
        old = row.select_one(".discount_original_price")
        games.append(Game(int(appid), name, release, discounted and free,
                          "dlc" if dlc else "free" if free else "paid",
                          "" if free or not now else now.get_text(strip=True),
                          old.get_text(strip=True) if old else "",
                          dlc and (free or (price is not None and price.get("data-price-final") == "0"))))
    return games, len(rows)


def search_free(session, discounted: bool, found: dict[int, Game], max_pages: int | None,
                free: bool = True, dlc: bool = False) -> None:
    """Lapozva bejárja a keresőt, az eredményt a 'found' szótárba gyűjti (AppID szerint egyedi)."""
    label = "100%-os akciók" if discounted else "Ingyenes játékok"
    params = {"query": "", "maxprice": "free", "category1": 998, "infinite": 1,
              "count": PAGE_SIZE, "l": "english", "cc": "HU", "ndl": 1}
    if discounted:
        params["specials"] = 1
    if dlc:
        params["category1"], label = 21, "DLC"
    if not free:
        del params["maxprice"]
        label += " (akciós, fizetős)"

    def fetch(start: int) -> tuple[list[Game], int, int]:
        data = request_json(session, SEARCH_URL, {**params, "start": start},
                            f"{label}, {start + 1}. találattól")
        html, total = data.get("results_html"), data.get("total_count")
        if data.get("success") != 1 or not isinstance(html, str) or not isinstance(total, int):
            raise CollectorError("A Steam kereső váratlan formátumban válaszolt.")
        games, rows = parse_rows(html, discounted, free, dlc)
        if PROGRESS:
            PROGRESS(games)
        if rows == 0 and start < total:
            raise CollectorError("A lapozás idő előtt üres oldalt adott.")
        return games, rows, total

    def collect(games: list[Game]) -> None:
        for game in games:
            old = found.get(game.appid)
            game.discounted = game.discounted or bool(old and old.discounted)
            if old and game.kind == "dlc":
                game.original = game.original or old.original
                game.free_dlc = game.free_dlc or old.free_dlc
            found[game.appid] = game

    # az első oldalból derül ki a találatok száma és a tényleges oldalméret
    games, step, total = fetch(0)
    collect(games)
    starts = list(range(step, total, step)) if step else []
    if max_pages:
        starts = starts[:max_pages - 1]
    pool = ThreadPoolExecutor(max_workers=WORKERS)
    try:
        jobs = [pool.submit(fetch, start) for start in starts]
        for done, job in enumerate(as_completed(jobs), 2):
            collect(job.result()[0])
            print(f"\r{label}: {done}/{len(starts) + 1} oldal", end="", flush=True)
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
    print()


# ---------------------------------------------------------------- Gyorsítótár

def load_cache() -> dict[int, Game] | None:
    try:
        data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        if time.time() - data["time"] > CACHE_HOURS * 3600:
            return None
        games = {}
        for appid, name, release, is_date in data["games"]:
            games[appid] = Game(appid, name, date.fromisoformat(release) if is_date else release)
        return games or None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def save_cache(games: dict[int, Game]) -> None:
    rows = [[g.appid, g.name, str(g.release), isinstance(g.release, date)] for g in games.values()]
    try:
        CACHE_PATH.write_text(json.dumps({"time": time.time(), "games": rows}), encoding="utf-8")
    except OSError:
        pass   # a gyorsítótár nélkül is működik a program


KIND_NAMES = {"free": "Ingyenes", "paid": "Fizetős", "dlc": "DLC"}
KIND_COLORS = {"free": "#C6EFCE", "paid": "#FFEB9C", "dlc": "#E4CCFF"}

# ---------------------------------------------------------------- Excel

def status_of(game: Game, owned: set[int] | None) -> str:
    if owned is not None and game.appid in owned:
        return OWNED
    if owned is None or not game.name:
        return UNKNOWN
    return MISSING


def build_workbook(games: list[Game], owned: set[int] | None, result: str) -> Workbook:
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    state_borders = {}
    for label, color in ((OWNED, OWNED_COLOR), (MISSING, MISSING_COLOR)):
        edge = Side(style="medium", color="FF" + color[1:])
        state_borders[label] = Border(left=edge, right=edge, top=edge, bottom=edge)
    head_fill = PatternFill("solid", fgColor="1B2838")
    head_font = Font(name="Arial", bold=True, color="FFFFFF", size=11)
    body = Font(name="Arial", size=10)

    wb = Workbook()
    info = wb.active
    info.title = "Kisokos"
    info.column_dimensions["A"].width = 24
    info.column_dimensions["B"].width = 95
    lines = [
        (f"Steam Game Collector {VERSION}", None),
        ("Utolsó futás", datetime.now().strftime("%Y.%m.%d. %H:%M")),
        ("Lekérdezés", result),
        ("HASZNÁLAT", None),
        ("Frissítés", "Indíts új keresést a programban, majd exportálj újra."),
        ("Szűrés", "Az „Összes játék” lapon a fejléc nyilaival szűrhetsz."),
        ("Megnyitás", "A Steam-linkre kattintva megnyílik az áruházi oldal."),
        ("SZÍNEK", None),
        ("Sorok", "Az ingyenes játékok zöldek, a fizetős játékok sárgák, a DLC-k lilák."),
        (OWNED, "A zöld keret a könyvtárban megtalált játékokat jelöli."),
        (MISSING, "A piros keret a lekért könyvtárból hiányzó játékokat jelöli."),
        (UNKNOWN, "Az állapot nem ellenőrizhető, ezért nincs színes keret."),
        ("ADATOK", None),
        ("Könyvtár", "Steam Web API."),
        ("Játéklista", "A Steam áruház keresője (ingyenes árszűrő, Játékok kategória)."),
        ("KORLÁTOK", None),
        ("Nem teljes lista", "Csak az aktuális keresési találatokból dolgozik; nem talál meg "
                             "minden valaha ingyenessé tett játékot."),
        ("Ingyenes (F2P)", "A soha el nem indított F2P játék „Nincs meg” lehet."),
        ("Szűrt tartalom", "A bejelentkezés nélkül rejtett (pl. felnőtt vagy régiózárolt) "
                           "játékok hiányozhatnak."),
        ("Szerkesztés", "Az exportálás felülírja a kiválasztott fájlt."),
    ]
    for row, (left, right) in enumerate(lines, 1):
        a, b = info.cell(row, 1, left), info.cell(row, 2, right)
        a.font = Font(name="Arial", bold=True, size=16 if row == 1 else 10)
        b.font = body
        a.alignment = b.alignment = Alignment(vertical="top", wrap_text=row != 1)
        if right is None and row > 1:
            a.fill = b.fill = head_fill
            a.font = head_font
        if left in state_borders:
            a.border = state_borders[left]

    ws = wb.create_sheet("Összes játék")
    headers = ["Sorszám", "Játék neve", "Steam AppID", "Állapot", "Steam-link", "Megjelenési dátum", "Típus", "Ár", "Eredeti ár"]
    for col, (title, width) in enumerate(zip(headers, (10, 60, 15, 21, 48, 21, 10, 14, 14)), 1):
        cell = ws.cell(1, col, title)
        cell.font, cell.fill, cell.border = head_font, head_fill, border
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[cell.column_letter].width = width
    ws.row_dimensions[1].height = 22

    ordered = sorted(games, key=lambda g: (g.name.casefold(), g.appid))
    for number, game in enumerate(ordered, 1):
        status = status_of(game, owned)
        link = f"https://store.steampowered.com/app/{game.appid}/"
        name = ILLEGAL_CHARACTERS_RE.sub("", game.name) or "(ismeretlen név)"
        values = [number, name, game.appid, status, link, game.release or "nincs adat",
                  KIND_NAMES[game.kind], "0" if game.is_free else game.price, game.original_display]
        for col, value in enumerate(values, 1):
            cell = ws.cell(number + 1, col, value)
            if isinstance(value, str):
                cell.data_type = "s"   # az „=” jellel kezdődő név se legyen képlet
            cell.font, cell.fill, cell.border = body, PatternFill("solid", fgColor=KIND_COLORS[game.kind][1:]), border
        if status in state_borders:
            ws.cell(number + 1, 4).border = state_borders[status]
        link_cell = ws.cell(number + 1, 5)
        link_cell.hyperlink = link
        link_cell.font = Font(name="Arial", size=10, color="0563C1", underline="single")
        if isinstance(game.release, date):
            ws.cell(number + 1, 6).number_format = "yyyy.mm.dd"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:I{len(ordered) + 1}"
    return wb


def save_workbook(wb: Workbook, path: Path) -> None:
    """Előbb ideiglenes fájlba ment, így hiba esetén a régi táblázat megmarad."""
    temp = path.with_name("~mentes.tmp")
    try:
        wb.save(temp)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def save_csv(games: list[Game], owned: set[int] | None, path: Path) -> None:
    """Ugyanaz a lista CSV-ben (magyar Excelhez pontosvesszővel)."""
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(["Sorszám", "Játék neve", "Steam AppID", "Állapot",
                         "Steam-link", "Megjelenési dátum", "Típus", "Ár", "Eredeti ár"])
        for number, g in enumerate(sorted(games, key=lambda g: (g.name.casefold(), g.appid)), 1):
            name = g.name or "(ismeretlen név)"
            if name.startswith(("=", "+", "-", "@")):
                name = "'" + name   # ne értelmezze képletként a táblázatkezelő
            writer.writerow([number, name, g.appid, status_of(g, owned),
                             f"https://store.steampowered.com/app/{g.appid}/",
                             g.release or "nincs adat",
                             KIND_NAMES[g.kind], "0" if g.is_free else g.price, g.original_display])


# ---------------------------------------------------------------- Lekérdezés

PAID_PAGES = 10   # akciós fizetős játék és DLC: legfeljebb ennyi oldal (kb. 1000 db)


def search_all(fresh: bool):
    """Ingyenes + akciós fizetős játékok és DLC-k. API-kulcs nem kell hozzá."""
    session = requests.Session()
    found: dict[int, Game] = {}
    problems = []
    cached = None if fresh else load_cache()
    if cached:
        found.update(cached)
        if PROGRESS:
            PROGRESS(list(cached.values()))
    # (csak akció, oldalkorlát, ingyenes, DLC)
    jobs = [(True, None, True, False), (True, PAID_PAGES, False, False),
            (True, PAID_PAGES, False, True), (False, PAID_PAGES, True, True)]
    if not cached:
        jobs.append((False, None, True, False))
    for discounted, pages, free, dlc in jobs:
        try:
            search_free(session, discounted, found, pages, free, dlc)
        except CollectorError as exc:
            print(f"HIBA: {exc}")
            problems.append(str(exc))
    if not found:
        raise CollectorError("Egyetlen játékot sem sikerült lekérni.")
    if not cached and not problems:
        save_cache({k: g for k, g in found.items() if g.kind == "free"})
    games = sorted(found.values(), key=lambda g: (g.name.casefold(), g.appid))
    return games, not problems


def fetch_owned(key: str, profile: str) -> set[int]:
    session = requests.Session()
    return get_owned(session, key, resolve_steamid(session, key, profile))


# ---------------------------------------------------------------- Ablak

class QueueWriter:
    """A print() kimenetét az ablaknak továbbítja."""
    def __init__(self, q): self.q = q
    def write(self, text):
        if text.strip():
            self.q.put(("log", text.strip()))
    def flush(self): pass


from version import VERSION
from updater import Updater, ChangelogTab
DEVELOPER = "-"   # ide írd a nevedet
LANGS = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (BASE_DIR / "lang").glob("*.json")}


def system_language() -> str:
    name = (locale.getlocale()[0] or "").lower()
    if os.name == "nt":
        import ctypes
        name = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), name).lower()
    code = name[:2]
    return code if code in LANGS else "en"


def sold_only_in_bundle(session, appid: int) -> bool:
    """Igaz, ha a Steam szerint nincs saját vásárlási lehetősége, de van csomagja."""
    r = session.get("https://store.steampowered.com/api/appdetails",
                    params={"appids": appid, "cc": "HU"}, timeout=30)
    r.raise_for_status()
    info = r.json()[str(appid)]
    data = info.get("data") or {}
    if not info.get("success") or data.get("is_free") or data.get("price_overview") or data.get("package_groups"):
        return False
    page = session.get(f"https://store.steampowered.com/app/{appid}/", timeout=30,
                       cookies={"birthtime": "0", "mature_content": "1"})
    page.raise_for_status()
    return "data-ds-bundleid" in page.text


DLC_CACHE = DATA / "dlc_cache.json"


def dlc_parent(session, appid: int):
    """A DLC alapjátéka [appid, név] a Steam szerint, vagy None."""
    r = session.get("https://store.steampowered.com/api/appdetails",
                    params={"appids": appid, "cc": "HU", "l": "english"}, timeout=30)
    r.raise_for_status()
    base = (r.json()[str(appid)].get("data") or {}).get("fullgame")
    return [int(base["appid"]), base["name"]] if base else None


class App(tk.Tk):
    COLUMNS = (("name", 340), ("type", 80), ("price", 190), ("original", 90),
               ("status", 100), ("release", 100))
    FILTERS = ("all", "free", "paid", "dlc", "owned", "missing")

    def __init__(self, *, offline_test=False):
        super().__init__()
        if offline_test:
            self.withdraw()
        if FROZEN:
            self.iconbitmap(default=str(BUNDLE / "collector.ico"))
        self.title(f"Steam Game Collector {VERSION}")
        self.geometry("980x640")
        self.events = queue.Queue()
        self.cfg = load_config()
        self.games, self.owned, self.updated, self.stale, self.busy = [], None, "", False, False
        self.search, self.key = tk.StringVar(), tk.StringVar()
        self.profile = tk.StringVar(value=self.cfg.get("profile", ""))
        self.fresh = tk.BooleanVar()
        self.library_request = 0
        self.status, self.chosen = tk.StringVar(), 0
        self.sort = None
        self.search.trace_add("write", lambda *_: self.refresh())
        self.updater = Updater(self)
        self.inventory = Inventory(offline_test=offline_test)
        if not self.profile.get():
            self.profile.set(self.inventory.profile)
        self.inv_game = tk.StringVar(value=next(
            (n for n, v in GAMES.items() if v[0] == self.inventory.appid), "Counter-Strike 2"))
        self.inv_search, self.inv_auto = tk.StringVar(), tk.BooleanVar(value=True)
        self.inv_category = ""
        self.inv_apps, self.inv_seen = set(), -1
        self.profile.trace_add("write", self.profile_changed)
        self.build()
        self.after(100, self.poll)
        self.after(3_600_000, self.hourly)
        global PROGRESS
        PROGRESS = lambda games: self.events.put(("partial", games))
        self.bundles, self.checked = set(), set()
        try:
            self.parents = {int(k): v for k, v in json.loads(DLC_CACHE.read_text(encoding="utf-8")).items()}
        except (OSError, ValueError, AttributeError):
            self.parents = {}
        self.inventory.paused = lambda: self.busy
        self.dlc_checked, self.bars, self.pbox = set(), {}, None
        if offline_test:
            return
        self.startup()
        self.after(300, self.show_progress)
        threading.Thread(target=self.dlc_loop, daemon=True).start()
        if not active_sale():
            self.after(1500, lambda: messagebox.showinfo("Steam", no_sale_text(self.t)))
        threading.Thread(target=self.bundle_loop, daemon=True).start()

    def bundle_loop(self):
        """Az ár nélküli fizetős tételek ellenőrzése a háttérben, lassan."""
        session = requests.Session()
        while True:
            game = None if self.busy else next((g for g in list(self.games) if not g.is_free and not g.price
                         and g.appid not in self.checked), None)
            if game is None:
                time.sleep(2)
                continue
            try:
                if sold_only_in_bundle(session, game.appid):
                    self.events.put(("bundle", game.appid))
                self.checked.add(game.appid)
                time.sleep(2)
            except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
                time.sleep(60)

    def progress_tasks(self):
        """Az éppen futó betöltések: {név: (kész, összes)}; összes=0, ha még nem ismert."""
        tasks, inv = {}, self.inventory
        if self.busy:
            m = re.search(r"(\d+)/(\d+)", self.status.get())
            tasks[self.t("games")] = (int(m[1]), int(m[2])) if m else (0, 0)
        if inv.busy:
            tasks[self.t("inventory")] = (inv.step, len(GAMES))
        keys = [(a, n) for a, items in list(inv.all.items()) for n, i in items.items() if i["market"]]
        done = sum(k in inv.prices for k in keys)
        if done < len(keys):
            tasks[self.t("price")] = (done, len(keys))
        for label, wanted, checked in (
                ("DLC", lambda g: g.kind == "dlc", self.dlc_checked),
                (self.t("paid"), lambda g: not g.is_free and not g.price, self.checked)):
            ids = [g.appid for g in self.games if wanted(g)]
            done = sum(i in checked for i in ids)
            if done < len(ids):
                tasks[label] = (done, len(ids))
        return tasks

    def show_progress(self):
        if self.pbox is None or not self.pbox.winfo_exists():     # nyelv/téma váltás után újra
            self.bars = {}
            self.pbox = ttk.Frame(self, padding=(8, 2))
        tasks = self.progress_tasks()
        for name in [n for n in self.bars if n not in tasks]:
            self.bars.pop(name)[0].destroy()
        for name, (done, total) in tasks.items():
            if name not in self.bars:
                row = ttk.Frame(self.pbox)
                row.pack(fill="x", pady=1)
                label = ttk.Label(row, width=34)
                label.pack(side="left")
                bar = ttk.Progressbar(row)
                bar.pack(side="left", fill="x", expand=True)
                self.bars[name] = (row, label, bar)
            _, label, bar = self.bars[name]
            mode = "determinate" if total else "indeterminate"
            if str(bar.cget("mode")) != mode:
                bar.stop()
                bar.configure(mode=mode)
            if total:
                label.configure(text=f"{name}: {done}/{total}")
                bar.configure(maximum=total, value=done)
            else:
                label.configure(text=name)
                bar.step(8)
        if not tasks:
            self.pbox.pack_forget()
        elif not self.pbox.winfo_manager():
            first = next(w for w in self.pack_slaves())
            self.pbox.pack(side="bottom", fill="x", before=first)
        self.after(300, self.show_progress)

    def dlc_loop(self):
        """A DLC-k alapjátékának lekérése lassan, hogy a Steam ne tiltson le."""
        session, checked = requests.Session(), self.dlc_checked
        checked.update(self.parents)
        while True:
            game = None if self.busy else next((g for g in list(self.games) if g.kind == "dlc" and g.appid not in checked), None)
            if game is None:
                time.sleep(2)
                continue
            try:
                base = dlc_parent(session, game.appid)
                checked.add(game.appid)
                if base:
                    self.events.put(("parent", (game.appid, base)))
                time.sleep(4)
            except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
                time.sleep(60)

    def display_name(self, g):
        base = self.parents.get(g.appid)
        return f"{g.name}  ↳ {base[1]}" if base else g.name

    def lang_code(self):
        code = self.cfg.get("language") or system_language()
        return code if code in ("hu", "en", "ru") else "en"

    def update_watch(self):
        u = self.updater
        if u.done:
            u.done = False
            if u.state == "up_new" and u.newer():
                u.dialog()
            elif u.manual:
                messagebox.showinfo(self.t("updates"), self.t(u.state))
        self.after(500, self.update_watch)

    def startup(self):
        if self.cfg.get("auto_update", True):
            self.after(2000, self.updater.check)
        self.after(500, self.update_watch)
        """Induláskor minden betöltődik; mentett adat nélkül töltőképernyő takarja az ablakot."""
        cached = self.load_games_cache()
        self.refresh()
        self.run_job(False)
        profile = self.profile.get().strip()
        if profile:
            self.inventory.load(profile, self.inv_game.get())
        if cached and (not profile or self.inventory.items):
            return
        splash = ttk.Frame(self)
        splash.place(relx=0, rely=0, relwidth=1, relheight=1)
        box = ttk.Frame(splash)
        box.place(relx=.5, rely=.5, anchor="center")
        ttk.Label(box, text="Steam Game Collector", font=("Segoe UI", 20, "bold")).pack()
        ttk.Label(box, text=self.t("splash")).pack(pady=8)
        bar = ttk.Progressbar(box, mode="indeterminate", length=360)
        bar.pack()
        bar.start(12)
        ttk.Label(box, textvariable=self.status, wraplength=600).pack(pady=8)
        ttk.Button(box, text=self.t("background"), command=splash.destroy).pack()

        def check():
            if not splash.winfo_exists():
                return
            if (self.busy or self.inventory.busy) and not (self.games or self.inventory.items):
                self.after(200, check)
            else:
                splash.destroy()
                self.show_status()
        self.after(200, check)

    def profile_changed(self, *_):
        # Egy régebbi kérés akkor sem érvényes, ha közben visszaváltunk a profilra.
        self.library_request += 1
        self.inv_apps, self.inv_seen = set(), -1
        if self.owned is not None:
            self.owned = None
            self.refresh()

    def remember_profile(self, profile):
        if self.cfg.get("profile") != profile:
            self.cfg["profile"] = profile
            save_config(self.cfg)

    def load_games_cache(self):
        try:
            d = json.loads(GAMES_CACHE.read_text(encoding="utf-8"))
            games = [Game(i, n, date.fromisoformat(r) if is_date else r, *rest)
                     for i, n, r, is_date, *rest in d["games"]]
            profile = self.profile.get().strip()
            owned = d["owned"] if profile and d["profile"] == profile else None
            self.games, self.updated = games, d["updated"]
            self.owned = None if owned is None else set(owned)
        except (OSError, ValueError, KeyError, TypeError):
            return False
        return bool(self.games)

    def save_games_cache(self):
        rows = [[g.appid, g.name, str(g.release), isinstance(g.release, date), g.discounted,
                 g.kind, g.price, g.original, g.free_dlc] for g in self.games]
        try:
            GAMES_CACHE.write_text(json.dumps({
                "games": rows, "updated": self.updated, "profile": self.profile.get().strip(),
                "owned": None if self.owned is None else list(self.owned)}), encoding="utf-8")
        except OSError:
            pass

    def t(self, key):
        code = self.cfg.get("language") or system_language()
        return LANGS.get(code, LANGS["en"]).get(key, LANGS["en"].get(key, key))

    def set_option(self, name, value):
        self.cfg[name] = value
        save_config(self.cfg)
        self.inv_category = ""
        self.build(tab=-1)

    def build(self, tab=0):
        for child in self.winfo_children():
            child.destroy()
        dark = self.cfg.get("theme") == "dark"
        bg, fg, field = ("#000000", "#ffffff", "#1c1c1c") if dark else ("#ffffff", "#000000", "#ffffff")
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=bg, foreground=fg, fieldbackground=field)
        style.configure("Treeview", background=field, fieldbackground=field, foreground=fg)
        style.configure("TButton", background=field)
        style.map("TButton", background=[("active", "#808080")])
        style.map("TCombobox", fieldbackground=[("readonly", field)], foreground=[("readonly", fg)])
        self.configure(background=bg)

        ttk.Label(self, textvariable=self.status, padding=8).pack(side="bottom", fill="x")
        book = ttk.Notebook(self)
        book.pack(fill="both", expand=True)
        games, settings = ttk.Frame(book, padding=8), ttk.Frame(book, padding=16)
        book.add(games, text=self.t("games"))
        book.add(InventoryTab(book, self), text=self.t("inventory"))
        sale = active_sale()
        if sale:
            book.add(SaleTab(book, self, sale), text=self.t(sale[0]))
        book.add(ChangelogTab(book, self), text=self.t("changelog"))
        book.add(settings, text=self.t("settings"))

        top = ttk.Frame(games)
        top.pack(fill="x")
        top.columnconfigure(1, weight=1)
        for row, (label, var, show) in enumerate((("profile", self.profile, ""), ("key", self.key, "•"))):
            ttk.Label(top, text=self.t(label)).grid(row=row, column=0, sticky="w")
            entry = ttk.Entry(top, textvariable=var, show=show)
            entry.grid(row=row, column=1, sticky="ew", padx=6, pady=2)
            entry.bind("<Return>", lambda e: self.start())
        ttk.Button(top, text=self.t("get_key"), command=lambda: webbrowser.open(KEY_URL)).grid(row=1, column=2)
        ttk.Checkbutton(top, text=self.t("fresh"), variable=self.fresh).grid(row=2, column=0, sticky="w")
        ttk.Button(top, text=self.t("search"), command=self.start).grid(row=2, column=2)

        ttk.Label(games, text=self.t("hint"), wraplength=920).pack(anchor="w", pady=(4, 0))
        bar = ttk.Frame(games, padding=(0, 8))
        bar.pack(fill="x")
        ttk.Label(bar, text=self.t("filter")).pack(side="left")
        ttk.Entry(bar, textvariable=self.search, width=28).pack(side="left", padx=6)
        self.combo = ttk.Combobox(bar, state="readonly", values=[self.t(f) for f in self.FILTERS])
        self.combo.current(self.chosen)
        self.combo.pack(side="left")
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Button(bar, text=self.t("export"), command=self.export).pack(side="right")

        face = font.nametofont("TkDefaultFont")
        style.configure("Games.Treeview", rowheight=max(26, face.metrics("linespace") + 10))
        self.tree = OwnershipTree(games, columns=[c for c, _ in self.COLUMNS], show="headings",
                                  style="Games.Treeview", owned=self.t("owned"), missing=self.t("missing"),
                                  open_game=self.open_game)
        for column, width in self.COLUMNS:
            width = max(width, face.measure(self.t(column)) + 18)
            if column == "status":
                width = max(width, face.measure(self.t("owned")) + 28, face.measure(self.t("missing")) + 28)
            self.tree.heading(column, text=self.t(column), command=lambda c=column: self.sort_by(c))
            self.tree.column(column, width=width, minwidth=width if column == "status" else 24,
                             anchor="center" if column == "status" else "w", stretch=column == "name")
        for kind, color in KIND_COLORS.items():
            self.tree.tag_configure(kind, background=color, foreground="#000000")
        scroll = ttk.Scrollbar(games, command=self.tree.yview)
        self.tree.attach_scrollbar(scroll)
        scroll.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", self.open_store)

        def heading(key):
            ttk.Label(settings, text=self.t(key), font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(10, 4))
        box_u = ttk.LabelFrame(settings, text=self.t("updates"), padding=10)
        box_u.pack(side="right", anchor="n")
        info = ttk.Label(box_u, justify="left", wraplength=320)
        info.pack(anchor="w")
        if FROZEN:
            ttk.Label(box_u, text=self.t("up_launcher"), justify="left", wraplength=300).pack(
                anchor="w", pady=6)
        auto = tk.BooleanVar(value=self.cfg.get("auto_update", True))

        def toggle():
            self.cfg["auto_update"] = auto.get()
            save_config(self.cfg)
        ttk.Checkbutton(box_u, text=self.t("up_auto"), variable=auto, command=toggle).pack(anchor="w")
        repo = self.updater.slug
        for label, command in (
                ("up_check", lambda: self.updater.check(True)),
                ("up_open", lambda: webbrowser.open(f"https://github.com/{repo}") if repo else
                 messagebox.showinfo(self.t("updates"), self.t("up_config"))),
                ("changelog", lambda: book.select(len(book.tabs()) - 2))):
            ttk.Button(box_u, text=self.t(label), command=command).pack(anchor="w", pady=2)

        def show_update():
            if info.winfo_exists():
                u = self.updater
                info.configure(text=f"{self.t('up_now_ver')}: {VERSION}\n{self.t('up_latest')}: "
                               f"{u.latest['tag_name'] if u.latest else '-'}\n{self.t(u.state) if u.state else ''}")
                self.after(500, show_update)
        show_update()
        heading("theme")
        for value in ("light", "dark"):
            ttk.Button(settings, text=self.t(value),
                       command=lambda v=value: self.set_option("theme", v)).pack(anchor="w")
        heading("language")
        codes = [""] + sorted(LANGS)
        box = ttk.Combobox(settings, state="readonly",
                           values=[self.t("auto")] + [LANGS[c]["_name"] for c in codes[1:]])
        box.current(codes.index(self.cfg.get("language", "")) if self.cfg.get("language", "") in codes else 0)
        box.pack(anchor="w")
        box.bind("<<ComboboxSelected>>", lambda e: self.set_option("language", codes[box.current()]))
        heading("info")
        ttk.Label(settings, text=f"Steam Game Collector\n{self.t('version')}: {VERSION}\n"
                  f"{self.t('developer')}: {DEVELOPER}\n{self.t('desc')}").pack(anchor="w")
        info_actions = ttk.Frame(settings)
        info_actions.pack(anchor="w", pady=8)
        ttk.Button(info_actions, text=self.t("readme"), command=self.open_readme).pack(side="left")
        ttk.Button(info_actions, text="Support", command=lambda: webbrowser.open(SUPPORT_URL)).pack(
            side="left", padx=(8, 0))
        book.select(book.tabs()[tab])
        self.refresh()
        self.show_status()

    def show_status(self):
        if self.busy:
            text = self.t("loading")
        elif self.updated:
            text = f"{self.t('updated')}: {self.updated}"
        else:
            text = self.t("ready")
        self.status.set(text + (f"  |  {self.t('stale')}" if self.stale else ""))

    def start(self):
        profile, key = self.profile.get().strip(), self.key.get().strip()
        try:
            if key:
                parse_profile(profile)
        except CollectorError:
            return messagebox.showerror(self.t("error"), self.t("bad_profile"))
        if key and not re.fullmatch(r"[0-9A-Fa-f]{32}", key):
            return messagebox.showerror(self.t("error"), self.t("bad_key"))
        self.key.set("")
        self.remember_profile(profile)
        if key:
            self.library_request += 1
            threading.Thread(target=self.owned_only, args=(key, profile, self.library_request), daemon=True).start()
        if not self.busy:
            self.run_job(self.fresh.get())

    def owned_only(self, key, profile, request):
        try:
            self.events.put(("owned", (request, fetch_owned(key, profile))))
        except CollectorError as exc:
            self.events.put(("owned_error", (request, str(exc))))
        except Exception as exc:
            self.events.put(("owned_error", (request, type(exc).__name__)))

    def hourly(self):
        if self.games and not self.busy:
            self.run_job(True)
        self.after(3_600_000, self.hourly)

    def run_job(self, fresh):
        self.busy = True
        self.show_status()
        threading.Thread(target=self.work, args=(fresh,), daemon=True).start()

    def work(self, fresh):
        try:
            self.events.put(("done", search_all(fresh)))
        except CollectorError as exc:
            self.events.put(("error", str(exc)))
        except Exception as exc:
            self.events.put(("error", type(exc).__name__))

    def poll(self):
        new = {}
        if self.inventory.version != self.inv_seen:
            self.inv_seen = self.inventory.version
            names = {v[0]: n for n, v in GAMES.items() if v[0] != 753}
            profile = self.profile.get().strip()
            apps = {a for a, i in list(self.inventory.all.items()) if i and a in names
                    and profile and profile == self.inventory.profile}
            if apps != self.inv_apps:
                self.inv_apps = apps
                for a in apps:
                    new[a] = Game(a, names[a], "", kind="paid" if a == 252490 else "free")
        while not self.events.empty():
            kind, value = self.events.get()
            if kind in ("owned", "owned_error"):
                request, data = value
                if request != self.library_request:
                    continue
                self.owned = data if kind == "owned" else None
                self.save_games_cache()
                self.refresh()
                if kind == "owned_error":
                    messagebox.showerror(self.t("error"), data)
                continue
            if kind == "parent":
                appid, base = value
                self.parents[appid] = base
                game = next((g for g in self.games if g.appid == appid), None)
                if game and self.tree.exists(str(appid)):
                    self.tree.set(str(appid), "name", self.display_name(game))
                try:
                    DLC_CACHE.write_text(json.dumps(self.parents), encoding="utf-8")
                except OSError:
                    pass
                continue
            if kind == "bundle":
                self.bundles.add(value)
                top = self.tree.yview()[0]
                self.refresh()
                self.tree.yview_moveto(top)
                continue
            if kind == "partial":
                new.update({g.appid: g for g in value})
                continue
            if new:
                self.merge(new)
                new = {}
            if kind == "log":
                self.status.set(value)
                continue
            self.busy = False
            if kind == "error":
                self.stale = bool(self.games)
                self.show_status()
                messagebox.showerror(self.t("error"), value)
            else:
                games, complete = value
                self.stale = not complete
                if not complete:                  # hibánál a régi adat megmarad, az új hozzáadódik
                    games = list({g.appid: g for g in self.games + games}.values())
                if games:
                    self.games = games
                    self.inv_apps, self.inv_seen = set(), -1   # a raktáras játékok vissza
                if complete:
                    self.updated = datetime.now().strftime("%Y.%m.%d. %H:%M")
                    self.save_games_cache()
                self.refresh()
                self.show_status()
        if new:
            self.merge(new)
        self.after(100, self.poll)

    def merge(self, new):
        games = {g.appid: g for g in self.games}
        for appid, game in new.items():
            if appid not in games or game.release:
                games[appid] = game
        self.games = list(games.values())
        top = self.tree.yview()[0]
        self.refresh()
        self.tree.yview_moveto(top)

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        self.chosen = self.combo.current()
        wanted, text = self.FILTERS[self.chosen], self.search.get().casefold()
        games = self.games
        if wanted == "dlc" or text:     # az alapjáték és a DLC-i egymás alá
            games = sorted(games, key=lambda g: (self.parents.get(g.appid, (0, g.name))[1].casefold(),
                                                 g.kind == "dlc", g.name.casefold()))
        for g in games:
            state = status_of(g, self.owned)
            if text not in self.display_name(g).casefold():
                continue
            if wanted in KIND_COLORS and g.kind != wanted:
                continue
            if (wanted == "owned" and state != OWNED) or (wanted == "missing" and state != MISSING):
                continue
            label = self.t("owned") if state == OWNED else self.t("missing") if state == MISSING else "?"
            price = self.t("free") if g.is_free else g.price or (self.t("bundle") if g.appid in self.bundles else "-")
            self.tree.insert("", "end", iid=str(g.appid), tags=(g.kind,), values=(
                self.display_name(g), self.t(g.kind), price, g.original_display, label, str(g.release or "-")))
        self.apply_sort()
        self.tree.schedule_borders()

    def sort_by(self, column):
        self.sort = (column, self.sort is not None and self.sort[0] == column and not self.sort[1])
        self.refresh()

    def apply_sort(self):
        if not self.sort:
            return
        column, reverse = self.sort

        def value(item):
            text = self.tree.set(item, column)
            if column in ("price", "original"):
                number = 0 if text == self.t("free") else parse_price(text)
                return ((number is None) != reverse, number or 0)
            return (False, text.casefold())
        items = sorted(self.tree.get_children(), key=value, reverse=reverse)
        for index, item in enumerate(items):
            self.tree.move(item, "", index)

    def open_store(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.open_game(item)

    def open_game(self, item):
        webbrowser.open(f"https://store.steampowered.com/app/{item}/")

    def open_readme(self):
        code = self.cfg.get("language") or system_language()
        name = "README_ru.txt" if code == "ru" else "README_hu.txt" if self.lang_code() == "hu" else "README_en.txt"
        path = ROOT / name
        if os.name == "nt":
            os.startfile(path)
        else:
            webbrowser.open(path.as_uri())

    def export(self):
        if not self.games:
            return messagebox.showinfo(self.t("export"), self.t("no_data"))
        name = filedialog.asksaveasfilename(
            initialdir=EXCEL_PATH.parent, initialfile=EXCEL_PATH.stem, defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx"), ("CSV", "*.csv")])
        if not name:
            return
        path = Path(name)
        for g in self.games:
            if g.appid in self.bundles and not g.price and not g.is_free:
                g.price = self.t("bundle")
        try:
            if path.suffix.lower() == ".csv":
                save_csv(self.games, self.owned, path)
            else:
                save_workbook(build_workbook(self.games, self.owned, self.updated), path)
        except OSError as exc:
            messagebox.showerror(self.t("error"), type(exc).__name__)


def main(on_ready=None) -> None:
    purge_saved_key()
    app = App()
    sys.stdout = QueueWriter(app.events)
    if on_ready:
        app.update_idletasks()
        on_ready()
    app.mainloop()


if __name__ == "__main__":
    main()
