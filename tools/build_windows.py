"""Build, test and checksum a single Windows executable in dist/."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
sys.path.insert(0, str(APP))
from version import VERSION


def draw_icon(target):
    # Three stacked game cases with a controller on the front.
    image = Image.new("RGBA", (512, 512))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((8, 8, 504, 504), 112, fill="#10223E")
    for top, color in [(72, "#2CB4DE"), (108, "#6CE3DF"), (144, "#F2FAFF")]:
        inset = 52 + (144 - top) // 2
        pen.rounded_rectangle((inset, top, 512 - inset, top + 266), 52,
                              fill=color, outline="#10223E", width=13)
    pen.rounded_rectangle((124, 223, 388, 332), 50, fill="#10223E")
    pen.rounded_rectangle((161, 266, 229, 288), 5, fill="#6CE3DF")
    pen.rounded_rectangle((184, 243, 206, 311), 5, fill="#6CE3DF")
    for x, y in ((302, 292), (337, 262)):
        pen.ellipse((x - 14, y - 14, x + 14, y + 14), fill="#6CE3DF")
    image.save(target, sizes=[(i, i) for i in (16, 20, 24, 32, 40, 48, 64, 128, 256)])


def build():
    if sys.platform != "win32" or sys.maxsize < 2**32:
        raise SystemExit("Use 64-bit Python on Windows.")
    name = f"SteamGameCollector-v{VERSION}"
    dist = ROOT / "dist"
    exe = dist / (name + ".exe")
    with tempfile.TemporaryDirectory(prefix="sgc-build-") as temp:
        work = Path(temp)
        icon = work / "collector.ico"
        draw_icon(icon)
        version_info = work / "version.txt"
        ver = tuple(map(int, VERSION.split("."))) + (0,)
        version_info.write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={ver}, prodvers={ver}, mask=63, flags=0,
                    OS=0x40004, fileType=1, subtype=0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904b0', [
    StringStruct('FileDescription', 'Steam Game Collector'),
    StringStruct('FileVersion', '{VERSION}'),
    StringStruct('OriginalFilename', '{name}.exe'),
    StringStruct('ProductName', 'Steam Game Collector'),
    StringStruct('ProductVersion', '{VERSION}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])])""", encoding="utf-8")
        cmd = [sys.executable, "-m", "PyInstaller", "--onefile", "--windowed",
               "--noconfirm", "--noupx", "--name", name, "--paths", str(APP),
               "--icon", str(icon), "--version-file", str(version_info),
               "--distpath", str(dist), "--workpath", str(work / "build"),
               "--specpath", str(work)]
        for src, dest in [(APP / "lang", "lang"), (APP / "update_config.json", "."),
                          (icon, "."), *[(p, ".") for p in ROOT.glob("README_*.txt")]]:
            cmd.extend(["--add-data", f"{src}:{dest}"])
        subprocess.run([*cmd, str(ROOT / "tools" / "windows_entry.py")], check=True, cwd=ROOT)
        result = subprocess.run([str(exe), "--self-test"], cwd=work, timeout=120)
        if result.returncode:
            log = work / "self-test-error.log"
            if log.exists():
                print(log.read_text(encoding="utf-8"), file=sys.stderr)
            result.check_returncode()
    digest = hashlib.sha256(exe.read_bytes()).hexdigest()
    Path(f"{exe}.sha256").write_text(f"{digest}  {exe.name}\n", encoding="ascii", newline="\n")
    print(f"Self-test passed: {exe.name} ({exe.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
