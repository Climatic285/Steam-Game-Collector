"""GitHub Releases: frissítéskeresés, letöltés, Changelog fül, frissítési ablak."""
import hashlib, json, re, shutil, subprocess, sys, tempfile, threading, tkinter as tk, webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import requests
from version import VERSION

from paths import APP, DATA, FROZEN, ROOT
CACHE = DATA / "releases_cache.json"


def semver(tag):
    m = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.(\d+))?", tag or "")
    return tuple(int(x or 0) for x in m.groups()) if m else None


def stable(releases):
    good = [r for r in releases if not r.get("draft") and not r.get("prerelease") and semver(r.get("tag_name"))]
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

    @property
    def latest(self):
        return self.releases[0] if self.releases else None

    def newer(self):
        return bool(self.latest) and semver(self.latest["tag_name"]) > semver(VERSION)

    def check(self, manual=False):
        if self.busy:
            return
        if not self.slug:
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

    def asset(self):
        assets = {a["name"]: a for a in self.latest.get("assets", [])}
        suffix = ".exe" if FROZEN else ".zip"
        name = f"SteamGameCollector-{self.latest['tag_name']}{suffix}"
        return assets.get(name), assets.get(name + ".sha256")

    def download(self, folder=None):
        """Letölt és ellenőriz; a kész fájl útvonalát adja, hibánál kivételt."""
        package, checksum = self.asset()
        if not package or not checksum:
            raise ValueError("up_noasset")
        r = requests.get(checksum["browser_download_url"], timeout=30)
        r.raise_for_status()
        expected = (r.text.split() or [""])[0].lower()
        target = (folder or Path(tempfile.mkdtemp(prefix="sgc_"))) / package["name"]
        digest, done = hashlib.sha256(), 0
        with requests.get(package["browser_download_url"], stream=True, timeout=30) as r:
            r.raise_for_status()
            with open(target, "wb") as f:
                for chunk in r.iter_content(65536):
                    f.write(chunk)
                    digest.update(chunk)
                    done += len(chunk)
                    self.progress = min(100, done * 100 // max(1, package["size"]))
        if done != package["size"]:
            raise ValueError("up_download")
        if digest.hexdigest() != expected:
            raise ValueError("up_hash")
        return target

    def dialog(self):
        app, t = self.app, self.app.t
        win = tk.Toplevel(app)
        win.title(t("up_new"))
        package = self.asset()[0]
        size = f"  ({package['size'] / 1048576:.2f} MB)" if package else ""
        ttk.Label(win, padding=10, text=f"{t('up_new')}\n{t('up_now_ver')}: {VERSION}\n"
                  f"{t('up_latest')}: {self.latest['tag_name']}{size}").pack(anchor="w")
        text = tk.Text(win, width=70, height=16, wrap="word")
        text.insert("1.0", notes(self.latest, app.lang_code()))
        text.configure(state="disabled")
        text.pack(padx=10, fill="both", expand=True)
        bar, percent = ttk.Progressbar(win, maximum=100), ttk.Label(win)
        bar.pack(fill="x", padx=10, pady=6)
        percent.pack()
        result = {}

        def work(destination):
            try:
                if destination:
                    # A futó EXE-t a Windows zárolja. Az új változatot külön mentjük.
                    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
                        self.download(Path(tmp)).replace(destination)
                    result["path"] = destination
                else:
                    result["path"] = self.download()
            except ValueError as exc:
                result["error"] = str(exc)
            except (requests.RequestException, OSError, KeyError):
                result["error"] = "up_download"

        def poll():
            if not win.winfo_exists():
                return
            bar["value"] = self.progress or 0
            percent.configure(text=f"{self.progress or 0}%")
            if "error" in result:
                now.configure(state="normal")
                messagebox.showerror(t("error"), t(result.pop("error")), parent=win)
            elif "path" in result:
                if FROZEN:
                    messagebox.showinfo(t("updates"), f"{t('up_saved')}\n{result['path']}", parent=win)
                    win.destroy()
                    return
                helper = result["path"].parent / "apply_update.py"
                shutil.copy2(APP / "apply_update.py", helper)
                subprocess.Popen([sys.executable, str(helper), str(result["path"]), str(ROOT)])
                app.destroy()
            else:
                app.after(200, poll)

        def start():
            destination = None
            if FROZEN:
                if not package or not self.asset()[1]:
                    return messagebox.showerror(t("error"), t("up_noasset"), parent=win)
                name = filedialog.asksaveasfilename(
                    parent=win, initialfile=package["name"], defaultextension=".exe",
                    filetypes=[("Windows", "*.exe")])
                if not name:
                    return
                destination = Path(name)
                if destination.resolve() == Path(sys.executable).resolve() or destination.suffix.lower() != ".exe":
                    return messagebox.showerror(t("error"), t("up_choose_exe"), parent=win)
            now.configure(state="disabled")
            self.progress = 0
            threading.Thread(target=work, args=(destination,), daemon=True).start()
            poll()
        now = ttk.Button(win, text=t("up_save_exe" if FROZEN else "up_install"), command=start)
        now.pack(side="right", padx=10, pady=8)
        ttk.Button(win, text=t("up_later"), command=win.destroy).pack(side="right", pady=8)


class ChangelogTab(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app, self.up, self.seen = app, app.updater, None
        self.list = tk.Listbox(self, width=34, exportselection=False)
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
                marks = [self.app.t("up_latest_mark")] if i == 0 else []
                if semver(r["tag_name"]) == semver(VERSION):
                    marks.append(self.app.t("up_yours"))
                self.list.insert("end", f"{'★ ' if i == 0 else ''}{r['tag_name']}  {(r.get('published_at') or '')[:10]}  {', '.join(marks)}")
            if self.up.releases:
                self.list.selection_set(0)
            self.show()
        self.after(500, self.tick)

    def show(self):
        pick = self.list.curselection()
        body = notes(self.up.releases[pick[0]], self.app.lang_code()) if pick else self.app.t(self.up.state or "up_none")
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", f"{self.app.t('up_now_ver')}: {VERSION}\n\n{body}")
        self.text.configure(state="disabled")
