"""Offline tests. Run with python -m unittest discover -s tests from the project root."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import steam_game_collector as sgc
import inventory
from ownership_tree import OWNED_COLOR, MISSING_COLOR


class LibraryTests(unittest.TestCase):
    def test_api_does_not_mark_everything_missing_on_failure(self):
        for response in [{}, {"games": []}, {"games": [{}]},
                         {"game_count": 2, "games": [{"appid": 33}]}]:
            with patch.object(sgc, "request_json", return_value={"response": response}):
                with self.assertRaises(sgc.CollectorError):
                    sgc.get_owned(None, "", "")
        with patch.object(sgc, "request_json", return_value={
                "response": {"game_count": 1, "games": [{"appid": 33}]}}):
            self.assertEqual(sgc.get_owned(None, "", ""), {33})

    def test_search_uses_all_free_pages_and_normal_limits(self):
        calls = []

        def capture(session, discounted, found, pages, free, dlc):
            calls.append((discounted, pages, free, dlc))
            found[1] = sgc.Game(1, "Game", "")

        with patch.object(sgc, "search_free", capture), patch.object(sgc, "save_cache") as save:
            sgc.search_all(True)
            save.assert_called_once()
        self.assertEqual(calls, [(True, None, True, False), (True, 10, False, False),
                                 (True, 10, False, True), (False, 10, True, True),
                                 (False, None, True, False)])

    def test_excel_cells(self):
        games = [sgc.Game(1, "Alpha", ""), sgc.Game(2, "Beta", "")]
        book = sgc.build_workbook(games, {1}, "Test")
        for row, color in [(2, OWNED_COLOR), (3, MISSING_COLOR)]:
            border = book.worksheets[1].cell(row, 4).border
            for side in (border.left, border.top, border.bottom, border.right):
                self.assertEqual(side.color.rgb, "FF" + color[1:])


@unittest.skipUnless(sys.platform == "win32" or os.environ.get("DISPLAY"), "Requires Tk display")
class WindowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name)
        for module, name in [(sgc, "GAMES_CACHE"), (sgc, "DLC_CACHE"), (sgc, "CONFIG_PATH"),
                             (inventory, "CACHE"), (sgc, "PROGRESS")]:
            target = None if name == "PROGRESS" else path / (name + ".json")
            setting = patch.object(module, name, target)
            setting.start()
            self.addCleanup(setting.stop)
        self.app = app = sgc.App(offline_test=True)
        self.addCleanup(self.close_window)
        app.geometry("1060x506+20000+20000")
        app.attributes("-alpha", 0.0)
        app.profile.set("profile-a")
        app.games = [sgc.Game(i, f"Game {i:03d}", "") for i in range(1, 151)]
        app.owned = set(range(1, 151, 2))
        app.cfg["language"] = "en"
        app.build()
        app.deiconify()
        app.update()

    def close_window(self):
        for token in self.app.tk.call("after", "info"):
            self.app.tk.call("after", "cancel", token)
        self.app.destroy()

    def check_cells(self):
        tree = self.app.tree
        self.app.update()
        cells = [badge for badge in tree.badges if badge.winfo_ismapped()]
        self.assertTrue(cells)
        for badge in cells:
            row = tree.identify_row(badge.winfo_y() + 4)
            x, y, w, h = tree.bbox(row, "status")
            self.assertEqual((badge.winfo_x(), badge.winfo_y()), (x+4, y+2))
            self.assertEqual(badge.winfo_width(), w-8)
            self.assertEqual(badge.cget("text"), tree.set(row, "status"))
            expected = OWNED_COLOR if int(row) % 2 else MISSING_COLOR
            self.assertEqual(badge.cget("highlightbackground"), expected)

    def test_sort_scroll_resize_select_and_filter(self):
        app = self.app
        self.check_cells()
        app.tree.yview_moveto(0.55)
        self.check_cells()
        app.sort_by("status")
        self.check_cells()
        app.geometry("1140x540+20000+20000")
        self.check_cells()
        app.tree.selection_set(app.tree.identify_row(app.tree.badges[1].winfo_y() + 4))
        self.check_cells()
        for key in ["owned", "missing"]:
            app.combo.current(app.FILTERS.index(key))
            app.refresh()
            self.check_cells()
            self.assertEqual(len(app.tree.get_children()), 75)
            self.assertTrue(all(app.tree.set(i, "status") == app.t(key) for i in app.tree.get_children()))
        app.search.set("not a game")
        app.update()
        self.assertFalse(any(b.winfo_ismapped() for b in app.tree.badges))

    def test_click_through(self):
        tree = self.app.tree
        badge = tree.badges[0]
        with patch.object(sgc.webbrowser, "open") as opened:
            for tick in (2100, 2250):
                badge.event_generate("<ButtonPress-1>", x=10, y=8, time=tick)
                badge.event_generate("<ButtonRelease-1>", x=10, y=8, time=tick+40)
            self.app.update()
            self.assertEqual(tree.selection(), ("1",))
            opened.assert_called_once_with("https://store.steampowered.com/app/1/")
        before = tree.yview()
        badge.event_generate("<MouseWheel>", x=5, y=5, delta=-120, time=2550)
        self.app.update()
        self.assertNotEqual(before, tree.yview())
        self.check_cells()

    def test_profile_change_ignores_outdated_results(self):
        app = self.app
        previous = app.library_request
        app.profile.set("profile-b")
        app.events.put(("owned", (previous, {1, 2})))
        app.poll()
        app.update()
        self.assertIsNone(app.owned)
        self.assertEqual(app.tree.set("1", "status"), "?")
        self.assertFalse(any(b.winfo_ismapped() for b in app.tree.badges))
        app.events.put(("owned", (app.library_request, {2})))
        app.events.put(("done", (app.games, True)))
        app.poll()
        self.assertEqual(app.tree.set("1", "status"), "Not owned")
        self.assertEqual(app.tree.set("2", "status"), "Owned")
        app.inventory.profile = app.profile.get()
        app.inventory.all[730] = {"item": {}}
        app.inventory.version += 1
        app.poll()
        self.assertEqual(app.tree.set("730", "status"), "Not owned")
        app.profile.set("profile-a")
        app.load_games_cache()
        self.assertIsNone(app.owned)

    def test_languages_and_themes(self):
        for theme in ("light", "dark"):
            for lang, labels in sgc.LANGS.items():
                self.assertNotIn("quick", labels)
                self.app.cfg.update(language=lang, theme=theme)
                self.app.build()
                self.check_cells()


if __name__ == "__main__":
    unittest.main()
