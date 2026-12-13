"""Эффект «радио ищет станцию»: шипение, обрывки станций, щелчок настройки. Генерируется один раз (16-бит, стерео)."""
import array
import math
import random

SR = 44100
LOCK_AT = 1.95          # секунда, когда «станция найдена» — с этого момента звук плавно переходит в настоящий поток
_cache = {}


def _lp(x, y, a):
    return y + a * (x - y)


def make():
    """-> (intro: bytes, hiss_loop: bytes). intro ~2.6 с, hiss_loop ~1 с (тихое шипение, пока станция подключается)."""
    if "fx" in _cache:
        return _cache["fx"]
    rnd = random.Random(11)
    n = int(SR * 2.6)
    out = array.array("h", bytes(n * 4))
    y1 = y2 = 0.0
    crack = 0.0
    frags = ((0.30, 0.62, 520, 0.25), (0.86, 1.22, 880, 0.30), (1.40, 1.88, 440, 0.55))   # (начало, конец, частота, чистота)
    for i in range(n):
        t = i / SR
        w = rnd.uniform(-1, 1)
        y1 = _lp(w, y1, 0.55)
        y2 = _lp(w, y2, 0.12)
        hiss = 0.65 * y1 + 0.35 * y2 * 1.8                       # «шум эфира» без визга
        env = 0.50 if t < 1.55 else max(0.07, 0.50 - (t - 1.55) * 1.15)
        s = hiss * env
        if rnd.random() < 0.0007:                                # потрескивание
            crack = rnd.uniform(0.4, 0.9)
        s += crack * rnd.uniform(-1, 1)
        crack *= 0.90
        for (a, b, f, clean) in frags:                           # обрывки станций: «музыка» тонет в шуме
            if a <= t < b:
                u = (t - a) / (b - a)
                fade = math.sin(math.pi * u) ** 1.5
                fm = f * (1 + 0.05 * math.sin(2 * math.pi * 5.0 * t))
                tone = (math.sin(2 * math.pi * fm * t) + 0.6 * math.sin(2 * math.pi * fm * 1.5 * t) + 0.4 * math.sin(2 * math.pi * fm * 1.26 * t))
                s = s * (1 - 0.45 * clean) + 0.40 * clean * fade * tone * (0.7 + 0.3 * math.sin(2 * math.pi * 3.5 * t))
        if LOCK_AT - 0.04 <= t < LOCK_AT:                        # щелчок «настроились»
            s += 0.4 * math.sin(2 * math.pi * 1300 * t) * (1 - (t - (LOCK_AT - 0.04)) / 0.04)
        v = max(-1.0, min(1.0, s)) * 0.55
        k = int(v * 32767)
        out[2 * i] = k
        out[2 * i + 1] = k
    m = SR
    loop = array.array("h", bytes(m * 4))
    y1 = 0.0
    for i in range(m):                                           # зацикленное шипение: края сведены плавно
        y1 = _lp(rnd.uniform(-1, 1), y1, 0.45)
        edge = min(1.0, i / 2000.0, (m - i) / 2000.0)
        k = int(max(-1, min(1, y1 * 0.12 * edge)) * 32767)
        loop[2 * i] = k
        loop[2 * i + 1] = k
    _cache["fx"] = (out.tobytes(), loop.tobytes())
    return _cache["fx"]
