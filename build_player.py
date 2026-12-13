"""Сборка версии ДЛЯ ИГРОКОВ (Windows). Запуск: двойной щелчок или  python build_player.py

Результат — папка  release/BusVoice_PROJECT_v<версия>/  и такой же .zip рядом:
    BusVoiceProject.exe   — вся программа; картинки, звуки и значки ЗАШИТЫ внутрь exe (отдельных файлов assets нет)
    Как запустить.txt     — короткая инструкция
Для обновлений через программу: приложите BusVoiceProject.exe к релизу на GitHub (тег v<версия>)."""
import os
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
from app.version import VERSION  # noqa: E402

PY = sys.executable
SKIP_DIRS = {"source"}           # исходники картинок/звуков (оригиналы) в exe не кладём


def run(cmd):
    print("\n>", " ".join(cmd))
    if subprocess.call(cmd) != 0:
        raise SystemExit("\n[!] Шаг не удался. Сфотографируйте это окно.")


def data_args():
    args = []
    for dp, dn, fn in os.walk("assets"):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.lower().endswith((".txt", ".md")) or f == "icon_preview.png":
                continue
            rel = os.path.join(dp, f)
            args += ["--add-data", rel + os.pathsep + dp.replace("\\", "/")]
    return args


def tk_args():
    """Обычный Python с python.org: PyInstaller сам кладёт Tcl/Tk. Дистрибутив conda держит Tcl/Tk в Library\\ — докладываем вручную."""
    base = sys.base_prefix
    lib, binp = os.path.join(base, "Library", "lib"), os.path.join(base, "Library", "bin")
    args = []
    if os.path.isfile(os.path.join(binp, "tcl86t.dll")):
        for dll in sorted(os.listdir(binp)):                  # tcl/tk, openssl, ffi, bz2, lzma, sqlite, zlib…
            if dll.lower().endswith(".dll"):
                args += ["--add-binary", os.path.join(binp, dll) + os.pathsep + "."]
        for src, dst in (("tcl8.6", "_tcl_data"), ("tk8.6", "_tk_data"), ("tcl8", "tcl8")):
            if os.path.isdir(os.path.join(lib, src)):
                args += ["--add-data", os.path.join(lib, src) + os.pathsep + dst]
    return args


def main():
    if not os.environ.get("BV_NO_PIP"):
        run([PY, "-m", "pip", "install", "-r", "requirements-dev.txt"])
    run([PY, "-m", "PyInstaller", "--noconfirm"] + ([] if os.environ.get("BV_NO_CLEAN") else ["--clean"]) + ["--onefile", "--console" if os.environ.get("BV_CONSOLE") else "--windowed",
         "--name", "BusVoiceProject", "--icon", os.path.join("assets", "icon.ico"),
         "--collect-submodules", "edge_tts", "--collect-all", "miniaudio", "--collect-all", "yt_dlp", "--hidden-import", "_cffi_backend", "--hidden-import", "audioop"] + tk_args() + data_args() + ["main.py"])
    name = "BusVoice_PROJECT_v%s" % VERSION
    out = os.path.join("release", name)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    shutil.copy(os.path.join("dist", "BusVoiceProject.exe"), out)
    shutil.copy(os.path.join("tools", "player_readme.txt"), os.path.join(out, "Как запустить.txt"))
    zp = os.path.join("release", name + ".zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in os.listdir(out):
            z.write(os.path.join(out, f), os.path.join(name, f))
    print("\nГОТОВО:\n  папка:", os.path.abspath(out), "\n  архив:", os.path.abspath(zp))
    print("Для обновлений через программу приложите dist\\BusVoiceProject.exe к релизу v%s на GitHub." % VERSION)


if __name__ == "__main__":
    main()
