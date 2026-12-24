"""Könyvtárállapot a Játékok táblázatban, a sorok típusszínétől függetlenül."""
import tkinter as tk
from bisect import bisect_left
from time import perf_counter
from tkinter import ttk

OWNED_COLOR = "#13713D"
MISSING_COLOR = "#BB2534"


class TableRows:
    """Keep Tk items across filters and render large changes in short batches."""

    def __init__(self, tree):
        self.tree = tree
        self.items = {}
        self.visible = []
        self.attached = set()
        self.pending = None
        tree.bind("<Destroy>", self.cancel, add="+")

    def cancel(self, *_):
        if self.pending is not None:
            self.tree.after_cancel(self.pending)
            self.pending = None

    def discard(self, ids):
        removed = self.items.keys() - ids
        if removed:
            self.cancel()
            self.tree.delete(*removed)
            self.visible = [key for key in self.visible if key not in removed]
            self.attached.difference_update(removed)
            for key in removed:
                del self.items[key]

    def patch_sorted(self, changes):
        """Insert or update one page in numeric AppID order, preserving the top row."""
        tree = self.tree
        top = round(tree.yview()[0] * len(self.visible))
        anchor = self.visible[top] if 0 < top < len(self.visible) else None
        moved = False
        for key in sorted(changes, key=int):
            row = changes[key]
            attached = key in self.attached
            if row is None:
                if attached:
                    tree.detach(key)
                    self.attached.remove(key)
                    self.visible.pop(bisect_left(self.visible, int(key), key=int))
                    moved = True
                continue
            values, tags = row
            if not attached:
                index = bisect_left(self.visible, int(key), key=int)
                self.visible.insert(index, key)
                self.attached.add(key)
                if key in self.items:
                    tree.move(key, "", index)
                else:
                    tree.tk.call(str(tree), "insert", "", index, "-id", key, "-values", values, "-tags", tags)
                    self.items[key] = row
                moved = True
            if self.items[key] != row:
                tree.tk.call(str(tree), "item", key, "-values", values, "-tags", tags)
                self.items[key] = row
        if moved and anchor in self.attached:
            tree.yview_moveto(bisect_left(self.visible, int(anchor), key=int) / len(self.visible))
        tree.schedule_borders()

    def show(self, rows, *, reset=False):
        tree = self.tree
        interrupted = self.pending is not None
        self.cancel()
        top = 0 if reset else tree.yview()[0]
        # set_children detaches filtered items. Reattaching them costs one Tk call.
        ids = list(rows)
        changes = iter((key, row) for key, row in rows.items() if self.items.get(key) != row)
        first_fill = not self.items
        call, widget = tree.tk.call, str(tree)

        def chunk():
            self.pending = None
            deadline = perf_counter() + 0.015
            for key, row in changes:
                values, tags = row
                if key in self.items:
                    call(widget, "item", key, "-values", values, "-tags", tags)
                else:
                    call(widget, "insert", "", "end", "-id", key, "-values", values, "-tags", tags)
                self.items[key] = row
                if len(ids) > 400 and perf_counter() >= deadline:
                    self.pending = tree.after(1, chunk)
                    return
            if not first_fill and (interrupted or self.visible != ids):
                tree.set_children("", *ids)
            if reset or self.visible != ids:
                tree.yview_moveto(top)
            self.visible = ids
            self.attached = set(ids)
            if hasattr(tree, "schedule_borders"):
                tree.schedule_borders()

        chunk()


def sort_missing_last(items, key, reverse=False):
    """Sort numeric values without moving unknown prices ahead of real ones."""
    known, unknown = [], []
    for item in items:
        value = key(item)
        if value is None:
            unknown.append(item)
        else:
            known.append((value, item))
    known.sort(key=lambda pair: pair[0], reverse=reverse)
    return [item for _, item in known] + unknown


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
