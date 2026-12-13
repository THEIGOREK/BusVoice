"""Очередь озвучки: сигнал -> «Следующая остановка» -> название остановки (файл или голос), с паузами.
Работает в отдельном потоке, любой звук можно оборвать."""
import os
import queue
import sys
import threading
import time

from . import tts

_ALIAS = "bvp_ann"


def _mci(cmd):
    import ctypes
    buf = ctypes.create_unicode_buffer(128)
    err = ctypes.windll.winmm.mciSendStringW(cmd, buf, 127, 0)
    return err, buf.value


class Announcer:
    def __init__(self):
        self.q = queue.Queue()
        self.cancel = threading.Event()
        self.proc = None
        self.busy = False
        self.volume = 80
        self.on_edge_fail = None          # вызывается (из потока), если нейроголос недоступен
        threading.Thread(target=self._run, daemon=True).start()

    # ---- управление
    def say(self, items, interrupt=True):
        """items: [("file", путь) | ("text", текст, язык, голос) | ("sleep", сек)]"""
        if interrupt:
            self.stop()
        else:
            while self.q.qsize() >= 2:          # не копим очередь: оставляем только свежие фразы, текущая договаривается до конца
                try:
                    self.q.get_nowait()
                except queue.Empty:
                    break
        self.q.put(list(items))

    def stop(self):
        try:
            while True:
                self.q.get_nowait()
        except queue.Empty:
            pass
        self.cancel.set()
        try:
            if self.proc and self.proc.poll() is None:
                self.proc.kill()
        except Exception:
            pass
        if sys.platform == "win32":
            try:
                _mci("stop %s" % _ALIAS)
                _mci("close %s" % _ALIAS)
            except Exception:
                pass

    # ---- поток воспроизведения
    def _run(self):
        while True:
            items = self.q.get()
            self.cancel.clear()
            self.busy = True
            try:
                self._play_all(items)
            except Exception:
                pass
            self.busy = False

    def _play_all(self, items):
        """Фразы синтезируются сразу и параллельно — пока играет сигнал. Если нейроголос не ответил хотя бы на одну,
        ВСЁ объявление читается одним голосом Windows (того же пола), а не вперемешку разными голосами."""
        res, ths = {}, []
        if tts.edge_available():
            def work(k, it):
                res[k] = tts.synth_edge(it[1], it[3])

            for k, it in enumerate(items):
                if it[0] == "text":
                    t = threading.Thread(target=work, args=(k, it), daemon=True)
                    t.start()
                    ths.append(t)
        decided, use_win = False, not tts.edge_available()
        for k, it in enumerate(items):
            if self.cancel.is_set():
                return
            if it[0] != "text":
                self._play(it)
                continue
            if not decided:
                for t in ths:
                    while t.is_alive() and not self.cancel.is_set():
                        t.join(0.05)
                if self.cancel.is_set():
                    return
                decided = True
                if ths and any(v is None for v in res.values()):
                    use_win = True
                    if self.on_edge_fail:
                        self.on_edge_fail()
            if use_win or not res.get(k):
                self._speak_windows(it[1], it[2], it[3])
            else:
                self._play_file(res[k])

    def _sleep(self, sec):
        end = time.time() + sec
        while time.time() < end and not self.cancel.is_set():
            time.sleep(0.03)

    def _play(self, it):
        kind = it[0]
        if kind == "sleep":
            self._sleep(it[1])
        elif kind == "file":
            self._play_file(it[1])
        elif kind == "text":
            self._speak(it[1], it[2], it[3])
        elif kind == "wtext":
            self._speak_windows(it[1], it[2], it[3])

    def _play_file(self, path):
        if sys.platform != "win32" or not os.path.isfile(path):
            return
        _mci("close %s" % _ALIAS)
        err, _ = _mci('open "%s" alias %s' % (path.replace('"', ""), _ALIAS))
        if err:
            return
        _mci("setaudio %s volume to %d" % (_ALIAS, max(0, min(1000, int(self.volume) * 10))))
        _mci("play %s" % _ALIAS)
        time.sleep(0.05)
        while not self.cancel.is_set():
            _, mode = _mci("status %s mode" % _ALIAS)
            if mode != "playing":
                break
            time.sleep(0.04)
        _mci("close %s" % _ALIAS)

    def _speak(self, text, lang, voice):
        path = tts.synth_edge(text, voice) if tts.edge_available() else None
        if path:
            return self._play_file(path)
        if self.on_edge_fail:
            self.on_edge_fail()
        self._speak_windows(text, lang, voice)

    def _speak_windows(self, text, lang, voice):
        """Запасной голос Windows — того же пола, что и выбранный нейроголос."""
        self.proc = tts.speak_proc(text, lang, self.volume, tts.gender_of(voice))
        while self.proc and self.proc.poll() is None and not self.cancel.is_set():
            time.sleep(0.04)
