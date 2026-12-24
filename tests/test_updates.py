"""Offline release and DLC regressions for the source and frozen app."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import release_store as store
import steam_game_collector as sgc
import updater

FUTURE = "999.0.0"


def make_archive(version=FUTURE, extra=None):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z:
        for path in store.REQUIRED:
            body = (ROOT / path).read_bytes()
            if path == "app/version.py":
                body = f'VERSION = "{version}"\nLAUNCHER_API = 1\n'.encode()
            z.writestr(path, body)
        if extra:
            z.writestr(extra, b"")
    return output.getvalue()


class Response:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass

    def raise_for_status(self):
        pass

    def iter_content(self, count):
        for start in range(0, len(self.body), count):
            yield self.body[start:start+count]


class UpdateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.store = store.ReleaseStore(self.folder / "updates")
        self.raw = make_archive()
        self.digest = hashlib.sha256(self.raw).hexdigest()
        self.tag = "v" + FUTURE
        self.name = f"SteamGameCollector-{self.tag}.zip"
        self.checksum = (self.digest + "  " + self.name + "\n").encode()
        self.url = f"https://github.com/{store.REPO}/releases/download/{self.tag}/{self.name}"
        self.release = {"tag_name": self.tag, "assets": [
            {"name": self.name, "browser_download_url": self.url, "size": len(self.raw),
             "digest": "sha256:" + self.digest},
            {"name": self.name + ".sha256", "size": len(self.checksum),
             "browser_download_url": self.url + ".sha256"},
            {"name": self.name[:-4] + ".exe"}]}
        with patch.object(updater, "CACHE", self.folder / "cache.json"):
            self.u = updater.Updater(None)
        self.u.releases = [self.release]

    def test_windows_uses_zip_and_only_commits_after_startup(self):
        with patch.object(updater, "FROZEN", True), patch.object(updater, "ReleaseStore", return_value=self.store), \
                patch.object(updater.requests, "get", side_effect=[Response(self.checksum), Response(self.raw)]) as get:
            token = self.u.prepare(self.release)
            self.assertEqual([c.args[0] for c in get.call_args_list], [self.url + ".sha256", self.url])
        self.assertIsNone(self.store.active())
        candidate = self.store.candidate(token)
        self.assertFalse(self.store.confirmed(token))
        folder = self.store.unpack(candidate, self.folder / "payload")
        self.assertIn(FUTURE, (folder / "version.py").read_text())
        self.store.confirm(token, candidate)
        self.assertTrue(self.store.confirmed(token))
        self.assertEqual(self.store.active(), candidate)
        self.store.rollback(candidate)
        self.assertIsNone(self.store.active())

    def test_interrupted_update_or_stale_token_cannot_commit(self):
        package = self.folder / self.name
        package.write_bytes(self.raw)
        token = self.store.stage(package, FUTURE, self.digest)
        candidate = self.store.candidate(token)
        self.store.cancel(token)
        with self.assertRaises(ValueError):
            self.store.confirm(token, candidate)
        self.assertIsNone(self.store.active())

    def test_invalid_archive_or_checksum_is_rejected(self):
        for path in ("../escape.py", "app/../escape.py", "app/unknown.exe", "C:/bad", "APP/VERSION.PY"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                store.validate_archive(make_archive(extra=path), FUTURE)
        with self.assertRaises(ValueError):
            store.validate_archive(make_archive("9.0.0"), FUTURE)
        with patch.object(updater.requests, "get", side_effect=[Response(self.checksum), Response(self.raw[:-1])]):
            with self.assertRaisesRegex(ValueError, "up_hash"):
                self.u.download(self.folder)
        self.assertIsNone(self.store.active())

    def test_rejects_foreign_url_older_version_and_mismatched_metadata(self):
        with patch.object(updater.requests, "get") as get:
            for tag in ["v0.1.0", "v" + sgc.VERSION, "v../escape"]:
                with self.assertRaises(ValueError):
                    self.u.download(self.folder, {"tag_name": tag})
            self.release["assets"][0]["browser_download_url"] = "https://example.org/file.zip"
            with self.assertRaises(ValueError):
                self.u.download(self.folder)
            get.assert_not_called()
        self.release["assets"][0]["browser_download_url"] = self.url
        self.release["assets"][0]["digest"] = "sha256:" + "0" * 64
        with patch.object(updater.requests, "get", return_value=Response(self.checksum)):
            with self.assertRaisesRegex(ValueError, "up_hash"):
                self.u.download(self.folder)

    def test_stable_releases_only(self):
        releases = [self.release, {"tag_name":"v3.0.0"}, {"tag_name":"v1000.0.0","draft":True},
                    {"tag_name":"v1001.0.0","prerelease":True}]
        self.assertEqual([r["tag_name"] for r in updater.stable(releases)], [self.tag, "v3.0.0"])


class DlcPriceTests(unittest.TestCase):
    def test_free_dlc_and_discount(self):
        html = ('<a class="search_result_row" href="/app/101/" data-ds-appid="101">'
                '<span class="title">Test DLC</span><div data-price-final="0">Free</div></a>')
        free = sgc.parse_rows(html, False, free=True, dlc=True)[0][0]
        self.assertTrue(free.is_free)
        self.assertEqual(free.original_display, "-")
        self.assertFalse(free.original)
        discounted = sgc.parse_rows(html.replace("</a>", '<div class="discount_original_price">5,99 €</div></a>'),
                                    True, free=False, dlc=True)[0][0]
        self.assertTrue(discounted.is_free)
        self.assertEqual(discounted.original_display, "5,99 €")
        self.assertEqual(sgc.Game(3, "DLC", "", kind="dlc", price="0,00 €").original_display, "-")
        self.assertEqual(sgc.Game(4, "DLC", "", kind="dlc", price="2,50 €").original_display, "")
        self.assertEqual(sgc.build_workbook([free], None, "test").worksheets[1].cell(2, 9).value, "-")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "export.csv"
            sgc.save_csv([free], None, path)
            self.assertTrue(path.read_text(encoding="utf-8-sig").strip().endswith(";0;-"))


if __name__ == "__main__":
    unittest.main()
