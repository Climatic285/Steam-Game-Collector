"""Entry point for the standalone Windows app."""
import os
import sys
import tempfile
from pathlib import Path
from release_store import BASE, ReleaseStore, restart


def launch(token=None):
    """Boot the verified installed ZIP, or the built-in app on first use."""
    store = ReleaseStore()
    ready = False
    record = None

    def window_ready():
        nonlocal ready
        if token:
            store.confirm(token, record)
        ready = True

    try:
        record = store.candidate(token) if token else store.active()
        if record:
            payload = store.unpack(record, Path(sys._MEIPASS) / "sgc_release")
            sys.path.insert(0, str(payload))
            sys.dont_write_bytecode = True
        import steam_game_collector as sgc
        if record and (sgc.BASE_DIR != payload.resolve() or sgc.VERSION != record["version"]):
            raise RuntimeError("The installed application did not load")
        if not record and sgc.VERSION != BASE:
            raise RuntimeError("Unexpected built-in version")
        sgc.main(on_ready=window_ready)
        if not ready:
            raise RuntimeError("The application did not acknowledge startup")
    except (Exception, SystemExit):
        if ready or (not token and record is None):
            raise
        if token:
            # The old instance is still open and can report the failure.
            store.cancel(token)
            sys.exit(1)
        # A previously working local package was damaged. Use a fresh process
        # so no partially imported modules survive the rollback.
        store.rollback(record)
        restart()


def smoke_test(folder):
    # Keep the real user's settings intact and do not contact Steam or GitHub.
    os.environ["APPDATA"] = os.environ["LOCALAPPDATA"] = str(folder)
    import steam_game_collector as sgc
    import brotli
    from PIL import Image, ImageTk
    from zipfile import is_zipfile

    if not sgc.FROZEN or not sgc.DATA.is_relative_to(folder):
        raise RuntimeError("Missing or unwritable user data folder")
    for lang in ("hu", "en", "ru"):
        (sgc.ROOT / f"README_{lang}.txt").read_text(encoding="utf-8")
    if len(sgc.LANGS) < 19:
        raise RuntimeError("Missing language resources")
    app = sgc.App(offline_test=True)
    try:
        if not app.updater.slug:
            raise RuntimeError("Missing update configuration")
        tag = f"v{sgc.VERSION}"
        name = f"SteamGameCollector-{tag}.zip"
        app.updater.releases = [{"tag_name": tag, "assets": [
            {"name": name}, {"name": name + ".sha256"}]}]
        if not all(app.updater.asset()):
            raise RuntimeError("Incorrect update package names")
        app.games = [sgc.Game(1, "Próba ✓", "2026"), sgc.Game(2, "Beta", "2025", kind="paid")]
        app.owned = {1}
        for lang in sorted(sgc.LANGS):
            app.cfg["language"] = lang
            app.build()
            app.update_idletasks()
            states = [app.tree.set(item, "status") for item in app.tree.get_children()]
            if states != [app.t("owned"), app.t("missing")]:
                raise RuntimeError(f"Library status rendering failed for {lang}")
        app.owned = None
        app.refresh()
        if app.tree.set("1", "status") != "?":
            raise RuntimeError("Unverified account has an ownership status")
        ImageTk.PhotoImage(Image.new("RGB", (16, 16)), master=app)
        sgc.save_csv(app.games, None, folder / "test.csv")
        sgc.save_workbook(sgc.build_workbook(app.games, None, "test"), folder / "test.xlsx")
        if not is_zipfile(folder / "test.xlsx") or "Próba" not in (folder / "test.csv").read_text("utf-8-sig"):
            raise RuntimeError("Export failed")
    finally:
        app.destroy()


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        try:
            with tempfile.TemporaryDirectory() as temp:
                smoke_test(Path(temp))
        except Exception:
            import traceback
            Path("self-test-error.log").write_text(traceback.format_exc(), encoding="utf-8")
            sys.exit(1)
    elif len(sys.argv) == 3 and sys.argv[1] == "--activate":
        launch(sys.argv[2])
    else:
        launch()
