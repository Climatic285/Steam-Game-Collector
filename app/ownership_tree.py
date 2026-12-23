"""Könyvtárállapot a Játékok táblázatban, a sorok típusszínétől függetlenül."""
import tkinter as tk
from tkinter import ttk

OWNED_COLOR = "#13713D"
MISSING_COLOR = "#BB2534"


class OwnershipTree(ttk.Treeview):
    """A Treeview soronként színez. Csak a látható állapotcellákra teszünk keretet."""

    def __init__(self, parent, *, owned, missing, open_game, **options):
        super().__init__(parent, **options)
        self.open_game = open_game
        self.colors = {owned: (OWNED_COLOR, "#F2FFF6"), missing: (MISSING_COLOR, "#FFF5F5")}
        self.badges = []
        self.pending = None
        for event in ("<Map>", "<Configure>", "<B1-Motion>", "<ButtonRelease-1>"):
            self.bind(event, self.schedule_borders, add="+")

    def attach_scrollbar(self, scroll):
        def moved(first, last):
            scroll.set(first, last)
            self.schedule_borders()

        self.configure(yscrollcommand=moved, xscrollcommand=self.schedule_borders)

    def schedule_borders(self, *_):
        if self.pending is None:
            self.pending = self.after_idle(self.draw_borders)

    def _select_badge(self, event):
        row = event.widget.row
        self.focus_set()
        if event.state & 0x0001 and self.focus():
            items = self.get_children()
            start, end = sorted((self.index(self.focus()), self.index(row)))
            self.selection_set(items[start:end + 1])
        elif event.state & 0x0004:
            self.selection_toggle(row)
            self.focus(row)
        else:
            self.selection_set(row)
            self.focus(row)
        return "break"

    def _new_badge(self):
        label = tk.Label(self, font="TkDefaultFont", borderwidth=0, highlightthickness=2,
                         padx=0, pady=0, anchor="center", takefocus=False)
        label.bind("<Button-1>", self._select_badge)
        label.bind("<Double-1>", lambda e: self.open_game(e.widget.row))
        label.bind("<MouseWheel>", lambda e: self.event_generate("<MouseWheel>", delta=e.delta, state=e.state))
        if self.tk.call("tk", "windowingsystem") == "x11":
            label.bind("<Button-4>", lambda e: self.yview_scroll(-3, "units"))
            label.bind("<Button-5>", lambda e: self.yview_scroll(3, "units"))
        return label

    def destroy(self):
        if self.pending is not None:
            self.after_cancel(self.pending)
            self.pending = None
        super().destroy()

    def draw_borders(self):
        self.pending = None
        height = self.winfo_height()
        item = ""
        if self.winfo_ismapped():
            for y in range(1, min(height, 128), 4):
                item = self.identify_row(y)
                if item:
                    break
        count = 0
        while item:
            box = self.bbox(item, "status")
            if not box or box[1] >= height:
                break
            x, y, width, row_height = box
            value = self.set(item, "status")
            if value in self.colors and width > 10:
                if count == len(self.badges):
                    self.badges.append(self._new_badge())
                label = self.badges[count]
                label.row = item
                color, bg = self.colors[value]
                label.configure(text=value, foreground=color, background=bg,
                                highlightbackground=color, highlightcolor=color)
                label.place(x=x + 4, y=y + 2, width=width - 8, height=row_height - 4)
                count += 1
            item = self.next(item)
        for label in self.badges[count:]:
            label.place_forget()
