"""Фон программы: готовая картинка assets/background.png (1920x1080). Её можно заменить своей."""
import os
from PIL import Image
from .paths import resource


def load_background():
    for n in ("background.png", "background.jpg", "background.jpeg"):
        p = resource("assets", n)
        if os.path.isfile(p):
            try:
                return Image.open(p).convert("RGB")
            except Exception:
                pass
    # запасной вариант, если картинки нет: ночной градиент
    img = Image.new("RGB", (1920, 1080))
    px = img.load()
    for y in range(1080):
        k = y / 1079
        c = (int(6 + 16 * k), int(12 + 26 * k), int(26 + 34 * k))
        for x in range(1920):
            px[x, y] = c
    return img


def cover(img, w, h):
    """Масштабирует фон так, чтобы закрыть окно целиком (обрезая лишнее)."""
    k = max(w / img.width, h / img.height)
    nw, nh = max(1, int(img.width * k)), max(1, int(img.height * k))
    r = img.resize((nw, nh), Image.LANCZOS)
    l, t = (nw - w) // 2, (nh - h) // 2
    return r.crop((l, t, l + w, t + h))
