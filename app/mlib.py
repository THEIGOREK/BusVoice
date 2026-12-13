"""Библиотека музыки: свои файлы и папки, радиостанции, ссылки (редактируемые названия). Хранится в %APPDATA%\\BusVoiceProject\\music.json.
Ссылки на сайты (YouTube и др.) разбирает yt-dlp: альбом/плейлист раскрывается в список треков."""
import json
import os
import re
import subprocess
import urllib.request

from . import mtools, store

FILE = os.path.join(store.DIR, "music.json")
AUDIO_EXT = (".mp3", ".flac", ".wav", ".ogg", ".oga", ".opus", ".m4a", ".aac", ".wma", ".mp4", ".webm", ".mka", ".ape", ".aiff")


class Library:
    def __init__(self):
        self.data = dict(folders=[], files=[], stations=[], links=[], seq=1)
        self.scan = {}                     # папка -> [треки]; не хранится, пересканируется
        try:
            with open(FILE, encoding="utf-8") as f:
                self.data.update(json.load(f))
        except Exception:
            pass

    def save(self):
        try:
            os.makedirs(store.DIR, exist_ok=True)
            tmp = FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, FILE)
        except Exception:
            pass

    def new_id(self):
        self.data["seq"] = self.data.get("seq", 1) + 1
        return "i%d" % self.data["seq"]

    # --- свои файлы и папки
    def add_files(self, paths):
        have = set(self.data["files"])
        n = 0
        for p in paths:
            if p and p not in have and os.path.isfile(p):
                self.data["files"].append(p)
                have.add(p)
                n += 1
        self.save()
        return n

    def add_folder(self, path):
        if path and os.path.isdir(path) and path not in self.data["folders"]:
            self.data["folders"].append(path)
            self.save()
            return True
        return False

    def remove_folder(self, path):
        if path in self.data["folders"]:
            self.data["folders"].remove(path)
            self.scan.pop(path, None)
            self.save()

    def remove_file(self, path):
        if path in self.data["files"]:
            self.data["files"].remove(path)
            self.save()

    def scan_folder(self, path):
        out = []
        for dp, dn, fn in os.walk(path):
            dn.sort()
            for f in sorted(fn, key=str.lower):
                if f.lower().endswith(AUDIO_EXT):
                    out.append(os.path.join(dp, f))
        self.scan[path] = out
        return out

    # --- радио
    def add_station(self, title, url):
        self.data["stations"].append(dict(id=self.new_id(), title=title, url=url))
        self.save()

    # --- ссылки
    def add_link(self, title, url):
        it = dict(id=self.new_id(), title=title, url=url, entries=[], kind="single", resolved=False)
        self.data["links"].append(it)
        self.save()
        return it

    def find(self, group, iid):
        for it in self.data[group]:
            if it["id"] == iid:
                return it
        return None

    def remove(self, group, iid):
        self.data[group] = [x for x in self.data[group] if x["id"] != iid]
        self.save()

    def rename(self, group, iid, title):
        it = self.find(group, iid)
        if it and title.strip():
            it["title"] = title.strip()
            self.save()


def track_title(path):
    """Название из имени файла: без расширения, без «_», без пометок сайтов вроде (musportal.org)."""
    t = os.path.splitext(os.path.basename(path))[0]
    t = re.sub(r"\s*[\(\[]\s*[\w.-]+\.(?:org|ru|com|net|ua|su|me|fm|cc|info|biz|by|kz|pro|club|top|xyz)\s*[\)\]]\s*$", "", t, flags=re.I)
    t = re.sub(r"\s+", " ", t.replace("_", " ")).strip(" -–—")
    return t or os.path.splitext(os.path.basename(path))[0]


def fmt_time(sec):
    sec = int(max(0, sec))
    return "%d:%02d" % (sec // 60, sec % 60) if sec < 3600 else "%d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)


# ------------------------------------------------------------------ радио-плейлисты (.pls / .m3u)
def check_stream_url(url):
    """Если по ссылке отдаётся веб-страница (а не аудио) — сразу понятная ошибка вместо молчания."""
    low = url.lower().split("?")[0]
    if not low.startswith("http") or low.endswith((".m3u8", ".pls", ".m3u")):
        return
    try:
        req = urllib.request.Request(url, headers=dict(mtools.UA, **{"User-Agent": "Mozilla/5.0"}))
        with urllib.request.urlopen(req, timeout=8) as r:
            ct = (r.headers.get_content_type() or "").lower()
    except Exception:
        return                       # радио-серверы часто отвечают не по HTTP-стандарту — пусть разбирается ffmpeg
    if ct in ("text/html", "application/xhtml+xml"):
        raise RuntimeError("это страница сайта, а не радиопоток — нужна прямая ссылка на аудио (mp3/aac/m3u8/pls)")


def resolve_station_url(url):
    """Ссылки .pls/.m3u (не .m3u8) — это список адресов: берём первый поток. Остальное отдаём ffmpeg как есть."""
    low = url.lower().split("?")[0]
    if low.endswith((".pls", ".m3u")):
        try:
            req = urllib.request.Request(url, headers=mtools.UA)
            with urllib.request.urlopen(req, timeout=10) as r:
                txt = r.read(65536).decode("utf-8", "replace")
            m = re.search(r"^File\d*=(\S+)", txt, re.M | re.I) if low.endswith(".pls") else None
            if m:
                return m.group(1)
            for ln in txt.splitlines():
                ln = ln.strip()
                if ln and not ln.startswith("#") and ln.lower().startswith("http"):
                    return ln
        except Exception:
            pass
    return url


# ------------------------------------------------------------------ yt-dlp (как Python-модуль)
def _ydl(extra):
    import yt_dlp
    opts = {"quiet": True, "no_warnings": True, "skip_download": True, "noprogress": True, "socket_timeout": 20, "retries": 2}
    opts.update(extra)
    return yt_dlp.YoutubeDL(opts)


def _clean_err(e):
    msg = re.sub(r"\x1b\[[0-9;]*m", "", str(e)).strip()
    msg = re.sub(r"^ERROR:\s*", "", msg)
    return (msg.splitlines() or ["ошибка"])[-1][:200]


def expand(url):
    """Разобрать ссылку: -> dict(title, entries=[{title,url,duration}], kind='list'|'single')"""
    try:
        with _ydl({"extract_flat": "in_playlist", "ignoreerrors": True}) as ydl:
            j = ydl.extract_info(url, download=False)
    except Exception as e:
        raise RuntimeError(_clean_err(e))
    if not j:
        raise RuntimeError("не удалось разобрать ссылку (проверьте, что она открывается в браузере)")
    if j.get("entries") is not None:
        ents = []
        for e in list(j.get("entries") or []):
            if not e:
                continue
            u = e.get("url") or e.get("webpage_url") or ""
            if u and not u.startswith("http") and (e.get("ie_key") or "").lower() == "youtube":
                u = "https://www.youtube.com/watch?v=" + u
            if u:
                ents.append(dict(title=e.get("title") or u, url=u, duration=e.get("duration") or 0))
        return dict(title=j.get("title") or "", entries=ents, kind="list")
    return dict(title=j.get("title") or "", entries=[], kind="single", duration=j.get("duration") or 0)


def resolve_stream(url):
    """Получить прямой аудио-адрес одной записи: -> dict(url, headers, title, duration)"""
    try:
        with _ydl({"format": "bestaudio/best", "noplaylist": True}) as ydl:
            j = ydl.extract_info(url, download=False)
    except Exception as e:
        raise RuntimeError(_clean_err(e))
    if j and j.get("entries"):
        j = list(j["entries"])[0]
    if not j:
        raise RuntimeError("не нашёл звук по ссылке")
    u = j.get("url")
    if not u:
        fm = [f for f in (j.get("requested_formats") or j.get("formats") or []) if f.get("url")]
        if not fm:
            raise RuntimeError("не нашёл звук по ссылке")
        u = fm[-1]["url"]
    return dict(url=u, headers=j.get("http_headers") or {}, title=j.get("title") or "", duration=j.get("duration") or 0)
