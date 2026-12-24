"""GitHub Releases: frissítéskeresés, letöltés, Changelog fül, frissítési ablak."""
import hashlib, json, re, shutil, subprocess, sys, tempfile, threading, time, tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from release_store import MAX_ZIP, REPO, ReleaseStore, restart, validate_archive, version_number
import requests
from version import VERSION

from paths import APP, DATA, FROZEN, ROOT
CACHE = DATA / "releases_cache.json"


def semver(tag):
    m = re.fullmatch(r"v?([0-9]{1,6})\.([0-9]{1,6})(?:\.([0-9]{1,6}))?", tag if isinstance(tag, str) else "")
    return tuple(int(x or 0) for x in m.groups()) if m else None


def display_version(tag):
    numbers = semver(tag)
    return "v" + ".".join(map(str, numbers)) if numbers else "—"


def stable(releases):
    good = [r for r in releases if isinstance(r, dict) and not r.get("draft")
            and not r.get("prerelease") and semver(r.get("tag_name"))]
    return sorted(good, key=lambda r: semver(r["tag_name"]), reverse=True)


def notes(release, lang):
    """A leírás kiválasztott nyelvű része, jelölés nélkül az egész."""
    body = release.get("body") or ""
    parts = dict(re.findall(r"<!--(hu|en|ru)-->(.*?)(?=<!--(?:hu|en|ru)-->|\Z)", body, re.S))
    text = parts.get(lang) or parts.get("en") or body
    return re.sub(r"(?m)^#+\s*", "", text).replace("**", "").replace("`", "").strip() or "-"


class Updater:
    def __init__(self, app):
        self.app, self.releases, self.state, self.progress = app, [], "", None
        try:
            c = json.loads((APP / "update_config.json").read_text("utf-8"))
            self.slug = f"{c['owner']}/{c['repo']}" if c["owner"] and c["repo"] else ""
        except (OSError, ValueError, KeyError):
            self.slug = ""
        try:
            self.releases = stable(json.loads(CACHE.read_text("utf-8")))
        except (OSError, ValueError, AttributeError, TypeError):
            pass
        self.busy, self.done, self.manual, self.version = False, False, False, 0
        self.window = None

    @property
    def latest(self):
        return self.releases[0] if self.releases else None

    def newer(self):
        return bool(self.latest) and semver(self.latest["tag_name"]) > semver(VERSION)

    def version_info(self, t, release=None):
        release = release or self.latest
        latest = release.get("tag_name") if release else None
        if self.state not in ("up_new", "up_current") and latest and semver(latest) < semver(VERSION):
            latest = None  # The release cache predates the running installation.
        return (f"{t('up_now_ver')}: {display_version(VERSION)}\n"
                f"{t('up_latest')}: {display_version(latest)}")

    def check(self, manual=False):
        if self.busy or (self.window and self.window.winfo_exists()):
            return
        if self.slug != REPO:
            self.state, self.version = "up_config", self.version + 1
            return
        self.busy, self.manual, self.state = True, manual, "up_checking"
        self.version += 1
        threading.Thread(target=self.fetch, daemon=True).start()

    def fetch(self):
        try:
            r = requests.get(f"https://api.github.com/repos/{self.slug}/releases?per_page=100", timeout=20,
                             headers={"Accept": "application/vnd.github+json"})
            r.raise_for_status()
            data = r.json()
            if not isinstance(data, list):
                raise ValueError("Invalid release list")
            self.releases = stable(data)
            self.state = "up_new" if self.newer() else "up_current"
            try:
                CACHE.write_text(json.dumps(data), "utf-8")
            except OSError:
                pass
        except requests.ConnectionError:
            self.state = "up_offline"
        except (requests.RequestException, ValueError, AttributeError, TypeError):
            self.state = "up_github"
        self.busy, self.done = False, True
        self.version += 1

    def asset(self, release=None):
        release = release or self.latest
        assets = {a["name"]: a for a in release.get("assets", [])}
        name = f"SteamGameCollector-{release['tag_name']}.zip"
        return assets.get(name), assets.get(name + ".sha256")

    def download(self, folder, release=None):
        """Check the official release, GitHub digest, checksum and ZIP before use."""
        release = release or self.latest
        tag = release["tag_name"]
        if self.slug != REPO or not tag.startswith("v") or release.get("draft") or release.get("prerelease"):
            raise ValueError("up_invalid")
        if version_number(tag[1:]) <= version_number(VERSION):
            raise ValueError("up_current")
        package, checksum = self.asset(release)
        if not package or not checksum:
            raise ValueError("up_noasset")
        for asset in (package, checksum):
            url = f"https://github.com/{REPO}/releases/download/{tag}/{asset['name']}"
            if asset.get("browser_download_url") != url:
                raise ValueError("up_invalid")
        if not 0 < package["size"] <= MAX_ZIP or not 0 < checksum["size"] <= 512:
            raise ValueError("up_invalid")
        with requests.get(checksum["browser_download_url"], timeout=20, stream=True) as response:
            response.raise_for_status()
            raw = b""
            for chunk in response.iter_content(512):
                raw += chunk
                if len(raw) > 512:
                    raise ValueError("up_hash")
        fields = raw.decode("ascii").split()
        if (len(fields) != 2 or fields[1] != package["name"] or not re.fullmatch(r"[a-f0-9]{64}", fields[0])
                or package.get("digest") != "sha256:" + fields[0]):
            raise ValueError("up_hash")
        target = Path(folder) / package["name"]
        digest, done = hashlib.sha256(), 0
        with requests.get(package["browser_download_url"], stream=True, timeout=30) as response:
            response.raise_for_status()
            with target.open("xb") as handle:
                for chunk in response.iter_content(65536):
                    done += len(chunk)
                    if done > package["size"]:
                        raise ValueError("up_download")
                    handle.write(chunk)
                    digest.update(chunk)
                    self.progress = done * 100 // package["size"]
        if done != package["size"] or digest.hexdigest() != fields[0]:
            raise ValueError("up_hash")
        validate_archive(target.read_bytes(), tag[1:])
        return target

    def prepare(self, release):
        if FROZEN:
            with tempfile.TemporaryDirectory(prefix="sgc-update-") as tmp:
                path = self.download(tmp, release)
                digest = self.asset(release)[0]["digest"].split(":", 1)[1]
                return ReleaseStore().stage(path, release["tag_name"][1:], digest)
        # The source version already has an external Python interpreter.
        folder = Path(tempfile.mkdtemp(prefix="sgc-update-"))
        try:
            path = self.download(folder, release)
            shutil.copy2(APP / "apply_update.py", folder / "apply_update.py")
            return path
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            raise

    def dialog(self):
        if self.window and self.window.winfo_exists():
            self.window.lift()
            return
        app, t, release = self.app, self.app.t, self.latest
        win = self.window = tk.Toplevel(app)
        win.title(t("up_new"))
        win.transient(app)
        win.grab_set()
        package = self.asset(release)[0]
        size = f"  ({package['size'] / 1024:.0f} KB)" if package else ""
        ttk.Label(win, padding=10, text=self.version_info(t, release) + size).pack(anchor="w")
        if FROZEN:
            ttk.Label(win, text=t("up_launcher"), wraplength=480, justify="left").pack(
                anchor="w", padx=10, pady=(0, 8))
        text = tk.Text(win, width=70, height=13, wrap="word", padx=8, pady=6)
        text.insert("1.0", notes(release, app.lang_code()))
        text.configure(state="disabled")
        text.pack(padx=10, fill="both", expand=True)
        bar, percent = ttk.Progressbar(win, maximum=100), ttk.Label(win)
        bar.pack(fill="x", padx=10, pady=6)
        percent.pack()
        result = {}

        def work():
            try:
                result["prepared"] = self.prepare(release)
            except ValueError as exc:
                result["error"] = str(exc) if str(exc).startswith("up_") else "up_invalid"
            except Exception:
                result["error"] = "up_download"

        def fail(reason):
            result.clear()
            now.configure(state="normal")
            later.configure(state="normal")
            win.protocol("WM_DELETE_WINDOW", win.destroy)
            percent.configure(text="")
            bar["value"] = 0
            messagebox.showerror(t("error"), t(reason), parent=win)

        def wait_ready(store, token, process, deadline):
            if store.confirmed(token):
                app.destroy()
            elif process.poll() is not None or time.monotonic() > deadline:
                if store.confirmed(token):
                    app.destroy()
                    return
                try:
                    store.cancel(token)
                except OSError:
                    pass
                fail("up_rollback")
            else:
                win.after(150, wait_ready, store, token, process, deadline)

        def poll():
            bar["value"] = self.progress or 0
            percent.configure(text=f"{self.progress or 0}%")
            if "error" in result:
                fail(result["error"])
            elif "prepared" not in result:
                win.after(150, poll)
            else:
                ready = result["prepared"]
                try:
                    if FROZEN:
                        percent.configure(text=t("up_restarting"))
                        child = restart("--activate", ready)
                        wait_ready(ReleaseStore(), ready, child, time.monotonic() + 90)
                    else:
                        helper = ready.parent / "apply_update.py"
                        subprocess.Popen([sys.executable, str(helper), str(ready), str(ROOT)])
                        app.destroy()
                except OSError:
                    fail("up_rollback")

        def start():
            now.configure(state="disabled")
            later.configure(state="disabled")
            win.protocol("WM_DELETE_WINDOW", lambda: None)
            self.progress = 0
            threading.Thread(target=work, daemon=True).start()
            poll()

        now = ttk.Button(win, text=t("up_install"), command=start)
        now.pack(side="right", padx=10, pady=8)
        later = ttk.Button(win, text=t("up_later"), command=win.destroy)
        later.pack(side="right", pady=8)


class ChangelogTab(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app, self.up, self.seen = app, app.updater, None
        self.list = tk.Listbox(self, width=44, exportselection=False)
        self.list.pack(side="left", fill="y")
        self.text = tk.Text(self, wrap="word", padx=10, pady=6)
        self.text.pack(side="left", fill="both", expand=True)
        self.list.bind("<<ListboxSelect>>", lambda e: self.show())
        self.tick()

    def tick(self):
        if self.seen != self.up.version:
            self.seen = self.up.version
            self.list.delete(0, "end")
            for i, r in enumerate(self.up.releases):
                latest = i == 0 and (self.up.state in ("up_new", "up_current")
                                     or semver(r["tag_name"]) >= semver(VERSION))
                marks = [self.app.t("up_latest_mark")] if latest else []
                if semver(r["tag_name"]) == semver(VERSION):
                    marks.append(self.app.t("up_yours"))
                tag = display_version(r["tag_name"])
                self.list.insert("end", f"{'★ ' if latest else ''}{tag}  {(r.get('published_at') or '')[:10]}  {', '.join(marks)}")
            if self.up.releases:
                self.list.selection_set(0)
            self.show()
        self.after(500, self.tick)

    def show(self):
        pick = self.list.curselection()
        body = notes(self.up.releases[pick[0]], self.app.lang_code()) if pick else self.app.t(self.up.state or "up_none")
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", self.up.version_info(self.app.t) + "\n\n" + body)
        self.text.configure(state="disabled")
