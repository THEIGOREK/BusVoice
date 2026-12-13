"""Звуки программы.
- Уведомления (успех / ошибка): ваши файлы assets/sounds/ok.wav и err.wav (оригиналы в assets/sounds/source).
- Клик: assets/sounds/click.wav.
Играют через встроенные средства Windows (winsound и MCI), поэтому не мешают друг другу."""
import functools
import io
import math
import os
import random
import struct
import sys
import tempfile
import wave

from .paths import resource

SR = 44100


def _wav_bytes(samples):
    b = io.BytesIO()
    w = wave.open(b, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(struct.pack("<%dh" % len(samples), *[max(-32767, min(32767, int(32767 * v))) for v in samples]))
    w.close()
    return b.getvalue()


def _norm(samples, peak):
    m = max(abs(v) for v in samples) or 1.0
    k = peak / m
    return [v * k for v in samples]


def _bell(freq, ms, vol=0.30, decay=7.0, partials=((1.0, 1.0), (2.0, 0.34), (3.01, 0.14))):
    n = int(SR * ms / 1000)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-decay * t) * min(1.0, i / (SR * 0.004))
        out.append(vol * env * sum(a * math.sin(2 * math.pi * freq * m * t) for m, a in partials) / 1.5)
    return out


def _mix(parts, total_ms):
    n = int(SR * total_ms / 1000)
    buf = [0.0] * n
    for off_ms, samples in parts:
        o = int(SR * off_ms / 1000)
        for i, v in enumerate(samples):
            if o + i < n:
                buf[o + i] += v
    return buf


def _signal_samples():
    """Сигнал-джингл перед объявлением: мягкое «динь-дон» (большая терция вниз), как в транспорте."""
    return _norm(_mix([(0, _bell(784, 700, 0.5, 5.5)), (260, _bell(622, 900, 0.5, 4.5))], 1250), 0.6)


def _prev_samples():
    """Сигнал «назад»: два коротких мягких тона вниз."""
    return _norm(_mix([(0, _bell(659, 220, 0.5, 14.0)), (110, _bell(494, 300, 0.5, 11.0))], 420), 0.5)


def _tmp(name, data):
    path = os.path.join(tempfile.gettempdir(), "busvoice_project_%s_v4.wav" % name)
    with open(path, "wb") as f:
        f.write(data)
    return path


@functools.lru_cache(maxsize=8)
def _ui_file(kind):
    gen = {"signal": _signal_samples, "prev": _prev_samples}[kind]
    return _tmp(kind, _wav_bytes(gen()))


def signal_file():
    """Путь к wav с сигналом перед объявлением: ваш файл assets/sounds/signal.wav (из SIGNAL.mp3); нет файла — встроенный «динь-дон»."""
    p = resource("assets", "sounds", "signal.wav")
    return p if os.path.isfile(p) else _ui_file("signal")


def prev_file():
    return _ui_file("prev")


def _winsound(path):
    if sys.platform != "win32":
        return
    try:
        import winsound
        winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except Exception:
        pass


def _mci(cmd):
    import ctypes
    ctypes.windll.winmm.mciSendStringW(cmd, None, 0, 0)


def click():
    """Звук клика (assets/sounds/click.wav — ваш файл «Клик.mp3»). winsound асинхронно: без задержки и не мешает озвучке (она через MCI)."""
    if sys.platform != "win32":
        return
    path = resource("assets", "sounds", "click.wav")
    if os.path.isfile(path):
        _winsound(path)


def notify(ok):
    """Звук результата: ваши файлы ok.wav / err.wav (через MCI — не обрывает звуки наведения и кликов)."""
    if sys.platform != "win32":
        return
    path = resource("assets", "sounds", "ok.wav" if ok else "err.wav")
    if not os.path.isfile(path):
        return
    try:
        _mci("close bvp_notify")
        _mci('open "%s" type waveaudio alias bvp_notify' % path.replace('"', ""))
        _mci("play bvp_notify")
    except Exception:
        pass


play = notify      # совместимость со старым именем
