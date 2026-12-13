"""Обновления из GitHub (репозиторий THEIGOREK/BusVoice-Project, раздел Releases).

Проверка: берём последний релиз, сравниваем тег (v0.4.0) с VERSION.
Установка:
  * собранный .exe — скачиваем BusVoiceProject.exe из релиза и подменяем им себя через маленький .bat
    (запущенный exe нельзя перезаписать, поэтому bat ждёт закрытия программы, заменяет файл и запускает её снова);
  * запуск из исходников (разработчик) — скачиваем архив исходников релиза и обновляем app/, assets/, main.py и т.п.
Описание релиза (что добавилось) берётся из текста релиза на GitHub."""
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

from .version import VERSION, REPO

API = "https://api.github.com/repos/%s/releases/latest" % REPO
UA = {"User-Agent": "BusVoiceProject-updater", "Accept": "application/vnd.github+json"}
EXE_NAME = "BusVoiceProject.exe"
# что обновляется при запуске из исходников (папки и файлы проекта; пользовательские настройки лежат в %APPDATA%)
SRC_KEEP = ("app", "assets", "tools", "main.py", "requirements.txt", "README.md", "DEV_NOTES.md", "CHANGELOG.md")


def parse(v):
    """'v0.4.1' -> (0, 4, 1)"""
    nums = re.findall(r"\d+", str(v))
    return tuple(int(x) for x in nums[:4]) or (0,)


def is_newer(tag, cur=VERSION):
    return parse(tag) > parse(cur)


def clean_notes(body):
    """Markdown релиза -> простой читаемый текст."""
    out = []
    for ln in (body or "").replace("\r", "").split("\n"):
        s = ln.strip()
        if not s or s.startswith("<!--") or s.lower().startswith("**full changelog"):
            continue
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
        s = re.sub(r"^#{1,6}\s*", "", s)
        s = s.replace("**", "").replace("__", "").replace("`", "")
        s = re.sub(r"^[-*+]\s+", "\u2022 ", s)
        out.append(s)
    return out


def check(timeout=10):
    """Возвращает dict: ok, error, available, version, tag, notes(list), asset_url, size, page."""
    try:
        req = urllib.request.Request(API, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            j = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        code = getattr(e, "code", None)
        if code == 404:
            return dict(ok=True, available=False, error="")        # релизов ещё нет
        return dict(ok=False, available=False, error="%s" % (e,))
    tag = str(j.get("tag_name") or "")
    asset, size = "", 0
    for a in j.get("assets") or []:
        if str(a.get("name", "")).lower() == EXE_NAME.lower():
            asset, size = a.get("browser_download_url", ""), int(a.get("size") or 0)
    return dict(ok=True, error="", available=is_newer(tag), version=tag.lstrip("vV"), tag=tag,
                notes=clean_notes(j.get("body")), asset_url=asset, size=size,
                zip_url=j.get("zipball_url", ""), page=j.get("html_url", ""))


def _download(url, dest, progress=None, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        got = 0
        while True:
            chunk = r.read(64 * 1024)
            if not chunk:
                break
            f.write(chunk)
            got += len(chunk)
            if progress and total:
                progress(got / total)


def frozen():
    return bool(getattr(sys, "frozen", False))


def install(info, progress=None):
    """Скачать и подготовить обновление. Возвращает ("restart", bat_path) для exe, ("restart", None) для исходников.
    Бросает исключение с понятным текстом при ошибке."""
    if frozen():
        if not info.get("asset_url"):
            raise RuntimeError("в релизе нет файла %s" % EXE_NAME)
        target = os.path.abspath(sys.executable)
        new = target + ".new"
        _download(info["asset_url"], new, progress)
        if os.path.getsize(new) < 1_000_000:
            os.remove(new)
            raise RuntimeError("скачанный файл повреждён")
        bat = os.path.join(tempfile.gettempdir(), "busvoice_update.bat")
        with open(bat, "w", encoding="cp866", errors="replace") as f:
            f.write(
                "@echo off\r\nset N=0\r\n:retry\r\nping 127.0.0.1 -n 2 >nul\r\n"
                'move /y "%s" "%s" >nul 2>nul\r\n'
                "if errorlevel 1 (set /a N+=1 & if %%N%% LSS 40 goto retry)\r\n"
                'start "" "%s"\r\n(goto) 2>nul & del "%%~f0"\r\n' % (new, target, target))
        return "restart", bat
    # из исходников обновляться через программу нельзя (релизы содержат только exe) — разработчик обновляется через git
    raise RuntimeError("запуск из исходников: обновляйтесь через git, а у игроков кнопка работает")


def restart(bat):
    """Запустить обновлённую программу (в exe — через bat после закрытия, из исходников — новым процессом python)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("_MEI") and not k.startswith("_PYI")}
    flags = 0x08000000 if sys.platform == "win32" else 0        # CREATE_NO_WINDOW
    if bat:
        subprocess.Popen(["cmd", "/c", bat], env=env, creationflags=flags, close_fds=True)
    else:
        main = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
        subprocess.Popen([sys.executable, main], env=env, creationflags=flags, close_fds=True)
