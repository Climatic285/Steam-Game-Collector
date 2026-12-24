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
from ownership_tree import OwnershipTree, TableRows, sort_missing_last, OWNED_COLOR, MISSING_COLOR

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


class KeyRejected(CollectorError):
    """Do not retry a refused Web API key automatically."""


LIBRARY_INTERVAL = 5 * 60 * 1000
LIBRARY_RETRY = 60 * 1000
LIBRARY_CONFIRM = 15 * 1000


class Library(set):
    """Only positive entries can be trusted after a restart or an API failure."""

    def __init__(self, ids, *, verified=True, pending=(), steamid=None):
        super().__init__(ids)
        self.verified = verified
        self.pending = set(pending) - self
        self.steamid = steamid

    def cached(self):
        return Library(self, verified=False, pending=self.pending, steamid=self.steamid)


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

_slots = threading.Condition()
_next_slot = 0.0
_priority_waiters = 0


def throttle(penalty: float = 0, *, priority=False) -> None:
    """Reserve the next available Steam search slot for a user query before paging."""
    global _next_slot, _priority_waiters
    with _slots:
        if penalty:
            _next_slot = max(_next_slot, time.monotonic() + penalty)
            _slots.notify_all()
            return
        if priority:
            _priority_waiters += 1
        try:
            while True:
                left = _next_slot - time.monotonic()
                if left <= 0 and (priority or not _priority_waiters):
                    _next_slot = time.monotonic() + INTERVAL
                    return
                if priority and left > INTERVAL + 1:
                    raise CollectorError("lookup_error")  # respect a Steam rate limit
                _slots.wait(timeout=left if left > 0 else None)
        finally:
            if priority:
                _priority_waiters -= 1
                _slots.notify_all()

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
                raise KeyRejected("A Steam elutasította az API-kulcsot. "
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
    query = {"steamid": steamid, "include_appinfo": False, "include_played_free_games": True,
             "include_free_sub": True, "skip_unvetted_apps": False}
    params = {"key": key, "input_json": json.dumps(query), "format": "json"}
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
        ids = {g["appid"] for g in games}
        if (any(type(i) is not int or i <= 0 for i in ids) or len(ids) != len(games)
                or type(response.get("game_count")) is not int or response["game_count"] != len(ids)):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise CollectorError("A Steam hiányos könyvtárat küldött. Próbáld újra később.") from None
    return Library(ids, steamid=steamid)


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
        zero = free or (price is not None and price.get("data-price-final") == "0")
        games.append(Game(int(appid), name, release, zero and (discounted or old is not None),
                          "dlc" if dlc else "free" if zero else "paid",
                          "" if zero or not now else now.get_text(strip=True),
                          old.get_text(strip=True) if old else "", dlc and zero))
    return games, len(rows)


STORE_LINK = re.compile(r"(?:https?://)?store\.steampowered\.com/app/([0-9]{1,10})(?:[/?#].*)?", re.I)


def app_number(text):
    match = STORE_LINK.fullmatch(text)
    if match:
        return int(match[1])
    return int(text) if re.fullmatch(r"[0-9]{1,10}", text) else None


def search_text(text):
    return re.sub(r"[\W_]+", " ", text.casefold()).strip()


def title_rank(name, phrase, words):
    if name == phrase:
        return 0
    if name.startswith(phrase):
        return 1
    if phrase in name:
        return 2
    if all(word in name for word in words):
        return 3
    return None


def store_lookup(session, query, dlc=False):
    """Direct lookup is independent of the limited default sale list and the profile."""
    appid = app_number(query)
    if appid is not None:
        params = {"appids": appid, "cc": "HU", "l": "english"}
        response = session.get("https://store.steampowered.com/api/appdetails", params=params, timeout=12)
        response.raise_for_status()
        item = response.json()[str(appid)]
        if not item["success"]:
            return []
        data = item["data"]
        if int(data["steam_appid"]) != appid or data.get("type") not in ("game", "dlc"):
            return []
        date_info = data.get("release_date") or {}
        released = parse_release(date_info.get("date", ""))
        if date_info.get("coming_soon") or released is None or NOT_FULL_GAME.search(data["name"]):
            return []
        price = data.get("price_overview") or {}
        free = bool(data.get("is_free")) or price.get("final") == 0
        dlc = data["type"] == "dlc"
        original = price.get("initial_formatted", "") if price.get("discount_percent") else ""
        return [Game(appid, data["name"], released, free and bool(original),
                     "dlc" if dlc else "free" if free else "paid",
                     "" if free else price.get("final_formatted", ""), original, free and dlc)]
    # Never follow arbitrary links or send a profile/API key to the search endpoint.
    if (not search_text(query) or len(query) > 160 or "://" in query or "/" in query
            or re.fullmatch(r"[a-fA-F0-9]{32}|[0-9]{11,}", query)):
        raise ValueError("lookup_invalid")
    params = {"term": query, "query": "", "category1": 21 if dlc else 998, "infinite": 1,
              "start": 0, "count": 25, "l": "english", "cc": "HU", "ndl": 1}
    throttle(priority=True)
    response = session.get(SEARCH_URL, params=params, timeout=12)
    if response.status_code == 429:
        throttle(60)
    response.raise_for_status()
    data = response.json()
    if data["success"] != 1 or not isinstance(data["results_html"], str):
        raise CollectorError("lookup_error")
    games, _ = parse_rows(data["results_html"], False, free=False, dlc=dlc)
    phrase = search_text(query)
    words = phrase.split()
    return [g for g in games if g.name and title_rank(search_text(g.name), phrase, words) is not None]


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
        # Publish only after merging the page, so preview and final prices agree.
        if PROGRESS and games:
            PROGRESS(games)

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
    if not owned or not game.name:
        return UNKNOWN
    if isinstance(owned, Library) and (not owned.verified or game.appid in owned.pending):
        return UNKNOWN
    # GetOwnedGames may omit unplayed free games and individual DLC licences.
    if game.kind == "dlc" or (game.kind == "free" and not game.discounted):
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
        ("Ingyenes játékok és DLC-k", "A könyvtárból kimaradó ingyenes játékok és DLC-k állapota bizonytalan."),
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
    games = [found[i] for i in sorted(found)]
    return games, not problems


def fetch_owned(key: str, profile: str) -> set[int]:
    with requests.Session() as session:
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
from updater import Updater, ChangelogTab, display_version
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
    COLUMNS = (("appid", 78), ("name", 340), ("type", 80), ("price", 112), ("original", 90),
               ("status", 100), ("release", 100))
    FILTERS = ("all", "free", "paid", "dlc", "owned", "missing")

    def __init__(self, *, offline_test=False):
        super().__init__()
        if offline_test:
            self.withdraw()
        if FROZEN:
            self.iconbitmap(default=str(BUNDLE / "collector.ico"))
        self.title(f"Steam Game Collector {display_version(VERSION)}")
        self.geometry("980x640")
        self.events = queue.Queue()
        self.cfg = load_config()
        self.games, self.owned, self.updated, self.stale, self.busy = [], None, "", False, False
        self.search, self.key = tk.StringVar(), tk.StringVar()
        self.profile = tk.StringVar(value=self.cfg.get("profile", ""))
        self.fresh = tk.BooleanVar()
        self.library_request = 0
        self.library_key = ""
        self.library_running = False
        self.library_timer = None
        self.library_state = ""
        self.library_time = ""
        self.library_message = tk.StringVar()
        self.status, self.chosen = tk.StringVar(), 0
        self.sort = None
        self.search_timer = None
        self.lookup_request = 0
        self.lookup_active = False
        self.lookup_queue = None
        self.lookup_state = ""
        self.extra_games = {}
        self.name_index = {}
        self.game_revision = 0
        self.by_id = {}
        self.indexed_games = self.games
        self.priority_ids = set()
        self.count_text = tk.StringVar()
        self.progress_ids = None
        self.search.trace_add("write", self.filter_changed)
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
        self.after(50, self.poll)
        self.after(3_600_000, self.hourly)
        global PROGRESS
        PROGRESS = self.preview_games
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
        if self.progress_ids is None:
            self.progress_ids = ({g.appid for g in self.games if g.kind == "dlc"},
                                 {g.appid for g in self.games if not g.price and not g.is_free})
        for label, ids, checked in (("DLC", self.progress_ids[0], self.dlc_checked),
                                    (self.t("paid"), self.progress_ids[1], self.checked)):
            done = len(ids & checked)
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
                messagebox.showinfo(self.t("updates"), u.version_info(self.t) + "\n\n" + self.t(u.state))
        self.after(500, self.update_watch)

    def startup(self):
        if self.cfg.get("auto_update", True):
            self.after(2000, self.updater.check)
        self.after(500, self.update_watch)
        """Induláskor minden betöltődik; mentett adat nélkül töltőképernyő takarja az ablakot."""
        cached = self.load_games_cache()
        if not cached:
            local = load_cache()
            if local:
                self.games = [local[i] for i in sorted(local)]
                self.catalog_changed()
                cached = True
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
        self.cancel_library_timer()
        self.library_key = ""
        self.library_running = False
        self.library_time = ""
        self.library_label("")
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
            self.catalog_changed()
            self.owned = None
            if isinstance(owned, list) and owned and all(type(i) is int and i > 0 for i in owned):
                self.owned = Library(owned, verified=False, steamid=d.get("library_steamid"),
                                     pending=d.get("library_pending", []))
                self.library_time = d.get("library_time", "")
                self.library_label("lib_cached")
        except (OSError, ValueError, KeyError, TypeError):
            return False
        return bool(self.games)

    def save_games_cache(self):
        rows = [[g.appid, g.name, str(g.release), isinstance(g.release, date), g.discounted,
                 g.kind, g.price, g.original, g.free_dlc] for g in self.games]
        try:
            GAMES_CACHE.write_text(json.dumps({
                "games": rows, "updated": self.updated, "profile": self.profile.get().strip(),
                "owned": None if self.owned is None else list(self.owned),
                "library_steamid": getattr(self.owned, "steamid", None),
                "library_pending": list(getattr(self.owned, "pending", ())),
                "library_time": self.library_time}), encoding="utf-8")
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

        status_bar = ttk.Frame(self)
        status_bar.pack(side="bottom", fill="x")
        ttk.Label(status_bar, textvariable=self.count_text, padding=8).pack(side="right")
        ttk.Label(status_bar, textvariable=self.status, padding=8).pack(side="left", fill="x", expand=True)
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
        self.library_label(self.library_state)
        ttk.Label(top, textvariable=self.library_message, wraplength=545).grid(row=2, column=1, sticky="w", padx=6)
        ttk.Button(top, text=self.t("search"), command=self.start).grid(row=2, column=2)

        ttk.Label(games, text=self.t("hint"), wraplength=920).pack(anchor="w", pady=(4, 0))
        bar = ttk.Frame(games, padding=(0, 8))
        bar.pack(fill="x")
        ttk.Label(bar, text=self.t("lookup_label")).pack(side="left")
        self.search_entry = ttk.Entry(bar, textvariable=self.search, width=25)
        self.search_entry.pack(side="left", padx=6, fill="x", expand=True)
        self.search_entry.bind("<Return>", lambda e: self.find_game())
        self.search_entry.bind("<Escape>", lambda e: self.search.set(""))
        self.lookup_button = ttk.Button(bar, text=self.t("lookup"), command=self.find_game)
        self.lookup_button.pack(side="left", padx=(0, 6))
        self.combo = ttk.Combobox(bar, state="readonly", width=16, values=[self.t(f) for f in self.FILTERS])
        self.combo.current(self.chosen)
        self.combo.pack(side="left")
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.refresh(reset=True))
        ttk.Button(bar, text=self.t("export"), command=self.export).pack(side="right", padx=(6, 0))
        self.lookup_info = ttk.Label(games, anchor="w", wraplength=900)
        self.lookup_info.pack(fill="x", pady=(0, 4))

        face = font.nametofont("TkDefaultFont")
        style.configure("Games.Treeview", rowheight=max(26, face.metrics("linespace") + 10))
        self.tree = OwnershipTree(games, columns=[c for c, _ in self.COLUMNS], show="headings",
                                  style="Games.Treeview", owned=self.t("owned"), missing=self.t("missing"),
                                  open_game=self.open_game)
        self.rows = TableRows(self.tree)
        for column, width in self.COLUMNS:
            label = "AppID" if column == "appid" else self.t(column)
            width = max(width, face.measure(label) + 22)
            if column == "status":
                width = max(width, face.measure(self.t("owned")) + 28, face.measure(self.t("missing")) + 28)
            self.tree.heading(column, text=label, command=lambda c=column: self.sort_by(c))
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

        last_version = None

        def show_update():
            nonlocal last_version
            if info.winfo_exists():
                u = self.updater
                if last_version != u.version:
                    last_version = u.version
                    info.configure(text=u.version_info(self.t) + (f"\n{self.t(u.state)}" if u.state else ""))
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
        ttk.Label(settings, text=f"Steam Game Collector\n{self.t('version')}: {display_version(VERSION)}\n"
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

    def submit_library(self):
        profile, key = self.profile.get().strip(), self.key.get().strip()
        try:
            if key:
                parse_profile(profile)
        except CollectorError:
            messagebox.showerror(self.t("error"), self.t("bad_profile"))
            return False
        if key and not re.fullmatch(r"[0-9A-Fa-f]{32}", key):
            messagebox.showerror(self.t("error"), self.t("bad_key"))
            return False
        self.key.set("")
        self.remember_profile(profile)
        self.request_library(key)
        return True

    def start(self):
        if self.search.get().strip():
            self.find_game()
        elif self.submit_library() and not self.busy:
            self.run_job(self.fresh.get())

    def filter_changed(self, *_):
        self.lookup_request += 1
        self.lookup_queue = None
        self.lookup_state = ""
        self.sort = None
        if self.search_timer is not None:
            self.after_cancel(self.search_timer)
        if len(self.games) > 400:
            self.lookup_button.configure(state="normal")
            self.lookup_info.configure(text="")
            self.search_timer = self.after(35, self.refresh, True)
        else:
            self.refresh(reset=True)

    def find_game(self):
        query = self.search.get().strip()
        if not query:
            self.search_entry.focus_set()
            self.lookup_info.configure(text=self.t("lookup_invalid"))
            return
        if self.lookup_state == "lookup_busy" or not self.submit_library():
            return
        self.lookup_request += 1
        self.lookup_state = "lookup_busy"
        self.lookup_queue = (self.lookup_request, query, self.FILTERS[self.combo.current()] == "dlc")
        self.sort = None
        self.start_lookup()
        self.refresh(reset=True)

    def start_lookup(self):
        # Only the last query waits behind an in-flight request.
        if not self.lookup_active and self.lookup_queue:
            args, self.lookup_queue = self.lookup_queue, None
            self.lookup_active = True
            threading.Thread(target=self.lookup_worker, args=args, daemon=True).start()

    def lookup_worker(self, request, query, dlc):
        try:
            with requests.Session() as session:
                games = store_lookup(session, query, dlc)
            state = "lookup_found" if games else "lookup_empty"
        except (CollectorError, requests.RequestException, ValueError, KeyError, TypeError, AttributeError) as exc:
            games = []
            state = "lookup_invalid" if str(exc) == "lookup_invalid" else "lookup_error"
        self.events.put(("lookup", (request, games, state)))

    def library_label(self, state):
        self.library_state = state
        text = self.t(state) if state else ""
        if self.library_time and state in ("lib_ok", "lib_cached"):
            text = f"{text} · {self.library_time}"
        self.library_message.set(text)

    def cancel_library_timer(self):
        if self.library_timer is not None:
            self.after_cancel(self.library_timer)
            self.library_timer = None

    def request_library(self, key=""):
        profile = self.profile.get().strip()
        if key and key != self.library_key:
            self.library_key = key
            self.library_running = False
        if not profile or not self.library_key or self.library_running:
            return
        self.cancel_library_timer()
        self.library_request += 1
        self.library_running = True
        self.library_label("lib_checking")
        threading.Thread(target=self.owned_only, args=(self.library_key, profile, self.library_request),
                         daemon=True).start()

    def owned_only(self, key, profile, request):
        try:
            self.events.put(("owned", (request, fetch_owned(key, profile))))
        except KeyRejected:
            self.events.put(("owned_denied", (request, None)))
        except CollectorError as exc:
            self.events.put(("owned_error", (request, str(exc))))
        except Exception as exc:
            self.events.put(("owned_error", (request, type(exc).__name__)))

    def library_result(self, kind, value):
        request, data = value
        if request != self.library_request:
            return
        self.library_running = False
        self.cancel_library_timer()
        previous = self.owned
        if kind == "owned" and data:
            steamid = getattr(data, "steamid", None)
            previous_id = getattr(previous, "steamid", None)
            if previous_id and steamid and previous_id != steamid:
                previous = None
            # A previously confirmed title has to be absent in two complete
            # responses before we display a negative result for it.
            pending = set(previous or ()) - data
            self.owned = Library(data, pending=pending, steamid=steamid)
            self.library_time = datetime.now().strftime("%Y.%m.%d. %H:%M")
            self.library_label("lib_confirm" if pending else "lib_ok")
            delay = LIBRARY_CONFIRM if pending else LIBRARY_INTERVAL
            self.save_games_cache()
        else:
            if previous is not None:
                self.owned = previous.cached() if isinstance(previous, Library) else Library(previous, verified=False)
            delay = LIBRARY_RETRY
            if kind == "owned_denied":
                self.library_key = ""
                self.library_label("lib_denied")
            else:
                self.library_label("lib_retry")
        if self.library_key:
            self.library_timer = self.after(delay, self.request_library)
        if (previous is None or self.owned is None or
                getattr(previous, "verified", True) != self.owned.verified):
            self.refresh()
        else:
            affected = ((previous ^ self.owned) | getattr(previous, "pending", set()) | self.owned.pending)
            changed = {i: self.by_id[i] for i in affected if i in self.by_id}
            if changed:
                self.refresh(changed=changed)

    def destroy(self):
        self.library_key = ""
        self.cancel_library_timer()
        super().destroy()

    def hourly(self):
        if self.games and not self.busy:
            self.run_job(True)
        self.after(3_600_000, self.hourly)

    def run_job(self, fresh):
        self.busy = True
        self.priority_ids.clear()
        self.show_status()
        threading.Thread(target=self.work, args=(fresh,), daemon=True).start()

    def preview_games(self, games):
        for start in range(0, len(games), PAGE_SIZE):
            self.events.put(("partial", games[start:start + PAGE_SIZE]))

    def work(self, fresh):
        try:
            self.events.put(("done", search_all(fresh)))
        except CollectorError as exc:
            self.events.put(("error", str(exc)))
        except Exception as exc:
            self.events.put(("error", type(exc).__name__))

    def poll(self):
        new = {}
        self.index_games()
        if self.inventory.version != self.inv_seen:
            self.inv_seen = self.inventory.version
            names = {v[0]: n for n, v in GAMES.items() if v[0] != 753}
            profile = self.profile.get().strip()
            apps = {a for a, i in list(self.inventory.all.items()) if i and a in names
                    and profile and profile == self.inventory.profile}
            if apps != self.inv_apps:
                self.inv_apps = apps
                for a in apps - self.by_id.keys():
                    new[a] = Game(a, names[a], "", kind="paid" if a == 252490 else "free")
        # A requested title must not wait behind page rendering or a cache write.
        events = []
        while True:
            try:
                events.append(self.events.get_nowait())
            except queue.Empty:
                break
        for kind, value in sorted(events, key=lambda event: event[0] != "lookup"):
            if kind == "lookup":
                request, results, state = value
                self.lookup_active = False
                self.start_lookup()
                if request != self.lookup_request:
                    continue
                self.lookup_state = state
                if results:
                    hits = {g.appid: g for g in results}
                    self.extra_games.update(hits)
                    self.priority_ids.update(hits)
                    self.merge(hits, reset=True)
                else:
                    self.refresh(reset=True)
            elif kind in ("owned", "owned_error", "owned_denied"):
                self.library_result(kind, value)
            elif kind == "parent":
                appid, base = value
                self.parents[appid] = base
                if appid in self.by_id:
                    self.refresh(changed={appid: self.by_id[appid]})
                try:
                    DLC_CACHE.write_text(json.dumps(self.parents), encoding="utf-8")
                except OSError:
                    pass
            elif kind == "bundle":
                self.bundles.add(value)
                if value in self.by_id:
                    self.refresh(changed={value: self.by_id[value]})
            elif kind == "partial":
                new.update({g.appid: g for g in value})
            elif kind == "log":
                self.status.set(value)
            elif kind == "error":
                self.busy = False
                self.stale = bool(self.games or new)
                self.show_status()
                messagebox.showerror(self.t("error"), value)
            elif kind == "done":
                self.busy = False
                games, complete = value
                self.stale = not complete
                # A failed page must never erase the rest of the saved list.
                combined = {} if complete else {**self.by_id, **new}
                combined.update({g.appid: g for g in games})
                new.clear()
                for appid, game in self.extra_games.items():
                    if appid in self.priority_ids or appid not in combined:
                        combined[appid] = game
                    else:
                        self.extra_games[appid] = combined[appid]
                self.merge(combined, replace=True)
                self.inv_apps, self.inv_seen = set(), -1
                if complete:
                    self.updated = datetime.now().strftime("%Y.%m.%d. %H:%M")
                    self.save_games_cache()
                self.show_status()
        if new:
            self.merge({i: g for i, g in new.items() if i not in self.priority_ids})
        self.after(50, self.poll)

    def index_games(self):
        if self.indexed_games is not self.games:
            self.by_id = {game.appid: game for game in self.games}
            self.games = [self.by_id[i] for i in sorted(self.by_id)]
            self.indexed_games = self.games
            self.name_index.clear()

    def catalog_changed(self):
        self.index_games()
        self.game_revision += 1
        self.progress_ids = None

    def merge(self, new, reset=False, replace=False):
        self.index_games()
        changed = {i: g for i, g in new.items() if self.by_id.get(i) != g}
        removed = self.by_id.keys() - new.keys() if replace else set()
        if not changed and not removed:
            if reset:
                self.refresh(reset=True)
            return
        for i in removed:
            del self.by_id[i]
            self.name_index.pop(i, None)
        for i, game in changed.items():
            if i not in self.by_id or self.by_id[i].name != game.name:
                self.name_index.pop(i, None)
            self.by_id[i] = game
        if removed:
            self.rows.discard({str(i) for i in self.by_id})
        self.games = [self.by_id[i] for i in sorted(self.by_id)]
        self.indexed_games = self.games
        self.game_revision += 1
        if self.progress_ids is not None:
            dlc, unpriced = self.progress_ids
            for ids in (dlc, unpriced):
                ids.difference_update(removed)
                ids.difference_update(changed)
            dlc.update(i for i, g in changed.items() if g.kind == "dlc")
            unpriced.update(i for i, g in changed.items() if not g.price and not g.is_free)
        self.refresh(reset=reset, changed=None if removed else changed)

    def refresh(self, reset=False, changed=None):
        self.index_games()
        if self.search_timer is not None:
            self.after_cancel(self.search_timer)
            self.search_timer = None
            reset = True
        self.chosen = self.combo.current()
        wanted, text = self.FILTERS[self.chosen], self.search.get().strip()
        appid = app_number(text)
        phrase = search_text(text) or text.casefold()
        words = phrase.split()
        partial = (changed is not None and not reset and self.rows.pending is None
                   and len(changed) <= 400)
        if not partial:
            self.ranks = {}
            order, reverse = self.sort or (None if text else "appid", False)
            for column, _ in self.COLUMNS:
                label = "AppID" if column == "appid" else self.t(column)
                suffix = (" ▼" if reverse else " ▲") if column == order else ""
                self.tree.heading(column, text=label + suffix)
        records = changed if partial else self.by_id
        games = records.values() if partial else self.games
        if appid is not None:
            games = [records[appid]] if appid in records else []
        rows = {}
        labels = {key: self.t(key) for key in (*KIND_COLORS, "owned", "missing", "bundle")}
        statuses = {OWNED: labels["owned"], MISSING: labels["missing"], UNKNOWN: "?"}
        for g in games:
            if wanted in KIND_COLORS and g.kind != wanted:
                continue
            state = status_of(g, self.owned)
            if (wanted == "owned" and state != OWNED) or (wanted == "missing" and state != MISSING):
                continue
            key = str(g.appid)
            if text and appid is None:
                title = self.name_index.get(g.appid)
                if title is None:
                    title = self.name_index[g.appid] = search_text(g.name)
                rank = title_rank(title, phrase, words)
                if rank is None and g.appid in self.parents:
                    if title_rank(search_text(self.display_name(g)), phrase, words) is not None:
                        rank = 4
                if rank is None:
                    continue
                self.ranks[key] = (rank, g.kind == "dlc", len(title), title, g.appid)
            price = labels["free"] if g.is_free else g.price or (labels["bundle"] if g.appid in self.bundles else "-")
            cells = (key, self.display_name(g), labels[g.kind], price, g.original_display,
                     statuses[state], str(g.release or "-"))
            rows[key] = (cells, (g.kind,))

        # In the default view, insert only the page's new rows at their numeric
        # positions. For a custom order, reuse existing values for untouched rows.
        if partial:
            affected = {str(i) for i in changed} & self.rows.attached
            if not rows and not affected:
                self.update_count(len(self.rows.visible))
                return
            if not self.sort and not text:
                rows.update({k: None for k in affected - rows.keys()})
                self.rows.patch_sorted(rows)
                self.update_count(len(self.rows.visible))
                return
            rows = {**{k: self.rows.items[k] for k in self.rows.visible if k not in affected}, **rows}
        if self.sort:
            column, reverse = self.sort
            col = next(i for i, (name, _) in enumerate(self.COLUMNS) if name == column)

            def value(item):
                cell = item[1][0][col]
                if column == "appid":
                    return int(cell)
                if column in ("price", "original"):
                    return 0 if cell == labels["free"] else parse_price(cell)
                return cell.casefold()

            rows = dict(sort_missing_last(rows.items(), value, reverse))
        elif text and appid is None:
            rows = {key: rows[key] for key in sorted(rows, key=self.ranks.get)}
        self.rows.show(rows, reset=reset)
        self.update_count(len(rows))
        state = self.lookup_state
        if state == "lookup_found" and not rows:
            state = "lookup_hidden"
        self.lookup_info.configure(text=self.t(state) if state else
                                   self.t("lookup_prompt") if text and not rows else "")
        self.lookup_button.configure(state="disabled" if state == "lookup_busy" else "normal")

    def update_count(self, shown):
        total = len(self.games)
        amount = str(total) if total == shown else f"{shown} / {total}"
        self.count_text.set(f"{self.t('games')}: {amount}")

    def sort_by(self, column):
        if column == "appid":
            searching = bool(self.search.get().strip())
            ascending = self.sort == ("appid", False) or (self.sort is None and not searching)
            self.sort = ("appid", ascending) if searching or ascending else None
        else:
            self.sort = (column, bool(self.sort and self.sort[0] == column and not self.sort[1]))
        self.refresh(reset=True)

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
