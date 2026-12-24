"""Direct Steam lookup, large catalog, update labels and sale order. No network."""
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import steam_game_collector as s
import sales
import updater

NAME = "Total War: EMPIRE – Definitive Edition"
LINK = "https://store.steampowered.com/app/10500/Total_War_EMPIRE_Definitive_Edition/"


class StoreTests(unittest.TestCase):
    def test_next_slot_goes_to_an_interactive_lookup(self):
        order = []
        waiting = threading.Event()
        priority = threading.Event()

        class Gate(threading.Condition):
            def wait(self, timeout=None):
                (priority if s._priority_waiters else waiting).set()
                return super().wait(timeout)

        def reserve(label, direct):
            s.throttle(priority=direct)
            order.append(label)

        with patch.object(s, "_slots", Gate()), patch.object(s, "INTERVAL", 0.05), \
                patch.object(s, "_next_slot", time.monotonic() + 0.9):
            page = threading.Thread(target=reserve, args=("page", False))
            query = threading.Thread(target=reserve, args=("title", True))
            page.start()
            self.assertTrue(waiting.wait(1))
            query.start()
            self.assertTrue(priority.wait(1))
            with s._slots:
                s._next_slot = 0
                s._slots.notify_all()
            query.join(2)
            page.join(2)
        self.assertEqual(order, ["title", "page"])

    def test_real_paging_code_emits_every_page(self):
        starts = []
        pages = []
        def page(session, url, params, label):
            self.assertEqual(params["count"], 100)
            start = params["start"]
            starts.append(start)
            html = "".join(f'<a class="search_result_row" href="/app/{i}/" data-ds-appid="{i}">'
                           f'<span class="title">Game {i}</span></a>'
                           for i in range(start + 1, min(246, start + 101)))
            return dict(success=1, total_count=245, results_html=html)

        catalog = {}
        with patch.object(s, "request_json", side_effect=page), patch.object(s, "PROGRESS", pages.append):
            s.search_free(None, False, catalog, None)
        self.assertEqual(sorted(starts), [0, 100, 200])
        self.assertEqual(sorted(map(len, pages)), [45, 100, 100])
        self.assertEqual(len(catalog), 245)

    def test_title_and_duplicate_package(self):
        response = Mock()
        response.get.return_value.json.return_value = {"success": 1, "results_html": f"""
            <a class="search_result_row" href="/app/10500/" data-ds-appid="10500">
              <span class="title">{NAME}</span><div data-price-final="499">
              <span class="discount_final_price">4,99€</span>
              <span class="discount_original_price">19,99€</span></div></a>
            <a class="search_result_row" href="/sub/17092/" data-ds-appid="10500,10600">
              <span class="title">{NAME}</span></a>
            <a class="search_result_row" href="/app/123/" data-ds-appid="123">
              <span class="title">Other game</span></a>"""}
        game, = s.store_lookup(response, "Total War Empire")
        self.assertEqual((game.appid, game.name, game.kind, game.price, game.original),
                         (10500, NAME, "paid", "4,99€", "19,99€"))
        params = response.get.call_args.kwargs["params"]
        self.assertEqual(params["term"], "Total War Empire")
        self.assertNotIn("specials", params)
        self.assertNotIn("key", params)

    def test_link_and_appid_ignore_tracking(self):
        session = Mock()
        info = {"steam_appid": 10500, "name": NAME, "type": "game", "is_free": False,
                "price_overview": {"discount_percent": 75, "final": 499,
                                   "initial_formatted": "19,99€", "final_formatted": "4,99€"}}
        session.get.return_value.json.return_value = {"10500": {"success": True, "data": info}}
        for text in ("10500", LINK + "?tracking=ignore", "store.steampowered.com/app/10500"):
            game, = s.store_lookup(session, text)
            self.assertEqual((game.appid, game.price, game.original), (10500, "4,99€", "19,99€"))
            self.assertEqual(session.get.call_args.args[0], "https://store.steampowered.com/api/appdetails")
            self.assertEqual(session.get.call_args.kwargs["params"], dict(appids=10500, cc="HU", l="english"))
        info.update(type="dlc", is_free=True, price_overview=None)
        game, = s.store_lookup(session, "10500")
        self.assertTrue(game.is_free)
        self.assertEqual(game.original_display, "-")
        info["type"] = "demo"
        self.assertEqual(s.store_lookup(session, LINK), [])

    def test_unrelated_urls_and_secrets_are_not_sent(self):
        session = Mock()
        for query in ["https://example.net/app/10500", "f"*32, "76561190000000001", "  "]:
            with self.assertRaises(ValueError):
                s.store_lookup(session, query)
        session.get.assert_not_called()

    def test_current_and_latest_versions(self):
        u = updater.Updater(None)
        u.releases = updater.stable([{"tag_name": "v4.2.2"}, {"tag_name": "v8.0.0", "draft": True},
                                     {"tag_name": "v7.0.0", "prerelease": True}])
        with patch.object(updater, "VERSION", "4.2.3"):
            t = s.LANGS["hu"].__getitem__
            self.assertEqual(u.version_info(t), "Jelenlegi verzió: v4.2.3\nLegújabb verzió: —")
            u.releases = updater.stable([{"tag_name": "4.2.9"}, {"tag_name": "v4.2.10"}])
            self.assertTrue(u.newer())
            self.assertEqual(u.version_info(t), "Jelenlegi verzió: v4.2.3\nLegújabb verzió: v4.2.10")


@unittest.skipUnless(sys.platform == "win32" or os.environ.get("DISPLAY"), "Requires Tk display")
class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for key in ("GAMES_CACHE", "CONFIG_PATH", "DLC_CACHE"):
            context = patch.object(s, key, Path(temp.name) / key)
            context.start()
            self.addCleanup(context.stop)
        self.app = a = s.App(offline_test=True)
        self.addCleanup(self.close)
        a.cfg["language"] = "hu"
        a.geometry("1030x580+20000+20000")
        a.attributes("-alpha", 0.0)
        a.deiconify()
        a.update()

    def close(self):
        for timer in self.app.tk.call("after", "info"):
            self.app.tk.call("after", "cancel", timer)
        self.app.destroy()

    def test_direct_search_first_and_late_results(self):
        a = self.app
        a.games = [s.Game(7, "Empire of Total War", ""), s.Game(4, NAME+" – Expansion", "", kind="dlc")]
        a.owned = {10500}
        a.sort_by("name")
        a.search.set("Total War Empire")
        target = s.Game(10500, NAME, "", kind="paid", price="4,99€", original="19,99€")
        a.events.put(("lookup", (a.lookup_request, [target], "lookup_found")))
        a.events.put(("done", (a.games, True)))
        a.poll()
        self.assertEqual(a.tree.get_children()[0], "10500")
        self.assertEqual(a.tree.set("10500", "status"), "Megvan")
        old = a.lookup_request
        a.search.set(LINK)
        a.events.put(("lookup", (old, [s.Game(85, "Stale", "")], "lookup_found")))
        a.poll()
        self.assertNotIn(85, a.extra_games)
        self.assertEqual(a.tree.get_children(), ("10500",))
        a.search.set("10500")
        self.assertEqual(a.tree.get_children(), ("10500",))
        a.search.set("")
        self.assertEqual(len(a.tree.get_children()), 3)

    def test_batch_render_and_typing(self):
        a = self.app
        a.games = [s.Game(i, f"Game {i}", "") for i in range(1, 2001)]
        a.refresh()
        limit = time.monotonic() + 6
        while a.rows.pending and time.monotonic() < limit:
            a.update()
        self.assertEqual(len(a.tree.get_children()), 2000)
        with patch.object(a, "refresh", wraps=a.refresh) as refresh:
            for value in ("G", "Ga", "Game", "Game 1999"):
                a.search.set(value)
            while a.search_timer and time.monotonic() < limit:
                a.update()
            refresh.assert_called_once()
        self.assertEqual(a.tree.get_children(), ("1999",))
        self.assertEqual(len(a.rows.items), 2000)
        a.search.set("")
        a.refresh()
        self.assertEqual(len(a.tree.get_children()), 2000)
        with patch.object(a.events, "put") as put:
            a.preview_games(a.games[:245])
            self.assertEqual([len(c.args[0][1]) for c in put.call_args_list], [100, 100, 45])

    def test_out_of_order_pages_do_not_rebuild_or_duplicate(self):
        a = self.app
        a.busy = True
        with patch.object(a.tree, "set_children", wraps=a.tree.set_children) as reattach:
            for count, page in enumerate([8, 6, 4, 2, 0, 9, 7, 5, 3, 1], 1):
                a.preview_games([s.Game(page * 100 + i, "Game", "") for i in range(100, 0, -1)])
                a.poll()
                visible = a.tree.get_children()
                self.assertEqual(len(visible), count * 100)
                self.assertEqual(list(visible), sorted(visible, key=int))
                self.assertTrue(a.busy)
            self.assertEqual(a.tree.set("10", "appid"), "10")
            with patch.object(a.rows, "patch_sorted", wraps=a.rows.patch_sorted) as update:
                a.preview_games([s.Game(10, "Game", ""), s.Game(25, "Changed", "")])
                a.poll()
                self.assertEqual(list(update.call_args.args[0]), ["25"])
                self.assertEqual(a.tree.set("25", "name"), "Changed")
                a.preview_games([s.Game(25, "Changed", "")])
                a.poll()
                self.assertEqual(update.call_count, 1)
            self.assertEqual(reattach.call_count, 0)
        a.sort_by("appid")
        self.assertEqual(a.tree.get_children()[:2], ("1000", "999"))
        a.sort_by("appid")
        self.assertEqual(a.tree.get_children()[:2], ("1", "2"))

    def test_saved_list_search_and_incoming_pages(self):
        a = self.app
        a.games = [s.Game(300, "Beta", ""), s.Game(22, "Gamma", "")]
        a.save_games_cache()
        a.games = []
        self.assertTrue(a.load_games_cache())
        a.refresh()
        self.assertEqual(a.tree.get_children(), ("22", "300"))
        a.preview_games([s.Game(9, "Alpha", "")])
        a.poll()
        self.assertEqual(a.tree.get_children(), ("9", "22", "300"))
        a.search.set("Total War Empire")
        hit = s.Game(10500, NAME, "", kind="paid", price="4,99€")
        a.preview_games([s.Game(10500, "Old", ""), s.Game(200, NAME+" DLC", "", kind="dlc")])
        a.events.put(("lookup", (a.lookup_request, [hit], "lookup_found")))
        a.poll()
        self.assertEqual(a.tree.get_children(), ("10500", "200"))
        a.events.put(("done", ([s.Game(10500, "Old", "")], False)))
        a.poll()
        self.assertEqual(a.tree.set("10500", "price"), "4,99€")
        a.search.set("")
        self.assertEqual(a.tree.get_children(), ("9", "22", "200", "300", "10500"))
        a.combo.current(a.FILTERS.index("free"))
        a.refresh()
        a.preview_games([s.Game(9, "Alpha", "", kind="paid")])
        a.poll()
        self.assertEqual(a.tree.get_children(), ("22", "300"))
        a.preview_games([s.Game(9, "Alpha", "")])
        a.poll()
        self.assertEqual(a.tree.get_children(), ("9", "22", "300"))

    def test_sale_headings_sort_numerically_and_keep_unknown_last(self):
        a = self.app
        a.games = [s.Game(1, "Beta", "", kind="paid", price="10,00€", original="20,00€"),
                   s.Game(2, "Delta", "", kind="paid", price="2,00€", original="8,00€"),
                   s.Game(3, "Alpha", "", discounted=True, original="5,00€"),
                   s.Game(4, "Gamma", "", kind="dlc", original="12,00€")]
        sale = sales.SALES[0]
        with patch.object(sales, "active_sale", return_value=sale):
            tab = sales.SaleTab(a, a, sale)
            for column, order in [("price", "3214"), ("price", "1234"), ("discount", "3214"),
                                  ("discount", "1234"), ("original", "3241"), ("name", "3124")]:
                tab.tk.call(tab.tree.heading(column, "command"))
                self.assertEqual(tab.tree.get_children(), tuple(order))
            a.games[0].price = "1,50€"
            a.catalog_changed()
            tab.sync()
            self.assertEqual(tab.tree.set("1", "price"), "1,50€")
        for lang in s.LANGS:
            a.cfg["language"] = lang
            self.assertEqual(a.t("changelog"), "Changelog")
