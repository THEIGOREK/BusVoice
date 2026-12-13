"""Внешние помощники музыки.
 * ffmpeg (декодирование любых форматов и потоков) — скачивается один раз в %APPDATA%\\BusVoiceProject\\bin (~39 МБ, пакет imageio-ffmpeg на PyPI);
   файл проверяется (размер, запуск), битый удаляется.
 * miniaudio (вывод звука) и yt_dlp (ссылки на YouTube и др.) — Python-модули: в собранном .exe вшиты, при запуске из исходников
   ставятся сами через pip."""
import importlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

from . import store

BIN = os.path.join(store.DIR, "bin")
WIN = sys.platform == "win32"
UA = {"User-Agent": "BusVoiceProject"}
_EXE = ".exe" if WIN else ""
NOWIN = 0x08000000 if WIN else 0          # CREATE_NO_WINDOW


def _find(name):
    own = os.path.join(BIN, name + _EXE)
    if os.path.isfile(own):
        return own
    return shutil.which(name) or ""


def ffmpeg_path():
    return _find("ffmpeg")


def frozen():
    return bool(getattr(sys, "frozen", False))


# ------------------------------------------------------------------ Python-модули
def lib_missing(mod):
    try:
        return importlib.util.find_spec(mod) is None
    except Exception:
        return True


def install_lib(mod, pipname):
    """Поставить недостающий модуль (только при запуске из исходников; в exe всё уже внутри)."""
    if not lib_missing(mod):
        return
    if frozen():
        raise RuntimeError("в программе нет компонента %s — скачайте свежую версию" % mod)
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "--disable-pip-version-check", pipname],
                       capture_output=True, text=True, errors="replace", timeout=900, creationflags=NOWIN)
    if r.returncode != 0:
        last = ((r.stderr or r.stdout or "").strip().splitlines() or ["ошибка pip"])[-1]
        raise RuntimeError("не удалось установить %s: %s" % (pipname, last[:120]))
    try:
        import site
        site.addsitedir(site.getusersitepackages())
    except Exception:
        pass
    importlib.invalidate_caches()
    if lib_missing(mod):
        raise RuntimeError("%s установлен, но не найден — перезапустите программу" % pipname)


# ------------------------------------------------------------------ скачивание
def _download(url, dest, progress=None, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        got = 0
        while True:
            b = r.read(256 * 1024)
            if not b:
                break
            f.write(b)
            got += len(b)
            if progress and total:
                progress(got / total)
    if total and got != total:
        raise RuntimeError("загрузка оборвалась (%d из %d МБ) — проверьте интернет и повторите" % (got // 1048576, total // 1048576))


def _works(path):
    try:
        r = subprocess.run([path, "-version"], capture_output=True, timeout=30, creationflags=NOWIN)
        return r.returncode == 0
    except Exception:
        return False


def ensure_ffmpeg(progress=None):
    """Вернуть путь к рабочему ffmpeg, при необходимости скачав (Windows). Бросает исключение с понятным текстом."""
    p = ffmpeg_path()
    if p:
        if _works(p):
            return p
        if p.startswith(BIN):                      # свой файл повреждён — удаляем и качаем заново
            try:
                os.remove(p)
            except OSError:
                pass
        else:
            return p
    if not WIN:
        raise RuntimeError("ffmpeg не найден — установите его (sudo apt install ffmpeg)")
    os.makedirs(BIN, exist_ok=True)
    req = urllib.request.Request("https://pypi.org/pypi/imageio-ffmpeg/json", headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        j = json.loads(r.read().decode("utf-8"))
    url = next((u["url"] for u in j["urls"] if u["filename"].endswith("win_amd64.whl")), "")
    if not url:
        raise RuntimeError("не нашёл ffmpeg для Windows")
    whl = os.path.join(BIN, "ffmpeg.whl.part")
    try:
        _download(url, whl, progress, timeout=60)
        tmp = os.path.join(BIN, "ffmpeg.exe.part")
        with zipfile.ZipFile(whl) as z:
            name = next(n for n in z.namelist() if "/binaries/" in n and n.lower().endswith(".exe"))
            with z.open(name) as src, open(tmp, "wb") as out:
                shutil.copyfileobj(src, out, 1024 * 1024)
        if not _works(tmp):
            os.remove(tmp)
            raise RuntimeError("скачанный ffmpeg не запускается (антивирус мог его заблокировать)")
        os.replace(tmp, os.path.join(BIN, "ffmpeg.exe"))
    finally:
        try:
            os.remove(whl)
        except OSError:
            pass
    return ffmpeg_path()
