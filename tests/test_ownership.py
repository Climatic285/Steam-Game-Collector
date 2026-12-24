"""Offline tests. Run with python -m unittest discover -s tests from the project root."""
import json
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
    def test_api_query_and_inconsistent_snapshots(self):
        steamid = "76561190000000001"
        with patch.object(sgc, "request_json", return_value={"response": {
                "game_count": 1, "games": [{"appid": 10500}]}}) as get:
            result = sgc.get_owned(None, "test-key", steamid)
            self.assertEqual(result.steamid, steamid)
            query = json.loads(get.call_args.args[2]["input_json"])
            self.assertEqual(query["steamid"], steamid)
            self.assertTrue(query["include_played_free_games"])
            self.assertNotIn("key", query)
        for reply in [{"games": [{"appid": 1}]}, {"game_count": 1, "games": [{"appid": 1}]*2},
                      {"game_count": 1, "games": [{"appid": True}]}]:
            with patch.object(sgc, "request_json", return_value={"response": reply}):
                with self.assertRaises(sgc.CollectorError):
                    sgc.get_owned(None, "", steamid)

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
        games = [sgc.Game(1, "Alpha", ""), sgc.Game(2, "Beta", "", kind="paid")]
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
        app.games = [sgc.Game(i, f"Game {i:03d}", "", kind="paid") for i in range(1, 151)]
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
        self.assertEqual(app.tree.set("730", "status"), "?")
        app.profile.set("profile-a")
        app.load_games_cache()
        self.assertIsNone(app.owned)

    def test_auto_refresh_and_key_lifetime(self):
        a = self.app
        a.profile.set("76561190000000001")
        secret = "1a" * 16
        a.key.set(secret)
        a.busy = True
        with patch.object(sgc.threading, "Thread") as thread:
            a.start()
            self.assertEqual(thread.call_count, 1)
            self.assertFalse(a.key.get())
            request = a.library_request
            a.request_library()
            self.assertEqual(thread.call_count, 1)
            with patch.object(a, "after", wraps=a.after) as after:
                a.library_result("owned", (request, {1, 3}))
                after.assert_any_call(300000, a.request_library)
            self.assertEqual(a.tree.set("2", "status"), "Not owned")
            a.start()
            self.assertEqual(thread.call_count, 2)
            self.assertEqual(thread.call_args.kwargs["args"][0], secret)
            a.library_result("owned", (a.library_request, {1, 2, 3}))
            self.assertEqual(a.tree.set("2", "status"), "Owned")
            for file in (sgc.GAMES_CACHE, sgc.CONFIG_PATH):
                self.assertNotIn(secret, file.read_text(encoding="utf-8"))
            a.search.set("Game 003")
            a.find_game()
            self.assertEqual(thread.call_count, 4)
            stale = a.library_request
            a.profile.set("76561190000000002")
            self.assertFalse(a.library_key)
            self.assertIsNone(a.library_timer)
            a.library_result("owned", (stale, {1, 2}))
            self.assertIsNone(a.owned)

    def test_missing_title_must_be_confirmed_and_recovers(self):
        a = self.app
        a.library_key = "a"*32
        ticket = a.library_request
        a.owned = sgc.Library({1, 2})
        a.refresh()
        with patch.object(a, "after", wraps=a.after) as after:
            a.library_result("owned", (ticket, {1}))
            after.assert_any_call(15000, a.request_library)
        self.assertEqual(a.tree.set("2", "status"), "?")
        self.assertEqual(sgc.status_of(a.games[1], a.owned), sgc.UNKNOWN)
        a.library_result("owned", (ticket, {1, 2}))
        self.assertEqual(a.tree.set("2", "status"), "Owned")
        a.library_result("owned", (ticket, {1}))
        self.assertEqual(a.tree.set("2", "status"), "?")
        a.library_result("owned", (ticket, {1}))
        self.assertEqual(a.tree.set("2", "status"), "Not owned")

    def test_cache_and_errors_cannot_claim_a_title_is_missing(self):
        a = self.app
        a.owned = {1}
        a.save_games_cache()
        self.assertTrue(a.load_games_cache())
        a.refresh()
        self.assertEqual(a.tree.set("1", "status"), "Owned")
        self.assertEqual(a.tree.set("2", "status"), "?")
        a.library_key = "b"*32
        req = a.library_request
        a.library_result("owned", (req, {1, 3}))
        self.assertEqual(a.tree.set("2", "status"), "Not owned")
        with patch.object(a, "after", wraps=a.after) as after:
            a.library_result("owned_error", (req, "offline"))
            after.assert_any_call(60000, a.request_library)
        self.assertEqual(a.tree.set("1", "status"), "Owned")
        self.assertEqual(a.tree.set("2", "status"), "?")
        self.assertEqual(set(json.loads(sgc.GAMES_CACHE.read_bytes())["owned"]), {1, 3})
        a.library_result("owned_denied", (req, None))
        self.assertFalse(a.library_key)
        self.assertIsNone(a.library_timer)

    def test_free_and_dlc_omissions_are_unknown_in_table_and_export(self):
        games = [sgc.Game(1, "A", ""), sgc.Game(2, "B", "", kind="dlc"),
                 sgc.Game(3, "C", "", kind="paid")]
        a = self.app
        a.games = games
        a.owned = sgc.Library({300})
        a.refresh()
        self.assertEqual([a.tree.set(str(i), "status") for i in (1, 2, 3)], ["?", "?", "Not owned"])
        sheet = sgc.build_workbook(games, a.owned, "test").worksheets[1]
        self.assertEqual([sheet.cell(i, 4).value for i in (2, 3, 4)],
                         [sgc.UNKNOWN, sgc.UNKNOWN, sgc.MISSING])
        a.library_result("owned", (a.library_request, {1, 2, 3, 300}))
        self.assertTrue(all(a.tree.set(str(g.appid), "status") == "Owned" for g in games))

    def test_languages_and_themes(self):
        for theme in ("light", "dark"):
            for lang, labels in sgc.LANGS.items():
                self.assertNotIn("quick", labels)
                self.app.cfg.update(language=lang, theme=theme)
                self.app.build()
                self.check_cells()


if __name__ == "__main__":
    unittest.main()
