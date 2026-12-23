# -*- coding: utf-8 -*-
"""Raktár fül: Steam-tárgyak, ikonok, piaci árak (EUR), raktárérték."""
import hashlib, io, json, os, re, threading, time, tkinter as tk, webbrowser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime
from tkinter import ttk
from urllib.parse import quote
import requests
from paths import DATA
from PIL import Image, ImageTk

GAMES = {"Counter-Strike 2": (730, 2), "Dota 2": (570, 2), "Team Fortress 2": (440, 2),
         "Rust": (252490, 2), "PUBG": (578080, 2), "Steam": (753, 6)}
ICON_URL = "https://community.cloudflare.steamstatic.com/economy/image/{}/32fx32f"
CACHE = DATA / "raktar_cache.json"
ICON_DIR = CACHE.parent / "ikon_cache"
PRICE_GAP, PRICE_AGE, BLOCKED_WAIT, RELOAD = 3.5, 60, 300, 300  # másodperc


def now():
    return datetime.now().strftime("%Y.%m.%d. %H:%M")


def parse_price(text):
    """'1.234,56€' -> 1234.56; '1,--€' -> 1.0; hiányzó ár -> None."""
    if not re.search(r"\d", text or ""):
        return None
    s = re.sub(r"[^\d.,]", "", text.replace("--", "00")).strip(".,")
    m = re.fullmatch(r"(.*?)(?:[.,](\d\d))?", s)
    whole = re.sub(r"\D", "", m.group(1))
    return int(whole) + int(m.group(2) or 0) / 100 if whole else None


def parse_items(pages):
    """A lapokból {kulcs: tárgy}; az azonos nevű tárgyak darabszáma összeadódik."""
    items = {}
    for data in pages:
        desc = {(d["classid"], d["instanceid"]): d for d in data.get("descriptions", [])}
        for asset in data.get("assets", []):
            d = desc.get((asset["classid"], asset["instanceid"]))
            if not d:
                continue
            key = d.get("market_hash_name") or d.get("name", "?")
            category = next((t.get("localized_tag_name") for t in d.get("tags", [])
                             if t.get("category") in ("Type", "item_class")), d.get("type", ""))
            item = items.setdefault(key, {"name": d.get("market_name") or d.get("name") or key, "count": 0,
                                          "category": category or "-", "icon": d.get("icon_url", ""),
                                          "market": bool(d.get("marketable"))})
            item["count"] += int(asset.get("amount", 1))
    return items


class Inventory:
    """Az adatok; túléli az ablak újraépítését (nyelv- és témaváltás)."""
    def __init__(self, *, offline_test=False):
        self.session = requests.Session()
        self.items, self.icons, self.prices = {}, {}, {}   # prices: (appid, név) -> (ár, idő)
        self.appid, self.context, self.steamid, self.profile = 730, 2, "", ""
        self.updated, self.price_updated, self.error, self.price_error = "", "", "", ""
        self.busy, self.version, self.loaded = False, 0, 0.0
        self.step = 0
        self.paused = lambda: False
        self.save_lock, self.saved = threading.Lock(), time.time()
        self.all = {}
        self.restore()
        if self.items:
            self.all.setdefault(self.appid, self.items)
        if offline_test:
            return
        threading.Thread(target=self.bulk_loop, daemon=True).start()
        threading.Thread(target=self.price_loop, daemon=True).start()

    def restore(self):
        """Az előző futás adatai: azonnal láthatók, a frissítés a háttérben jön."""
        try:
            d = json.loads(CACHE.read_text(encoding="utf-8"))
            prices = {(a, n): (p, t, *(s or ["Steam"])) for a, n, p, t, *s in d["prices"]}
            self.all = {int(a): i for a, i in d.get("all", {}).items()}
            for name in ("items", "appid", "context", "steamid", "profile", "updated", "price_updated"):
                setattr(self, name, d[name])
            self.prices = prices
        except (OSError, ValueError, KeyError, TypeError):
            return
        for item in self.items.values():
            self.read_icon(item["icon"])

    def save(self):
        with self.save_lock:
            data = {n: getattr(self, n) for n in
                    ("items", "appid", "context", "steamid", "profile", "updated", "price_updated")}
            data["all"] = dict(self.all)
            data["prices"] = [(a, n, *v) for (a, n), v in list(self.prices.items())]
            try:
                temp = CACHE.with_suffix(".tmp")
                temp.write_text(json.dumps(data), encoding="utf-8")
                os.replace(temp, CACHE)
                self.saved = time.time()
            except OSError:
                pass

    @staticmethod
    def icon_path(icon):
        return ICON_DIR / (hashlib.sha1(icon.encode()).hexdigest() + ".png")

    def read_icon(self, icon):
        try:
            with Image.open(self.icon_path(icon)) as img:
                self.icons[icon] = img.convert("RGBA")
        except OSError:
            pass

    def fetch_icon(self, icon):
        self.read_icon(icon)
        if icon not in self.icons:
            try:
                r = self.session.get(ICON_URL.format(icon), timeout=15)
                r.raise_for_status()
                img = Image.open(io.BytesIO(r.content)).convert("RGBA").resize((24, 24))
                self.icons[icon] = img
                ICON_DIR.mkdir(exist_ok=True)
                img.save(self.icon_path(icon))
            except (requests.RequestException, OSError):
                return
        self.version += 1

    def resolve(self, profile):
        text = profile.strip().strip('"')
        m = re.search(r"(?<!\d)(7656119\d{10})(?!\d)", text)
        if m:
            return m.group(1)
        m = re.search(r"steamcommunity\.com/id/([^/?#]+)", text, re.I)
        if m:
            r = self.session.get(f"https://steamcommunity.com/id/{quote(m.group(1))}?xml=1", timeout=30)
            found = re.search(r"<steamID64>(\d{17})</steamID64>", r.text)
            if found:
                return found.group(1)
        raise ValueError("bad_profile")

    def load(self, profile, game=None):
        if self.busy or time.time() - self.loaded < 10:
            return
        self.busy, self.version = True, self.version + 1
        threading.Thread(target=self.fetch, args=(profile,), daemon=True).start()

    def select(self, appid):
        self.appid, self.items = appid, self.all.get(appid, {})
        self.version += 1

    def fetch_one(self, steamid, appid, context):
        pages, start = [], None
        while True:
            params = {"l": "english", "count": 2000}
            if start:
                params["start_assetid"] = start
            r = self.session.get(f"https://steamcommunity.com/inventory/{steamid}/{appid}/{context}",
                                 params=params, timeout=30)
            if r.status_code == 429:
                raise ValueError("inv_limit")
            if r.status_code in (401, 403):
                raise ValueError("inv_private")
            r.raise_for_status()
            data = r.json()
            if not isinstance(data, dict) or not data.get("success"):
                return parse_items(pages)      # nincs ilyen raktár
            pages.append(data)
            if not data.get("more_items"):
                return parse_items(pages)
            start = data["last_assetid"]
            time.sleep(2)

    def fetch(self, profile):
        """Minden játék raktára egymás után; ami megérkezett, rögtön látszik."""
        error = ""
        try:
            steamid = self.steamid if profile == self.profile else self.resolve(profile)
            if profile != self.profile:
                self.all, self.items = {}, {}
            self.steamid, self.profile = steamid, profile
            for self.step, (appid, context) in enumerate(GAMES.values()):
                try:
                    found = self.fetch_one(steamid, appid, context)
                    self.all[appid] = found
                    if appid == self.appid or not self.items:
                        self.select(appid if found else self.appid)
                    self.updated = now()
                    self.version += 1
                    threading.Thread(target=self.icons_for, args=(found,), daemon=True).start()
                except ValueError as exc:
                    error = str(exc) if str(exc) in ("inv_private", "inv_limit") else "inv_failed"
                    if error == "inv_limit":
                        break
                except (requests.RequestException, KeyError):
                    error = "inv_failed"       # a korábbi adatok megmaradnak
                time.sleep(3)
            if not self.items:
                self.select(next((a for a, i in self.all.items() if i), self.appid))
            self.save()
        except (ValueError, requests.RequestException):
            error = "bad_profile"
        self.error, self.busy, self.loaded = error, False, time.time()
        self.version += 1

    def icons_for(self, items):
        missing = {i["icon"] for i in items.values() if i["icon"] and i["icon"] not in self.icons}
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(self.fetch_icon, missing))

    def bulk_prices(self, appid):
        """Teljes árlisták egy-egy kéréssel: Skinport, majd (csak CS2) Market.CSGO."""
        names = set(self.all.get(appid, {}))
        sources = [("Skinport", "https://api.skinport.com/v1/items",
                    {"app_id": appid, "currency": "EUR"}, "min_price")]
        if appid == 730:
            sources.append(("Market.CSGO", "https://market.csgo.com/api/v2/prices/EUR.json", {}, "price"))
        for source, url, params, field in sources:
            if appid == 753 or not names:
                break
            try:
                r = self.session.get(url, params=params, headers={"Accept-Encoding": "br"}, timeout=40)
                r.raise_for_status()
                data = r.json()
                for row in data if isinstance(data, list) else data["items"]:
                    name = row.get("market_hash_name")
                    if name in names and row.get(field) is not None:
                        self.prices[(appid, name)] = (float(row[field]), time.time(), source)
                        names.discard(name)
                        self.price_updated = now()
                self.version += 1
            except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
                self.price_error = "price_failed"

    def bulk_loop(self):
        done = {}
        while True:
            for appid, items in list(self.all.items()):
                if items and time.time() - done.get(appid, 0) >= 300:
                    done[appid] = time.time()
                    self.bulk_prices(appid)
            time.sleep(1)

    def next_price(self):
        """Steam: csak ami a listákból hiányzik; előbb a kiválasztott játék."""
        keys = [(a, n) for a, items in list(self.all.items()) for n, i in items.items() if i["market"]]
        old = lambda k: self.prices.get(k, (None, 0, "Steam"))
        due = [k for k in keys if old(k)[2] == "Steam" and time.time() - old(k)[1] >= PRICE_AGE]
        return min(due, key=lambda k: (k[0] != self.appid, old(k)[1]), default=None)

    def fetch_price(self, key):
        """Visszaadja, hány másodpercet kell várni a következő kérésig."""
        try:
            r = self.session.get("https://steamcommunity.com/market/priceoverview/", timeout=20,
                                 params={"appid": key[0], "currency": 3, "market_hash_name": key[1]})
            if r.status_code == 429:
                self.price_error, self.version = "price_limit", self.version + 1
                return BLOCKED_WAIT
            r.raise_for_status()
            data = r.json()
            if not data.get("success"):
                raise ValueError
            price = parse_price(data.get("lowest_price") or data.get("median_price"))
            self.prices[key] = (price, time.time(), "Steam")
            self.price_updated, self.price_error = now(), ""
        except (requests.RequestException, ValueError, AttributeError):
            self.prices[key] = (self.prices.get(key, (None, 0))[0], time.time(), "Steam")
            self.price_error = "price_failed"
        self.version += 1
        return PRICE_GAP

    def price_loop(self):
        while True:
            key = None if self.paused() else self.next_price()
            wait = self.fetch_price(key) if key else 1
            if key and time.time() - self.saved >= 30:
                self.save()
            time.sleep(wait)

    def total(self):
        """(érték, árazott darab, piacképes darab)"""
        value, priced, all_ = 0.0, 0, 0
        for name, item in list(self.items.items()):
            if item["market"]:
                all_ += item["count"]
                price = self.prices.get((self.appid, name), (None, 0))[0]
                if price is not None:
                    value += price * item["count"]
                    priced += item["count"]
        return value, priced, all_


class InventoryTab(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app, self.model, t = app, app.inventory, app.t
        self.seen, self.images, self.sort = -1, {}, ("name", False)
        top = ttk.Frame(self)
        top.pack(fill="x")
        self.game = ttk.Combobox(top, state="readonly", values=list(GAMES), textvariable=app.inv_game, width=18)
        self.game.pack(side="left")
        self.game.bind("<<ComboboxSelected>>", lambda e: self.model.select(GAMES[app.inv_game.get()][0]))
        ttk.Button(top, text=t("refresh"), command=lambda: self.reload(True)).pack(side="left", padx=6)
        ttk.Checkbutton(top, text=t("auto_refresh"), variable=app.inv_auto).pack(side="left")
        ttk.Entry(top, textvariable=app.inv_search, width=20).pack(side="right")
        ttk.Label(top, text=t("filter")).pack(side="right", padx=4)
        self.category = ttk.Combobox(top, state="readonly", width=18)
        self.category.pack(side="right", padx=6)
        self.category.bind("<<ComboboxSelected>>", lambda e: self.render())
        self.info = ttk.Label(self, padding=(0, 6), justify="left")
        self.info.pack(side="bottom", fill="x")
        columns = (("category", 150), ("count", 70), ("price", 100), ("value", 100), ("source", 100))
        self.tree = ttk.Treeview(self, columns=[c for c, _ in columns], style="Inv.Treeview")
        ttk.Style(self).configure("Inv.Treeview", rowheight=28)
        for col, width, label in [("#0", 340, "name")] + [(c, w, c) for c, w in columns]:
            key = "name" if col == "#0" else col
            self.tree.heading(col, text=t(label), command=lambda k=key: self.sort_by(k))
            self.tree.column(col, width=width, stretch=col == "#0")
        scroll = ttk.Scrollbar(self, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y", pady=(8, 0))
        self.tree.pack(fill="both", expand=True, pady=(8, 0))
        self.tree.bind("<Double-1>", self.open_market)
        self.trace = app.inv_search.trace_add("write", lambda *_: self.render())
        self.bind("<Destroy>", self.on_destroy)
        self.tick()

    def on_destroy(self, event):
        if event.widget is self and self.trace:
            self.app.inv_search.trace_remove("write", self.trace)
            self.trace = None

    def reload(self, manual=False):
        profile = self.app.profile.get().strip()
        if profile:
            self.app.remember_profile(profile)
            self.model.load(profile, self.app.inv_game.get())
        elif manual:
            self.model.error, self.model.version = "bad_profile", self.model.version + 1

    def sort_by(self, key):
        self.sort = (key, self.sort[0] == key and not self.sort[1])
        self.render()

    def tick(self):
        m = self.model
        if self.app.inv_auto.get() and m.steamid and time.time() - m.loaded >= RELOAD:
            self.reload()
        if m.version != self.seen:
            self.seen = m.version
            self.render()
        self.after(500, self.tick)

    def render(self):
        m, t = self.model, self.app.t
        owned = [n for n, v in GAMES.items() if m.all.get(v[0])]
        self.game.configure(values=owned)
        current = next((n for n, v in GAMES.items() if v[0] == m.appid), "")
        self.app.inv_game.set(current if current in owned else "")
        categories = [t("all")] + sorted({i["category"] for i in list(m.items.values())})
        chosen = self.app.inv_category if self.app.inv_category in categories else categories[0]
        if self.category.get() and self.category.get() in categories:
            chosen = self.category.get()
        self.app.inv_category = chosen
        self.category.configure(values=categories)
        self.category.set(chosen)
        text, rows = self.app.inv_search.get().casefold(), []
        for name, i in list(m.items.items()):
            if text not in i["name"].casefold() or chosen not in (categories[0], i["category"]):
                continue
            price = m.prices.get((m.appid, name), (None, 0))[0] if i["market"] else None
            rows.append(dict(i, key=name, price=price, source=m.prices.get((m.appid, name), (0, 0, "-"))[2] if price is not None else "-",
                             value=None if price is None else price * i["count"]))
        key, reverse = self.sort
        known = [r for r in rows if r[key] is not None]     # ár nélküliek mindig a végén
        known.sort(key=lambda r: r[key].casefold() if isinstance(r[key], str) else r[key], reverse=reverse)
        top, selected = self.tree.yview()[0], self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        money = lambda v: "-" if v is None else f"{v:,.2f} €"
        for r in known + [r for r in rows if r[key] is None]:
            icon = r["icon"]
            if icon in m.icons and icon not in self.images:
                self.images[icon] = ImageTk.PhotoImage(m.icons[icon], master=self)
            self.tree.insert("", "end", iid=r["key"], text=r["name"], image=self.images.get(icon, ""),
                             values=(r["category"], r["count"], money(r["price"]), money(r["value"]), r["source"]))
        self.tree.selection_set([s for s in selected if self.tree.exists(s)])
        self.tree.yview_moveto(top)
        value, priced, total = m.total()
        lines = [f"{t('total_value')}: {money(value)}  ({t('priced')}: {priced}/{total})",
                 f"{t('updated')}: {m.updated or '-'}   |   {t('price_updated')}: {m.price_updated or '-'}"]
        notes = [t("loading")] if m.busy else []
        notes += [t(e) for e in (m.error, m.price_error) if e]
        self.info.configure(text="\n".join(lines + (["  |  ".join(notes)] if notes else [])))

    def open_market(self, event):
        name = self.tree.identify_row(event.y)
        if name and self.model.items.get(name, {}).get("market"):
            webbrowser.open(f"https://steamcommunity.com/market/listings/{self.model.appid}/{quote(name)}")
