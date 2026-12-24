# -*- coding: utf-8 -*-
"""Szezonális vásár füle. Időpontok: Valve Steamworks naptára (2026.12.22-én, másodlagos forrásokból ellenőrizve)."""
import webbrowser
from datetime import datetime, timezone
from tkinter import ttk
from inventory import parse_price
from ownership_tree import TableRows, sort_missing_last


def _utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


SALES = [("winter_sale", _utc(2026, 12, 17, 18), _utc(2027, 1, 4, 18)),
         ("spring_sale", _utc(2027, 3, 18, 17), _utc(2027, 3, 25, 17)),
         ("summer_sale", _utc(2027, 6, 24, 17), _utc(2027, 7, 8, 17))]   # az őszi 2027 még nincs meghirdetve


def active_sale():
    now = datetime.now(timezone.utc)
    return next((s for s in SALES if s[1] <= now < s[2]), None)


def local(d):
    return d.astimezone().strftime("%Y.%m.%d. %H:%M")


def no_sale_text(t):
    upcoming = next((s for s in SALES if s[1] > datetime.now(timezone.utc)), None)
    nxt = f"{t(upcoming[0])}: {local(upcoming[1])}" if upcoming else t("unknown_date")
    return f"{t('no_sale')}\n{t('next_sale')}: {nxt}"


class SaleTab(ttk.Frame):
    def __init__(self, parent, app, sale):
        super().__init__(parent, padding=8)
        self.app, self.sale, self.seen = app, sale, None
        ttk.Label(self, text=f"{app.t(sale[0])}: {local(sale[1])} – {local(sale[2])}  ({app.t('ends')})").pack(anchor="w")
        self.sort = ("name", False)
        cols = (("name", 420), ("discount", 110), ("price", 110), ("original", 130))
        self.tree = ttk.Treeview(self, columns=[c for c, _ in cols], show="headings")
        self.rows = TableRows(self.tree)
        for c, w in cols:
            self.tree.heading(c, text=app.t(c), command=lambda col=c: self.sort_by(col))
            self.tree.column(c, width=w, stretch=c == "name")
        scroll = ttk.Scrollbar(self, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True, pady=(8, 0))
        self.tree.bind("<Double-1>", self.open_store)
        self.bind("<Map>", self.sync, add="+")
        self.tick()

    def tick(self):
        if active_sale() != self.sale:
            return self.app.after_idle(self.app.build)
        if self.seen is None or self.winfo_ismapped():
            self.sync()
        self.after(1000, self.tick)

    def sync(self, *_):
        if self.app.game_revision != self.seen:
            self.seen = self.app.game_revision
            self.render()

    def sort_by(self, column):
        current, reverse = self.sort
        self.sort = (column, not reverse if current == column else column == "discount")
        self.render(reset=True)

    def render(self, reset=False):
        column, reverse = self.sort
        for key in self.tree["columns"]:
            arrow = (" ▼" if reverse else " ▲") if key == column else ""
            self.tree.heading(key, text=self.app.t(key) + arrow)
        deals = []
        free = self.app.t("free")
        for g in self.app.games:
            if not g.original:
                continue
            old = parse_price(g.original)
            new = 0 if g.is_free else parse_price(g.price)
            discount = round(100 - new / old * 100) if old and new is not None else None
            numeric = {"name": g.name.casefold(), "discount": discount, "price": new, "original": old}
            values = (g.name, f"-{discount}%" if discount is not None else "-",
                      free if g.is_free else g.price or "-", g.original_display)
            deals.append((numeric[column], str(g.appid), values))
        ordered = sort_missing_last(deals, lambda entry: entry[0], reverse)
        rows = {key: (values, ()) for _, key, values in ordered}
        self.rows.discard(rows.keys())
        self.rows.show(rows, reset=reset)

    def open_store(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            webbrowser.open(f"https://store.steampowered.com/app/{item}/")
