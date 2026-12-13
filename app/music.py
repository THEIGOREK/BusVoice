"""Раздел «Музыка»: очередь, перемешивание/повтор, радио, ссылки, свои папки; приглушение под информатора.
Без Tk: диалоги и уведомления даёт приложение (app). Экран получает готовую модель через view_model()."""
import os
import random
import threading
import time
from urllib.parse import urlparse

from . import mlib, mtools
from .mengine import Engine

TABS = ("local", "radio", "links")
DEV_TABS = ("yandex", "vk", "spotify")


def plural(n, f1, f2, f5, lang="ru"):
    """1 трек / 2 трека / 5 треков (рус., укр.); en: 1 track / 2 tracks"""
    if lang == "en":
        return f1 if n == 1 else f5
    n10, n100 = n % 10, n % 100
    if n10 == 1 and n100 != 11:
        return f1
    if 2 <= n10 <= 4 and not 12 <= n100 <= 14:
        return f2
    return f5


class Controller:
    def __init__(self, app):
        self.app = app
        self.lib = mlib.Library()
        self.eng = Engine()
        self.tab, self.view = "local", None
        self.queue, self.qi, self.cur = [], -1, None
        self.shuffle, self.repeat = False, "off"
        self.prep = None                 # dict(msg, frac): идёт скачивание ffmpeg/yt-dlp
        self.err = ""
        self.busy = set()                # id ссылок/папок, которые разбираются сейчас
        self._tok = 0
        self._pending = None
        self._rev = 1
        self._last = None
        self._rows_cache = (None, [])
        self.scanned = False

    # ------------------------------------------------------------ служебное
    def bump(self):
        self._rev += 1

    def tr(self, k):
        return self.app.tr(k)

    def ntr(self, n):
        """«N трек/трека/треков» с правильным склонением"""
        lang = self.app.data.get("lang", "ru")
        return "%d %s" % (n, plural(n, self.tr("mu_tr1"), self.tr("mu_tr2"), self.tr("mu_tr5"), lang))

    def start(self):
        """Вызывается один раз при запуске: пересканируем папки в фоне, раз в неделю обновляем yt-dlp."""
        for f in list(self.lib.data["folders"]):
            self._scan(f)

    def _scan(self, path):
        self.busy.add("scan:" + path)
        self.bump()

        def work():
            self.lib.scan_folder(path)
            self.busy.discard("scan:" + path)
            self.bump()
        threading.Thread(target=work, daemon=True).start()

    def close(self):
        self.eng.close()

    # ------------------------------------------------------------ строки списка
    def _local_tracks(self, which):
        out = []
        if which == "all":
            for f in self.lib.data["folders"]:
                out += self._ft(self.lib.scan.get(f, []))
            out += self._ft(self.lib.data["files"])
        elif which == "files":
            out = self._ft(self.lib.data["files"])
        else:
            out = self._ft(self.lib.scan.get(which, []))
        return out

    @staticmethod
    def _ft(paths):
        return [dict(k="file", src=p, title=mlib.track_title(p), sub=os.path.basename(os.path.dirname(p)), live=False, id="f:" + p) for p in paths]

    def rows(self):
        key = (self._rev, self.tab, self.view)
        if self._rows_cache[0] == key:
            return self._rows_cache[1]
        L, rows = self.lib, []
        if self.tab == "local":
            if self.view is None:
                n_all = sum(len(L.scan.get(f, [])) for f in L.data["folders"]) + len(L.data["files"])
                if L.data["folders"]:
                    rows.append(dict(t="group", title=self.tr("mu_all"), sub=self.ntr(n_all), go=("all",), id="all"))
                    for f in L.data["folders"]:
                        sub = self.tr("mu_resolving") if "scan:" + f in self.busy else self.ntr(len(L.scan.get(f, [])))
                        rows.append(dict(t="group", title=os.path.basename(f.rstrip("\\/")) or f, sub=sub + "  ·  " + f, go=("folder", f), id="d:" + f, can_del=True))
                for t in self._ft(L.data["files"]):             # отдельные файлы лежат прямо в списке
                    rows.append(dict(t="track", track=t, title=t["title"], sub=t["sub"], id=t["id"], can_del=True))
            else:
                which = self.view[1] if self.view[0] == "folder" else self.view[0]
                for t in self._local_tracks(which):
                    rows.append(dict(t="track", track=t, title=t["title"], sub=t["sub"], id=t["id"], can_del=(self.view[0] == "all" and t["src"] in L.data["files"])))
        elif self.tab == "radio":
            for s in L.data["stations"]:
                t = dict(k="station", src=s["url"], title=s["title"], sub=urlparse(s["url"]).netloc, live=True, id="s:" + s["id"])
                rows.append(dict(t="track", track=t, title=s["title"], sub=t["sub"], id=t["id"], can_ren=True, can_del=True, iid=s["id"], group="stations"))
        else:
            if self.view is None:
                for it in L.data["links"]:
                    if it.get("kind") == "list":
                        sub = self.ntr(len(it.get("entries", [])))
                        rows.append(dict(t="group", title=it["title"], sub=sub, go=("link", it["id"]), id="l:" + it["id"], can_ren=True, can_del=True, iid=it["id"], group="links"))
                    else:
                        sub = self.tr("mu_resolving") if it["id"] in self.busy else urlparse(it["url"]).netloc
                        t = dict(k="ytdlp", src=it["url"], title=it["title"], sub=sub, live=False, id="y:" + it["id"])
                        rows.append(dict(t="track", track=t, title=it["title"], sub=sub, id=t["id"], can_ren=True, can_del=True, iid=it["id"], group="links"))
            else:
                it = L.find("links", self.view[1])
                for e in (it or {}).get("entries", []):
                    t = dict(k="ytdlp", src=e["url"], title=e["title"], sub=mlib.fmt_time(e["duration"]) if e.get("duration") else "", live=False, id="e:" + e["url"])
                    rows.append(dict(t="track", track=t, title=e["title"], sub=t["sub"], id=t["id"]))
        self._rows_cache = (key, rows)
        return rows

    def view_title(self):
        if self.view is None:
            return ""
        if self.view[0] == "all":
            return self.tr("mu_all")
        if self.view[0] == "files":
            return self.tr("mu_files")
        if self.view[0] == "folder":
            return os.path.basename(self.view[1].rstrip("\\/")) or self.view[1]
        it = self.lib.find("links", self.view[1])
        return it["title"] if it else ""

    def toolbar(self):
        if self.tab == "local":
            return [("mu:add_files", "mu_add_files"), ("mu:add_folder", "mu_add_folder")] if self.view is None else []
        if self.tab == "radio":
            return [("mu:add_station", "mu_add_station")]
        return [("mu:add_link", "mu_add_link")] if self.view is None else [("mu:refresh", "mu_refresh")]

    def view_model(self):
        s = self.eng.snapshot()
        cur = self.cur
        now = dict(title=(cur or {}).get("title") or self.tr("mu_nothing"), state=s["state"], pos=s["pos"], dur=s["dur"], live=s["live"], duck=s["duck"],
                   has=bool(cur))
        sig = (self._rev, self.tab, self.view, s["state"], int(s["pos"]), self.prep and int((self.prep.get("frac") or 0) * 100), self.err,
               self.shuffle, self.repeat, s["duck"], cur and cur.get("id"))
        return dict(sig=sig, tab=self.tab, view=self.view, view_key=(self.tab, self.view), title=self.view_title(), can_back=self.view is not None,
                    toolbar=self.toolbar(), rows=self.rows(), now=now, prep=self.prep, err=self.err or (s["error"] if s["state"] == "error" else ""),
                    shuffle=self.shuffle, repeat=self.repeat, playing_id=(cur or {}).get("id"))

    # ------------------------------------------------------------ воспроизведение
    def _queue_from_rows(self, clicked_id):
        tr = [r["track"] for r in self.rows() if r["t"] == "track"]
        self.queue = tr
        self.qi = next((i for i, t in enumerate(tr) if t["id"] == clicked_id), 0)

    def play_row(self, idx):
        rows = self.rows()
        if not (0 <= idx < len(rows)):
            return
        r = rows[idx]
        if r["t"] == "group":
            self.view = r["go"]
            self.bump()
            return
        self._queue_from_rows(r["id"])
        self._start(self.queue[self.qi])

    def _start(self, t):
        self.cur, self.err = t, ""
        self._tok += 1
        tok = self._tok
        self.bump()
        libs = [(m, p) for m, p in (("miniaudio", "miniaudio"),) + ((("yt_dlp", "yt-dlp"),) if t["k"] == "ytdlp" else ()) if mtools.lib_missing(m)]
        need_ff = not mtools.ffmpeg_path()
        if need_ff or libs:
            self._pending = t
            self._prepare(need_ff, libs, tok)
            return

        def work():
            try:
                src, hdr, dur = t["src"], None, 0
                if t["k"] == "station":
                    src = mlib.resolve_station_url(src)
                    mlib.check_stream_url(src)
                elif t["k"] == "ytdlp":
                    info = mlib.resolve_stream(src)
                    src, hdr, dur = info["url"], info["headers"], info["duration"]
                if tok != self._tok:
                    return
                self.eng.play(src, title=t["title"], headers=hdr, live=t["live"], fx=(t["k"] == "station"), duration=dur)
            except Exception as e:
                if tok == self._tok:
                    self.err = "%s" % e
                    self.bump()
        threading.Thread(target=work, daemon=True).start()

    def _prepare(self, need_ff, libs, tok):
        """Подготовка один раз: недостающие модули (при запуске из исходников) и ffmpeg. Потом запускаем отложенный трек."""
        def work():
            try:
                for mod, pipname in libs:
                    self.prep = dict(msg=pipname, frac=None)
                    self.bump()
                    mtools.install_lib(mod, pipname)
                if need_ff:
                    self.prep = dict(msg="ffmpeg", frac=0.0)
                    mtools.ensure_ffmpeg(lambda f: self._prog("ffmpeg", f))
                self.prep = None
                self.bump()
                if self._pending and tok == self._tok:
                    t, self._pending = self._pending, None
                    self._start(t)
            except Exception as e:
                self.prep = None
                self.err = "%s" % e
                self.bump()
        threading.Thread(target=work, daemon=True).start()

    def _prog(self, what, f):
        self.prep = dict(msg=what, frac=f)

    def toggle(self):
        if self.eng.state in ("playing", "loading", "paused"):
            self.eng.toggle()
        elif self.queue and 0 <= self.qi < len(self.queue):
            self._start(self.queue[self.qi])
        self.bump()

    def next(self, auto=False):
        if not self.queue:
            return
        if auto and self.repeat == "one":
            return self._start(self.queue[self.qi])
        n = len(self.queue)
        if self.shuffle and n > 1:
            ni = random.choice([i for i in range(n) if i != self.qi])
        else:
            ni = self.qi + 1
            if ni >= n:
                if self.repeat == "all" or not auto:
                    ni = 0
                else:
                    self.eng.stop()
                    self.bump()
                    return
        self.qi = ni
        self._start(self.queue[ni])

    def prev(self):
        if not self.queue:
            return
        if self.eng.position() > 3 and not self.eng.live:
            return self._start(self.queue[self.qi])
        self.qi = (self.qi - 1) % len(self.queue)
        self._start(self.queue[self.qi])

    def tick(self):
        """Каждые ~150 мс: приглушаем музыку под озвучку, переключаем треки. Возвращает True, если нужна перерисовка."""
        ann = getattr(self.app, "ann", None)
        self.eng.set_duck(bool(ann and ann.busy))
        ev = self.eng.pop_event()
        if ev == "ended":
            self.next(auto=True)
        elif ev == "error":
            self.err = self.eng.error
            self.bump()
        s = (self.eng.state, int(self.eng.position()), self._rev, self.eng._duck_target)
        ch = s != self._last
        self._last = s
        return ch

    # ------------------------------------------------------------ действия из интерфейса
    def action(self, id):
        a = self.app
        if id.startswith("mu:tab:"):
            self.tab, self.view = id[7:], None
        elif id == "mu:back":
            self.view = None
        elif id == "mu:add_files":
            if self.lib.add_files(a.pick_files()):
                self._scan_all_hint()
        elif id == "mu:add_folder":
            p = a.pick_folder()
            if p and self.lib.add_folder(p):
                self._scan(p)
        elif id == "mu:add_station":
            v = a.ask_fields(self.tr("mu_dlg_station"), [(self.tr("mu_f_name"), ""), (self.tr("mu_f_stream"), "")])
            if v and v[1].strip():
                url = v[1].strip()
                self.lib.add_station(v[0].strip() or urlparse(url).netloc or url, url)
        elif id == "mu:add_link":
            v = a.ask_fields(self.tr("mu_dlg_link"), [(self.tr("mu_f_name_opt"), ""), (self.tr("mu_f_link"), "")])
            if v and v[1].strip():
                it = self.lib.add_link(v[0].strip(), v[1].strip())
                self._resolve_link(it)
        elif id == "mu:refresh":
            it = self.lib.find("links", self.view[1]) if self.view else None
            if it:
                self._resolve_link(it, keep_title=True)
        elif id.startswith("mu:row:"):
            self.play_row(int(id[7:]))
        elif id.startswith("mu:ren:") or id.startswith("mu:del:"):
            self._row_edit(id[3:6], int(id[7:]))
        elif id == "mu:play":
            self.toggle()
        elif id == "mu:next":
            self.next()
        elif id == "mu:prev":
            self.prev()
        elif id == "mu:shuffle":
            self.shuffle = not self.shuffle
        elif id == "mu:repeat":
            self.repeat = {"off": "all", "all": "one", "one": "off"}[self.repeat]
        elif id == "mu:seek":
            d = self.eng.duration
            if d and not self.eng.live:
                self.eng.seek(self.app.data.get("m_seek", 0) / 1000.0 * d)
        elif id == "mu:vol":
            self.eng.set_volume(self.app.data.get("m_volume", 80) / 100.0)
        self.bump()

    def _scan_all_hint(self):
        self.bump()

    def _row_edit(self, what, idx):
        rows = self.rows()
        if not (0 <= idx < len(rows)):
            return
        r, a = rows[idx], self.app
        if what == "ren" and r.get("can_ren"):
            v = a.ask_fields(self.tr("mu_dlg_rename"), [(self.tr("mu_f_name"), r["title"])])
            if v and v[0].strip():
                self.lib.rename(r["group"], r["iid"], v[0])
        elif what == "del" and r.get("can_del"):
            if not a.confirm(self.tr("mu_confirm_del") % r["title"]):
                return
            if r["id"].startswith("d:"):
                self.lib.remove_folder(r["id"][2:])
            elif r["id"].startswith("f:"):
                self.lib.remove_file(r["id"][2:])
            else:
                self.lib.remove(r["group"], r["iid"])
        self.bump()

    def row_menu(self, idx):
        """Пункты контекстного меню строки: [(метка, id действия)]"""
        rows = self.rows()
        if not (0 <= idx < len(rows)):
            return []
        r = rows[idx]
        m = [(self.tr("mu_m_play" if r["t"] == "track" else "mu_m_open"), "mu:row:%d" % idx)]
        if r.get("can_ren"):
            m.append((self.tr("mu_rename"), "mu:ren:%d" % idx))
        if r.get("can_del"):
            m.append((self.tr("mu_remove"), "mu:del:%d" % idx))
        return m

    def _resolve_link(self, it, keep_title=False):
        iid = it["id"]
        self.busy.add(iid)
        self.bump()

        def work():
            try:
                if mtools.lib_missing("yt_dlp"):
                    self.prep = dict(msg="yt-dlp", frac=None)
                    self.bump()
                    mtools.install_lib("yt_dlp", "yt-dlp")
                    self.prep = None
                info = mlib.expand(it["url"])
                it["kind"], it["entries"], it["resolved"] = info["kind"], info["entries"], True
                if not it["title"].strip() or (not keep_title and not it["title"]):
                    it["title"] = info["title"] or it["url"]
                elif not keep_title and it["title"] == it["url"]:
                    it["title"] = info["title"] or it["url"]
                if not it["title"]:
                    it["title"] = info["title"] or it["url"]
                self.lib.save()
            except Exception as e:
                self.prep = None
                self.err = "%s" % e
                if not it["title"]:
                    it["title"] = it["url"]
                self.lib.save()
            self.busy.discard(iid)
            self.bump()
        threading.Thread(target=work, daemon=True).start()
