"""Движок музыки: ffmpeg декодирует что угодно (файл, радиопоток, ссылку) в PCM, miniaudio выводит звук.
Плавное приглушение (duck), пауза, перемотка, громкость, эффект «радио ищет станцию». Опрос состояния — snapshot()."""
import os
import re
import subprocess
import sys
import threading
import time

try:
    import audioop            # есть в Python 3.12 (сборка использует 3.12)
except ImportError:           # pragma: no cover
    audioop = None

from . import mtools, radiofx

SR, CH, BPF = 44100, 2, 4
BUF_MAX = SR * BPF * 3        # читаем с запасом ~3 секунды
DUCK_LEVEL = 0.22             # во сколько раз тише, пока говорит информатор
LOCK_FADE = 0.5               # секунд перехода от шипения к станции


def _mul(b, g):
    if g >= 0.999 and g <= 1.001:
        return b
    if audioop:
        return audioop.mul(b, 2, g)
    import array
    a = array.array("h", b)
    for i in range(len(a)):
        a[i] = max(-32768, min(32767, int(a[i] * g)))
    return a.tobytes()


def _add(a, b):
    if audioop:
        return audioop.add(a, b, 2)
    import array
    x, y = array.array("h", a), array.array("h", b)
    for i in range(len(x)):
        x[i] = max(-32768, min(32767, x[i] + y[i]))
    return x.tobytes()


def _friendly(line):
    """Понятное сообщение вместо технической строки ffmpeg."""
    low = line.lower()
    if "invalid data found" in low:
        return "по ссылке не звук (возможно, это страница сайта) — нужна прямая ссылка на аудио"
    if any(k in low for k in ("404", "not found")):
        return "ссылка не найдена (404) — проверьте адрес"
    if any(k in low for k in ("403", "forbidden", "401", "unauthorized")):
        return "доступ закрыт сервером (403) — ссылка недоступна из программы"
    if any(k in low for k in ("connection refused", "timed out", "timeout", "name or service not known", "could not resolve", "failed to resolve")):
        return "нет соединения с сервером — проверьте интернет и ссылку"
    if "no such file" in low:
        return "файл не найден: " + line.split(":")[0][:80]
    return line[:160]


class Engine:
    def __init__(self):
        self.volume = 0.8
        self._duck_target = 1.0
        self._duck = 1.0
        self.state = "idle"        # idle / loading / playing / paused / ended / error
        self.title = ""
        self.duration = 0.0
        self.live = False
        self.error = ""
        self._buf = bytearray()
        self._lock = threading.Lock()
        self._proc = None
        self._gid = 0
        self._eof = False
        self._got_data = False
        self._frames = 0           # сыграно кадров с начала текущего запуска ffmpeg
        self._base = 0.0           # смещение (после перемотки)
        self._paused = False
        self._dev = None
        self._fx = None            # (intro, loop) для радио
        self._fx_pos = 0
        self._fx_lp = 0
        self._fx_phase = "off"     # off / intro / loop / fade
        self._fx_fade = 0.0
        self._event = None
        self._src = None

    # ---------------------------------------------------------------- устройство вывода
    def _ensure_device(self):
        if self._dev:
            return
        import miniaudio
        kw = dict(output_format=miniaudio.SampleFormat.SIGNED16, nchannels=CH, sample_rate=SR, buffersize_msec=90)
        if os.environ.get("BV_AUDIO_NULL"):                    # проверка без звуковой карты (разработка)
            kw["backends"] = [miniaudio.Backend.NULL]
        dev = miniaudio.PlaybackDevice(**kw)
        gen = self._pcm()
        next(gen)
        dev.start(gen)
        self._dev = dev

    def close(self):
        self.stop()
        if self._dev:
            try:
                self._dev.close()
            except Exception:
                pass
            self._dev = None

    # ---------------------------------------------------------------- управление
    def play(self, src, title="", headers=None, live=False, fx=False, start=0.0, duration=0.0):
        """src — путь к файлу или URL. fx=True — эффект настройки радио, пока подключаемся."""
        ff = mtools.ffmpeg_path()
        if not ff:
            raise RuntimeError("нет ffmpeg")
        self._ensure_device()
        self._kill()
        with self._lock:
            self._gid += 1
            gid = self._gid
            self._buf = bytearray()
            self._eof = False
            self._got_data = False
            self._frames = 0
            self._base = float(start)
            self._paused = False
            self.error = ""
            self.title = title
            self.live = live
            self.duration = float(duration or 0)
            self._src = dict(src=src, title=title, headers=headers, live=live, fx=fx, duration=duration)
            self.state = "loading"
            self._event = None
            if fx:
                self._fx = radiofx.make()
                self._fx_pos, self._fx_phase, self._fx_fade = 0, "intro", 0.0
            else:
                self._fx_phase = "off"
        cmd = [ff, "-hide_banner", "-nostdin", "-loglevel", "info"]
        if str(src).lower().startswith(("http://", "https://")):
            cmd += ["-user_agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "5", "-rw_timeout", "15000000"]
            if headers:
                cmd += ["-headers", "".join("%s: %s\r\n" % (k, v) for k, v in headers.items())]
        if start and not live:
            cmd += ["-ss", "%.2f" % start]
        cmd += ["-i", src, "-vn", "-f", "s16le", "-ac", str(CH), "-ar", str(SR), "-"]
        self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                      creationflags=mtools.NOWIN)
        threading.Thread(target=self._read_out, args=(gid, self._proc), daemon=True).start()
        threading.Thread(target=self._read_err, args=(gid, self._proc), daemon=True).start()

    def _kill(self):
        p, self._proc = self._proc, None
        if p and p.poll() is None:
            try:
                p.kill()
            except Exception:
                pass

    def stop(self):
        self._kill()
        with self._lock:
            self._gid += 1
            self._buf = bytearray()
            self.state = "idle"
            self._fx_phase = "off"

    def pause(self):
        if self.state in ("playing", "loading"):
            self._paused = True
            self.state = "paused"

    def resume(self):
        if self.state == "paused":
            self._paused = False
            self.state = "playing" if self._got_data else "loading"

    def toggle(self):
        if self.state == "paused":
            self.resume()
        elif self.state in ("playing", "loading"):
            self.pause()

    def seek(self, sec):
        """Перемотка (только для файлов/записей): перезапуск ffmpeg с нужной секунды."""
        if not self._src or self.live or self.state in ("idle", "error"):
            return
        s = dict(self._src)
        was_paused = self._paused
        self.play(s["src"], s["title"], s["headers"], s["live"], False, max(0.0, sec), s.get("duration") or self.duration)
        if was_paused:
            self.pause()

    def set_volume(self, v):
        self.volume = max(0.0, min(1.0, float(v)))

    def set_duck(self, on):
        self._duck_target = DUCK_LEVEL if on else 1.0

    def position(self):
        return self._base + self._frames / float(SR)

    def snapshot(self):
        return dict(state=self.state, title=self.title, pos=self.position(), dur=self.duration, live=self.live,
                    error=self.error, duck=self._duck_target < 1.0)

    def pop_event(self):
        e, self._event = self._event, None
        return e

    # ---------------------------------------------------------------- потоки ffmpeg
    def _read_out(self, gid, proc):
        out = proc.stdout
        try:
            while gid == self._gid:
                if len(self._buf) > BUF_MAX:
                    time.sleep(0.02)
                    continue
                chunk = out.read(16384)
                if not chunk:
                    break
                with self._lock:
                    if gid != self._gid:
                        return
                    self._buf += chunk
                    self._got_data = True
        except Exception:
            pass
        with self._lock:
            if gid == self._gid:
                self._eof = True

    def _read_err(self, gid, proc):
        last = ""
        try:
            for raw in iter(proc.stderr.readline, b""):
                line = raw.decode("utf-8", "replace").strip()
                if not line:
                    continue
                m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", line)
                if m and gid == self._gid and not self.duration and not self.live:
                    self.duration = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
                if not line.startswith(("size=", "frame=", "[out#", "Output", "Stream mapping", "Press ")):
                    last = line
        except Exception:
            pass
        proc.wait()
        with self._lock:
            if gid == self._gid and not self._got_data and proc.returncode not in (0, None):
                self.error = _friendly(last) if last else "не удалось открыть источник"
                self.state = "error"
                self._fx_phase = "off"
                self._event = "error"
            elif gid == self._gid and not self._got_data:
                self.error = _friendly(last) if last else "пустой поток"
                self.state = "error"
                self._fx_phase = "off"
                self._event = "error"

    # ---------------------------------------------------------------- вывод PCM
    def _pcm(self):
        required = yield b""
        while True:
            required = yield self._take(required * BPF)

    def _slew(self, dt):
        if self._duck < self._duck_target:
            self._duck = min(self._duck_target, self._duck + dt / 0.9)       # возвращаем громкость плавно
        elif self._duck > self._duck_target:
            self._duck = max(self._duck_target, self._duck - dt / 0.22)      # приглушаем быстро

    def _take(self, n):
        frames = n // BPF
        dt = frames / float(SR)
        self._slew(dt)
        gain = self.volume * self._duck
        silence = bytes(n)
        with self._lock:
            st = self.state
            if st in ("idle", "ended", "error", "paused"):
                return silence
            stream = b""
            fx = b""
            # --- эффект радио
            if self._fx_phase != "off" and self._fx:
                intro, loop = self._fx
                if self._fx_phase == "intro":
                    seg = intro[self._fx_pos:self._fx_pos + n]
                    self._fx_pos += len(seg)
                    if len(seg) < n:
                        self._fx_phase = "loop"
                        self._fx_lp = 0
                        seg += self._loop(loop, self._fx_lp, n - len(seg))
                        self._fx_lp += n - len(seg)
                    fx = seg
                else:
                    fx = self._loop(loop, self._fx_lp, n)
                    self._fx_lp = (self._fx_lp + n) % len(loop)
                ready = self._got_data and len(self._buf) >= n
                locked = self._fx_phase == "loop" or self._fx_pos / float(SR * BPF) >= radiofx.LOCK_AT
                if ready and locked and self._fx_phase != "fade":
                    self._fx_phase, self._fx_fade = "fade", 0.0
            # --- настоящий поток
            take_stream = self._fx_phase in ("off", "fade")
            if take_stream:
                if len(self._buf) >= n:
                    stream = bytes(self._buf[:n])
                    del self._buf[:n]
                    self._frames += frames
                    if self.state == "loading":
                        self.state = "playing"
                elif self._eof:
                    stream = bytes(self._buf) + bytes(n - len(self._buf))
                    played = len(self._buf) // BPF
                    self._buf = bytearray()
                    self._frames += played
                    self.state = "ended"
                    self._event = "ended"
                else:
                    stream = silence                       # подгружаем (недобор буфера)
            # --- микс
            out = silence
            if self._fx_phase == "fade":
                self._fx_fade = min(1.0, self._fx_fade + dt / LOCK_FADE)
                out = _add(_mul(stream, self._fx_fade), _mul(fx, 1.0 - self._fx_fade))
                if self._fx_fade >= 1.0:
                    self._fx_phase = "off"
                    if self.state == "loading":
                        self.state = "playing"
            elif self._fx_phase in ("intro", "loop"):
                out = fx
            else:
                out = stream
        if len(out) != n:
            out = (out + silence)[:n]
        return _mul(out, gain)

    @staticmethod
    def _loop(loop, pos, n):
        k = (n // len(loop)) + 3
        return (loop * k)[pos:pos + n]
