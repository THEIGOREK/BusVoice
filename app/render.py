"""Рисование интерфейса средствами Pillow: шрифты, стеклянные панели, кнопки, ползунки."""
import functools
import os
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from . import theme as T
from .flags import flag


def _hex(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


_WIN = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
_DIRS = [_WIN, "/usr/share/fonts/truetype/dejavu"]


@functools.lru_cache(maxsize=None)
def font(size, bold=False):
    names = (["segoeuib.ttf", "seguisb.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold
             else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"])
    for d in _DIRS:
        for n in names:
            p = os.path.join(d, n)
            if os.path.isfile(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default()


class BlendDraw:
    """Как ImageDraw, но полупрозрачные цвета честно смешиваются с тем, что уже нарисовано.
    (Обычный ImageDraw на RGBA-картинке ЗАМЕНЯЕТ пиксели, из-за чего подсветки превращались в сплошные.)"""

    def __init__(self, img):
        self.img = img
        self._s = ImageDraw.Draw(Image.new("RGBA", (1, 1)))

    def _paint(self, box, fn):
        x0, y0 = int(box[0]) - 3, int(box[1]) - 3
        x1, y1 = int(box[2]) + 4, int(box[3]) + 4
        cx0, cy0 = max(0, x0), max(0, y0)
        cx1, cy1 = min(self.img.width, x1), min(self.img.height, y1)
        if cx1 <= cx0 or cy1 <= cy0:
            return
        layer = Image.new("RGBA", (cx1 - cx0, cy1 - cy0), (0, 0, 0, 0))
        fn(ImageDraw.Draw(layer), -cx0, -cy0)
        self.img.alpha_composite(layer, (cx0, cy0))

    def textlength(self, s, font=None, **k):
        return self._s.textlength(s, font=font, **k)

    def text(self, xy, s, font=None, fill=None, anchor="la", **k):
        """Надпись целиком кэшируется как готовая картинка (текст почти не меняется между кадрами)."""
        spr = _text_sprite(s, font, fill, anchor)
        if spr is None:
            return
        im, ox, oy = spr
        x, y = int(round(xy[0])) + ox, int(round(xy[1])) + oy
        if x >= self.img.width or y >= self.img.height or x + im.width <= 0 or y + im.height <= 0:
            return
        blit(self.img, im, x, y)

    def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1):
        self._paint(xy, lambda d, ox, oy: d.rounded_rectangle((xy[0] + ox, xy[1] + oy, xy[2] + ox, xy[3] + oy), radius=radius, fill=fill, outline=outline, width=width))

    def ellipse(self, xy, fill=None, outline=None, width=1):
        self._paint(xy, lambda d, ox, oy: d.ellipse((xy[0] + ox, xy[1] + oy, xy[2] + ox, xy[3] + oy), fill=fill, outline=outline, width=width))

    def polygon(self, pts, fill=None):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self._paint((min(xs), min(ys), max(xs), max(ys)), lambda d, ox, oy: d.polygon([(x + ox, y + oy) for x, y in pts], fill=fill))


@functools.lru_cache(maxsize=2048)
def _text_sprite(s, font, fill, anchor, shadow=False):
    """Растеризованная надпись (с тенью, если нужно): (картинка, смещение x, смещение y) от точки привязки."""
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    try:
        bb = tmp.textbbox((0, 0), s, font=font, anchor=anchor)
    except Exception:
        return None
    x0, y0, x1, y1 = int(bb[0]) - 3, int(bb[1]) - 3, int(bb[2]) + 4, int(bb[3]) + 6
    if x1 <= x0 or y1 <= y0:
        return None
    im = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    if shadow:
        for dx, dy, a in ((0, 3, 70), (-1, 2, 95), (1, 2, 95), (0, 2, 150), (0, 1, 120)):
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).text((-x0 + dx, -y0 + dy), s, font=font, fill=(0, 0, 0, a), anchor=anchor)
            im.alpha_composite(lay)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((-x0, -y0), s, font=font, fill=fill, anchor=anchor)
    im.alpha_composite(lay)
    return im, x0, y0


def text(d, xy, s, f, fill, anchor="la", shadow=True):
    if isinstance(d, BlendDraw):
        spr = _text_sprite(s, f, fill, anchor, bool(shadow))
        if spr is not None:
            im, ox, oy = spr
            blit(d.img, im, int(round(xy[0])) + ox, int(round(xy[1])) + oy)
        return
    if shadow:
        for dx, dy, a in ((0, 3, 70), (-1, 2, 95), (1, 2, 95), (0, 2, 150), (0, 1, 120)):
            d.text((xy[0] + dx, xy[1] + dy), s, font=f, fill=(0, 0, 0, a), anchor=anchor)
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def _fade_mask(w, h, mode):
    """Маска яркости обводки: 'v' — сверху ярче, 'd' — от левого верхнего угла к правому нижнему."""
    from PIL import ImageOps
    v = ImageOps.invert(Image.linear_gradient("L").resize((w, h)))
    if mode == "v":
        m = v
    else:
        hz = ImageOps.invert(Image.linear_gradient("L").rotate(90).resize((w, h)))
        m = ImageChops.blend(v, hz, 0.5)
    return m.point(lambda x: int(255 * (0.38 + 0.62 * x / 255)))


@functools.lru_cache(maxsize=512)
def rrect(w, h, r, fill, border=None, gloss=True, fade=None):
    """Скруглённый прямоугольник (рамка с градиентом яркости, мягкий блик сверху), сглаженный."""
    S = 3
    if border:
        inner = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
        ImageDraw.Draw(inner).rounded_rectangle((S, S, w * S - 1 - S, h * S - 1 - S), radius=max(0, r * S - S), fill=fill)
        ring = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring)
        rd.rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius=r * S, fill=border)
        rd.rounded_rectangle((S, S, w * S - 1 - S, h * S - 1 - S), radius=max(0, r * S - S), fill=(0, 0, 0, 0))
        inner = inner.resize((w, h), Image.LANCZOS)
        ring = ring.resize((w, h), Image.LANCZOS)
        if fade:
            ring.putalpha(ImageChops.multiply(ring.getchannel("A"), _fade_mask(w, h, fade)))
        im = Image.alpha_composite(inner, ring)
    else:
        im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius=r * S, fill=fill)
        im = im.resize((w, h), Image.LANCZOS)
    if gloss:
        g = Image.linear_gradient("L").resize((w, h)).transpose(Image.FLIP_TOP_BOTTOM)
        g = g.point(lambda v: int(max(0, v - 140) * 0.55))
        ov = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        ov.putalpha(ImageChops.multiply(g, im.getchannel("A")))
        im = Image.alpha_composite(im, ov)
    return im


def glass(img, box, radius, alpha, tint=(7, 14, 30), blur=14, border=(175, 215, 245, 150)):
    """Полупрозрачная «стеклянная» панель: размытый и затемнённый кусок фона под ней."""
    x, y, w, h = box
    if w < 4 or h < 4:
        return
    region = img.crop((x, y, x + w, y + h)).filter(ImageFilter.GaussianBlur(blur))
    region = Image.blend(region, Image.new("RGBA", (w, h), tint + (255,)), alpha)
    mask = rrect(w, h, radius, (255, 255, 255, 255), None, False).getchannel("A")
    img.paste(region, (x, y), mask)
    img.alpha_composite(rrect(w, h, radius, (0, 0, 0, 0), border, False, "d"), (x, y))
    if w > 12 and h > 12:        # тонкая внутренняя линия — «двойная» обводка
        img.alpha_composite(rrect(w - 8, h - 8, max(2, radius - 4), (0, 0, 0, 0), (255, 255, 255, 34), False, "d"), (x + 4, y + 4))


# ------------------------------------------------------------------ кнопки
def _lighter(c, k):
    return tuple(int(v + (255 - v) * k) for v in c[:3]) + (255,)


STYLES = {}


def rebuild_styles():
    """Стили кнопок зависят от темы (акцент): пересобираются при смене темы."""
    acc, hov = _hex(T.ACCENT), _hex(T.ACCENT_HOVER)
    STYLES.clear()
    STYLES.update({
        "nav": ((12, 24, 44, 150), (34, 62, 98, 215), (120, 165, 205, 100), (160, 210, 240, 190), _hex(T.TEXT)),
        "tab": ((255, 255, 255, 16), (255, 255, 255, 46), (190, 215, 240, 70), (190, 215, 240, 140), _hex(T.TEXT)),
        "ghost": ((18, 35, 59, 215), (32, 60, 96, 235), (45, 76, 112, 255), (85, 130, 170, 255), _hex(T.TEXT)),
        "primary": (acc, hov, _lighter(acc, 0.45), _lighter(acc, 0.7), _hex(T.ACCENT_DARK)),
        "off": ((14, 24, 40, 120), (14, 24, 40, 120), (70, 92, 120, 90), (70, 92, 120, 90), (132, 150, 172, 255)),
        "danger": ((58, 22, 32, 235), (200, 60, 80, 255), (122, 43, 58, 255), (255, 130, 145, 255), (255, 215, 221, 255)),
    })


rebuild_styles()


def clear_caches():
    """Сбросить кэши картинок (после смены темы)."""
    for fn in (rrect, icon, button_sprite, button_anim, bar_sprite, slider_sprite, toggle_sprite, glow_sprite,
               donate_sprite, status_icon):
        try:
            fn.cache_clear()
        except Exception:
            pass


def refresh_theme():
    rebuild_styles()
    clear_caches()


def panel(img, box, radius, alpha, border=(175, 215, 245, 150)):
    """Стеклянная панель на ПРОЗРАЧНОМ слое интерфейса: тонированная заливка + двойная градиентная обводка."""
    x, y, w, h = box
    if w < 4 or h < 4:
        return
    if alpha > 0:
        blit(img, rrect(w, h, radius, T.TINT + (int(255 * alpha),), None, False), x, y)
    blit(img, rrect(w, h, radius, (0, 0, 0, 0), border, False, "d"), x, y)
    if w > 12 and h > 12:
        blit(img, rrect(w - 8, h - 8, max(2, radius - 4), (0, 0, 0, 0), (255, 255, 255, 34), False, "d"), x + 4, y + 4)


@functools.lru_cache(maxsize=256)
def icon(kind, size, color):
    """Векторные значки (рисуются в 4-кратном размере и сглаживаются)."""
    import math
    S = 4
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    m = n * 0.12
    clear = (0, 0, 0, 0)
    if kind == "prev":
        d.polygon([(n - m, m), (n - m, n - m), (m, n / 2)], fill=color)
    elif kind == "next":
        d.polygon([(m, m), (m, n - m), (n - m, n / 2)], fill=color)
    elif kind == "stop":
        d.rounded_rectangle((m + n * .04, m + n * .04, n - m - n * .04, n - m - n * .04), radius=n * .12, fill=color)
    elif kind == "reset":
        w = int(n * 0.14)
        d.arc((m, m, n - m, n - m), 40, 330, fill=color, width=w)
        d.polygon([(n * .60, n * .02), (n * .98, n * .20), (n * .66, n * .46)], fill=color)
    elif kind == "grid":                      # Пульт: четыре плитки
        g, s = n * 0.08, n * 0.40
        for (x, y) in ((g, g), (n - g - s, g), (g, n - g - s), (n - g - s, n - g - s)):
            d.rounded_rectangle((x, y, x + s, y + s), radius=n * 0.10, fill=color)
    elif kind == "route":                     # Маршруты: метка на карте
        d.ellipse((n * .20, n * .04, n * .80, n * .64), fill=color)
        d.polygon([(n * .25, n * .50), (n * .75, n * .50), (n * .50, n * .97)], fill=color)
        d.ellipse((n * .38, n * .22, n * .62, n * .46), fill=clear)
    elif kind == "music":                     # Музыка: ноты
        d.ellipse((n * .10, n * .62, n * .40, n * .88), fill=color)
        d.ellipse((n * .56, n * .52, n * .86, n * .78), fill=color)
        d.rectangle((n * .34, n * .18, n * .42, n * .75), fill=color)
        d.rectangle((n * .80, n * .08, n * .88, n * .65), fill=color)
        d.polygon([(n * .34, n * .18), (n * .88, n * .06), (n * .88, n * .22), (n * .34, n * .34)], fill=color)
    elif kind == "wheel":                     # Авто: руль
        w = int(n * 0.11)
        d.ellipse((m * .6, m * .6, n - m * .6, n - m * .6), outline=color, width=w)
        d.ellipse((n * .38, n * .38, n * .62, n * .62), fill=color)
        d.line([(n * .06, n * .5), (n * .38, n * .5)], fill=color, width=w)
        d.line([(n * .62, n * .5), (n * .94, n * .5)], fill=color, width=w)
        d.line([(n * .5, n * .62), (n * .5, n * .94)], fill=color, width=w)
    elif kind == "gear":                      # Настройки: шестерёнка
        cx = cy = n / 2
        pts = []
        for k in range(8):
            a0 = k * math.pi / 4
            for da, rr in ((-0.20, 0.34), (-0.13, 0.50), (0.13, 0.50), (0.20, 0.34)):
                pts.append((cx + n * rr * math.cos(a0 + da), cy + n * rr * math.sin(a0 + da)))
        d.polygon(pts, fill=color)
        d.ellipse((n * .35, n * .35, n * .65, n * .65), fill=clear)
    elif kind == "cloud":                     # Погода: облако
        d.ellipse((n * .08, n * .42, n * .42, n * .76), fill=color)
        d.ellipse((n * .26, n * .18, n * .66, n * .62), fill=color)
        d.ellipse((n * .50, n * .34, n * .92, n * .76), fill=color)
        d.rectangle((n * .25, n * .52, n * .75, n * .76), fill=color)
    elif kind == "palette":                   # Оформление: палитра красок
        d.ellipse((n * .08, n * .12, n * .92, n * .88), fill=color)
        for (cx, cy, r) in ((.30, .40, .075), (.48, .28, .075), (.68, .34, .075), (.76, .54, .075)):
            d.ellipse((n * (cx - r), n * (cy - r), n * (cx + r), n * (cy + r)), fill=clear)
        d.ellipse((n * .54, n * .60, n * .84, n * .94), fill=clear)
    elif kind == "book":                      # Гайд: раскрытая книга
        d.polygon([(n * .06, n * .22), (n * .46, n * .30), (n * .46, n * .86), (n * .06, n * .78)], fill=color)
        d.polygon([(n * .94, n * .22), (n * .54, n * .30), (n * .54, n * .86), (n * .94, n * .78)], fill=color)
    elif kind == "rec":                       # «Записать»: круг с ободком
        d.ellipse((n * .10, n * .10, n * .90, n * .90), outline=color, width=int(n * .12))
        d.ellipse((n * .32, n * .32, n * .68, n * .68), fill=color)
    elif kind == "check":
        d.line([(n * .16, n * .54), (n * .40, n * .78), (n * .86, n * .26)], fill=color, width=int(n * .16), joint="curve")
    elif kind == "cross":
        d.line([(n * .22, n * .22), (n * .78, n * .78)], fill=color, width=int(n * .15))
        d.line([(n * .78, n * .22), (n * .22, n * .78)], fill=color, width=int(n * .15))
    return im.resize((size, size), Image.LANCZOS)


@functools.lru_cache(maxsize=64)
def status_icon(ok, size=22):
    """Зелёная галочка / красный крестик в круге."""
    S = 4
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    g = Image.new("RGBA", (n, n))
    gd = ImageDraw.Draw(g)
    c0, c1 = ((84, 214, 136), (28, 146, 92)) if ok else ((250, 112, 120), (186, 36, 58))
    for y in range(n):
        t = y / n
        gd.line([(0, y), (n, y)], fill=tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3)) + (255,))
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, n - 1, n - 1), fill=255)
    im.paste(g, (0, 0), mask)
    ImageDraw.Draw(im).ellipse((S, S, n - 1 - S, n - 1 - S), outline=(255, 255, 255, 120), width=S)
    im.alpha_composite(icon("check" if ok else "cross", int(size * 0.62), (255, 255, 255, 255)).resize((int(n * .62), int(n * .62)), Image.LANCZOS), (int(n * .19), int(n * .19)))
    return im.resize((size, size), Image.LANCZOS)


@functools.lru_cache(maxsize=512)
def button_sprite(label, w, h, kind, state, ic, size):
    fill, fill_h, brd, brd_h, tc = STYLES[kind]
    hov = state in ("hover", "press")
    f, b = (fill_h if hov else fill), (brd_h if hov else brd)
    if state == "press":
        f = tuple(int(c * 0.86) for c in f[:3]) + (f[3],)
    sp = rrect(w, h, h // 2 - 2 if h < 50 else 16, f, b, True, "v").copy()
    d = ImageDraw.Draw(sp)
    fo = font(size, True)
    tw = d.textlength(label, font=fo)
    isz = int(size * 1.2)
    if ic and ic.startswith("flag:"):
        ics = flag(ic[5:], int(size * 1.9), int(size * 1.27))
    elif ic and ic.startswith("badge:"):
        from .icons import badge
        ics = badge(ic[6:], int(size * 2.1))
    elif ic:
        ics = icon(ic, isz, tc)
    else:
        ics = None
    total = tw + ((ics.width + 8) if ics else 0)
    x = (w - total) / 2
    if ics:
        sp.alpha_composite(ics, (int(x), (h - ics.height) // 2))
        x += ics.width + 8
    d.text((x, h / 2 + 1), label, font=fo, fill=tc, anchor="lm")
    return sp


@functools.lru_cache(maxsize=256)
def bar_sprite(w, h, frac_q):
    """Полоса прогресса; frac_q — доля в процентах (целое), чтобы кэшировалось."""
    sp = rrect(w, h, h // 2, (255, 255, 255, 34), None, False).copy()
    fw = max(h, int(w * frac_q / 100))
    sp.alpha_composite(rrect(fw, h, h // 2, _hex(T.ACCENT), None, True), (0, 0))
    return sp


@functools.lru_cache(maxsize=256)
def slider_sprite(w, frac_q, hover):
    h = 28
    sp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    tr = 8
    y = (h - tr) // 2
    sp.alpha_composite(rrect(w, tr, tr // 2, (255, 255, 255, 40), None, False), (0, y))
    kx = int(11 + (w - 22) * frac_q / 100)
    if kx > 8:
        sp.alpha_composite(rrect(kx, tr, tr // 2, _hex(T.ACCENT), None, False), (0, y))
    r = 11 if not hover else 12
    S = 4
    kn = Image.new("RGBA", (28 * S, 28 * S), (0, 0, 0, 0))
    kd = ImageDraw.Draw(kn)
    kd.ellipse((14 * S - r * S, 14 * S - r * S, 14 * S + r * S, 14 * S + r * S), fill=_hex(T.ACCENT), outline=(255, 255, 255, 255), width=3 * S)
    sp.alpha_composite(kn.resize((28, 28), Image.LANCZOS), (kx - 14, 0))
    return sp


@functools.lru_cache(maxsize=16)
def toggle_sprite(on, hover):
    w, h = 54, 30
    fill = _hex(T.ACCENT) if on else (255, 255, 255, 46)
    sp = rrect(w, h, 15, fill, (255, 255, 255, 90) if hover else (190, 215, 240, 80), True).copy()
    S = 4
    kn = Image.new("RGBA", (h * S, h * S), (0, 0, 0, 0))
    ImageDraw.Draw(kn).ellipse((4 * S, 4 * S, (h - 4) * S, (h - 4) * S), fill=(255, 255, 255, 255))
    kn = kn.resize((h, h), Image.LANCZOS)
    sp.alpha_composite(kn, (w - h if on else 0, 0))
    return sp


def blit(img, sp, x, y):
    """alpha_composite с обрезкой по границам кадра."""
    sx, sy = max(0, -x), max(0, -y)
    ex, ey = min(sp.width, img.width - x), min(sp.height, img.height - y)
    if ex <= sx or ey <= sy:
        return
    img.alpha_composite(sp.crop((sx, sy, ex, ey)), (x + sx, y + sy))


@functools.lru_cache(maxsize=128)
def glow_sprite(w, h, color, pad=12, blur=7):
    """Мягкое свечение вокруг кнопки."""
    sp = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(sp).rounded_rectangle((pad, pad, pad + w, pad + h), radius=h // 2, fill=color)
    return sp.filter(ImageFilter.GaussianBlur(blur))


@functools.lru_cache(maxsize=2048)
def button_anim(label, w, h, kind, tq, pressed, ic, size):
    """Кнопка: плавный переход норма -> наведение (tq = 0..8), блик, пробегающий слева направо, и нажатие."""
    if pressed:
        return button_sprite(label, w, h, kind, "press", ic, size)
    base = button_sprite(label, w, h, kind, "norm", ic, size)
    if tq <= 0:
        return base
    hov = button_sprite(label, w, h, kind, "hover", ic, size)
    if tq >= 8:
        out = hov.copy()
    else:
        top = hov.copy()
        top.putalpha(top.getchannel("A").point(lambda v: v * tq // 8))
        out = base.copy()
        out.alpha_composite(top)
    k = tq / 8.0
    sx = int(-w * 0.35 + k * w * 1.45)
    sheen = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sheen).polygon([(sx + 26, 0), (sx + 62, 0), (sx + 36, h), (sx, h)], fill=(255, 255, 255, 58))
    shape = rrect(w, h, h // 2 - 2 if h < 50 else 16, (255, 255, 255, 255), None, False).getchannel("A")
    sheen.putalpha(ImageChops.multiply(sheen.getchannel("A"), shape))
    out.alpha_composite(sheen)
    return out


@functools.lru_cache(maxsize=64)
def donate_sprite(w, h, tq, pressed, line1, line2):
    """Кнопка «Поддержать автора»: тёмное стекло с розово-золотой градиентной рамкой, светящееся сердце и искры."""
    S = 3
    k = tq / 8.0
    f = 1 + 0.35 * k - (0.18 if pressed else 0)
    mask = Image.new("L", (w * S, h * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius=22 * S, fill=255)
    mask = mask.resize((w, h), Image.LANCZOS)
    # фон: глубокий сливовый градиент
    bg = Image.new("RGBA", (w, h))
    bd = ImageDraw.Draw(bg)
    for x in range(w):
        t = x / max(1, w - 1)
        col = tuple(min(255, int((a + (b - a) * t) * f)) for a, b in zip((58, 22, 64), (30, 20, 62)))
        bd.line([(x, 0), (x, h)], fill=col + (246,))
    sp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sp.paste(bg, (0, 0), mask)
    # градиентная рамка розовый -> золотой
    ring = Image.new("L", (w * S, h * S), 0)
    rd = ImageDraw.Draw(ring)
    rd.rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius=22 * S, fill=255)
    rd.rounded_rectangle((2 * S, 2 * S, w * S - 1 - 2 * S, h * S - 1 - 2 * S), radius=20 * S, fill=0)
    ring = ring.resize((w, h), Image.LANCZOS)
    gr = Image.new("RGBA", (w, h))
    gd = ImageDraw.Draw(gr)
    for x in range(w):
        t = x / max(1, w - 1)
        c = tuple(int(a + (b - a) * t) for a, b in zip((255, 110, 160), (255, 208, 96)))
        gd.line([(x, 0), (x, h)], fill=c + (255,))
    sp.paste(gr, (0, 0), ring)
    # блик при наведении
    sheen = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sx = int(-w * 0.35 + k * w * 1.45)
    ImageDraw.Draw(sheen).polygon([(sx + 30, 0), (sx + 70, 0), (sx + 42, h), (sx, h)], fill=(255, 255, 255, 70))
    sheen.putalpha(ImageChops.multiply(sheen.getchannel("A"), mask))
    sp = Image.alpha_composite(sp, sheen)
    # значок: круг-градиент с белым сердцем и искрами
    ic = h - 18
    u = ic * S
    coin = Image.new("RGBA", (u, u), (0, 0, 0, 0))
    cm = Image.new("L", (u, u), 0)
    ImageDraw.Draw(cm).ellipse((0, 0, u - 1, u - 1), fill=255)
    cg = Image.new("RGBA", (u, u))
    cgd = ImageDraw.Draw(cg)
    for y in range(u):
        t = y / max(1, u - 1)
        cgd.line([(0, y), (u, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip((255, 120, 150), (255, 80, 110))) + (255,))
    coin.paste(cg, (0, 0), cm)
    cd = ImageDraw.Draw(coin)
    cd.ellipse((S, S, u - 1 - S, u - 1 - S), outline=(255, 236, 190, 255), width=2 * S)
    wh = (255, 255, 255, 255)
    cd.ellipse((u * .24, u * .27, u * .51, u * .55), fill=wh)
    cd.ellipse((u * .49, u * .27, u * .76, u * .55), fill=wh)
    cd.polygon([(u * .25, u * .47), (u * .75, u * .47), (u * .50, u * .77)], fill=wh)
    sp.alpha_composite(coin.resize((ic, ic), Image.LANCZOS), (9, 9))
    d = ImageDraw.Draw(sp)
    for (cx, cy, r) in ((ic + 3, 12, 4.5), (ic - 1, h - 13, 3.0)):      # четырёхлучевые искры
        d.polygon([(cx, cy - r), (cx + r * .3, cy - r * .3), (cx + r, cy), (cx + r * .3, cy + r * .3),
                   (cx, cy + r), (cx - r * .3, cy + r * .3), (cx - r, cy), (cx - r * .3, cy - r * .3)], fill=(255, 224, 130, 255))
    tx = 9 + ic + 14
    d.text((tx, h / 2 - 9), line1, font=font(13, True), fill=(255, 255, 255, 255), anchor="lm")
    d.text((tx, h / 2 + 11), line2, font=font(13, True), fill=(255, 214, 120, 255), anchor="lm")
    return sp
