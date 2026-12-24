# -*- coding: utf-8 -*-
"""Szezonális vásár füle. Időpontok: Valve Steamworks naptára (2026.12.22-én, másodlagos forrásokból ellenőrizve)."""
import webbrowser
from datetime import datetime, timezone
from tkinter import ttk
from inventory import parse_price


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
        cols = (("name", 420), ("discount", 90), ("price", 110), ("original", 110))
        self.tree = ttk.Treeview(self, columns=[c for c, _ in cols], show="headings")
        for c, w in cols:
            self.tree.heading(c, text=app.t(c))
            self.tree.column(c, width=w, stretch=c == "name")
        scroll = ttk.Scrollbar(self, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True, pady=(8, 0))
        self.tree.bind("<Double-1>", self.open_store)
        self.tick()

    def tick(self):
        if active_sale() != self.sale:
            return self.app.after_idle(self.app.build)
        deals = [g for g in self.app.games if g.original]
        state = (len(deals), self.app.updated)
        if state != self.seen:
            self.seen, top = state, self.tree.yview()[0]
            self.tree.delete(*self.tree.get_children())
            for g in sorted(deals, key=lambda g: g.name.casefold()):
                old, new = parse_price(g.original), parse_price(g.price)
                if g.is_free:
                    new = 0
                pct = f"-{round(100 - new / old * 100)}%" if old and new is not None else "-"
                self.tree.insert("", "end", iid=str(g.appid), values=(
                    g.name, pct, self.app.t("free") if g.is_free else g.price, g.original_display))
            self.tree.yview_moveto(top)
        self.after(3000, self.tick)

    def open_store(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            webbrowser.open(f"https://store.steampowered.com/app/{item}/")
