"""Значки соцсетей (YouTube, VK, Telegram) в фирменных цветах, рисуются кодом."""
import functools


def _hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


_BRAND = {
    "vklive":   ("#0077FF", "#3D9BFF"),
    "github":   ("#2b3138", "#454d57"),
    "youtube":  ("#FF0000", "#FF4A4A"),
    "vk":       ("#0077FF", "#3D9BFF"),
    "telegram": ("#229ED9", "#4DB8EE"),
    "card":     ("#1f9d63", "#33c283"),
    "donate":   ("#7b4dff", "#9a77ff"),
    "paypal":   ("#0a3a8c", "#1d56b8"),
    "season":   ("#2f9e55", "#58c77c"),
    "standard": ("#243c7a", "#3f62b8"),
    "holiday":  ("#c92c48", "#f0627a"),
}


def _badge_canvas(size):
    from PIL import Image, ImageDraw
    S = size * 4
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return S, img, ImageDraw.Draw(img)


def _vgradient(S, top, bot):
    """Вертикальный градиент S x S (мягкий объём вместо плоской заливки)."""
    from PIL import Image, ImageDraw
    g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    for y in range(S):
        k = y / max(1, S - 1)
        gd.line([(0, y), (S, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * k) for i in range(3)) + (255,))
    return g


def _shade(hexcol, k):
    """k>0 — светлее, k<0 — темнее."""
    r, g, b = _hex_rgb(hexcol)
    if k >= 0:
        return tuple(int(c + (255 - c) * k) for c in (r, g, b))
    return tuple(int(c * (1 + k)) for c in (r, g, b))


def _rounded_tile(size, fg_hex, radius=0.26):
    """Скруглённая плитка с градиентом, лёгким бликом сверху и тонкой обводкой."""
    from PIL import Image, ImageDraw
    S, img, d = _badge_canvas(size)
    m = int(S * 0.04)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((m, m, S - m, S - m), radius=int(S * radius), fill=255)
    grad = _vgradient(S, _shade(fg_hex, 0.16), _shade(fg_hex, -0.14))
    img.paste(grad, (0, 0), mask)
    gloss = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(gloss).rounded_rectangle((m, m, S - m, int(S * 0.52)), radius=int(S * radius),
                                            fill=(255, 255, 255, 34))
    gloss.putalpha(Image.composite(gloss.getchannel("A"), Image.new("L", (S, S), 0), mask))
    img = Image.alpha_composite(img, gloss)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((m, m, S - m, S - m), radius=int(S * radius), outline=(255, 255, 255, 120),
                        width=max(2, S // 90))
    return S, img, d


def _youtube_badge(fg_hex, size=144):
    """YouTube: красная скруглённая «плашка» с белым треугольником play."""
    from PIL import Image, ImageDraw
    S, img, d = _badge_canvas(size)
    x0, x1 = int(S * 0.04), int(S * 0.96)
    y0, y1 = int(S * 0.20), int(S * 0.80)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((x0, y0, x1, y1), radius=int(S * 0.19), fill=255)
    img.paste(_vgradient(S, _shade(fg_hex, 0.12), _shade(fg_hex, -0.16)), (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0, x1, y1), radius=int(S * 0.19), outline=(255, 255, 255, 120),
                        width=max(2, S // 90))
    tri = [(0.41 * S, 0.34 * S), (0.41 * S, 0.66 * S), (0.69 * S, 0.50 * S)]
    d.polygon(tri, fill=(255, 255, 255, 255))
    return img.resize((size, size), Image.LANCZOS)


def _vk_badge(fg_hex, size=144):
    """ВКонтакте: синяя скруглённая плитка с белой надписью «VK»."""
    from PIL import Image, ImageDraw, ImageFont
    S, img, d = _rounded_tile(size, fg_hex, radius=0.28)
    font = None
    for fp in ("arialbd.ttf", "segoeuib.ttf", "calibrib.ttf", "Arial Bold.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(fp, int(S * 0.43))
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()
    txt = "VK"
    try:
        bbox = d.textbbox((0, 0), txt, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        d.text((S / 2 - tw / 2 - bbox[0], S / 2 - th / 2 - bbox[1]), txt, font=font,
               fill=(255, 255, 255, 255))
    except Exception:
        d.text((S * 0.2, S * 0.3), txt, font=font, fill=(255, 255, 255, 255))
    return img.resize((size, size), Image.LANCZOS)


def _telegram_badge(fg_hex, size=144):
    """Telegram: круг с градиентом и белым бумажным самолётиком."""
    from PIL import Image, ImageDraw
    S, img, d = _badge_canvas(size)
    m = int(S * 0.04)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse((m, m, S - m, S - m), fill=255)
    img.paste(_vgradient(S, _shade(fg_hex, 0.18), _shade(fg_hex, -0.16)), (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.ellipse((m, m, S - m, S - m), outline=(255, 255, 255, 120), width=max(2, S // 90))
    plane = [
        (0.78 * S, 0.27 * S), (0.20 * S, 0.50 * S), (0.38 * S, 0.57 * S),
        (0.43 * S, 0.74 * S), (0.53 * S, 0.62 * S), (0.67 * S, 0.72 * S),
    ]
    d.polygon(plane, fill=(255, 255, 255, 255))
    fold = [(0.38 * S, 0.57 * S), (0.62 * S, 0.40 * S), (0.43 * S, 0.74 * S)]
    d.polygon(fold, fill=(0xCF, 0xE6, 0xF5, 255))
    return img.resize((size, size), Image.LANCZOS)




def _github_badge(fg_hex, size=144):
    """GitHub: тёмный круг с белым силуэтом кота."""
    from PIL import Image, ImageDraw
    S, img, d = _badge_canvas(size)
    m = int(S * 0.04)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse((m, m, S - m, S - m), fill=255)
    img.paste(_vgradient(S, _shade(fg_hex, 0.22), _shade(fg_hex, -0.20)), (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.ellipse((m, m, S - m, S - m), outline=(255, 255, 255, 140), width=max(2, S // 80))
    w = (255, 255, 255, 255)
    d.ellipse((S * .27, S * .31, S * .73, S * .70), fill=w)                              # голова
    d.polygon([(S * .27, S * .50), (S * .27, S * .21), (S * .46, S * .35)], fill=w)      # левое ухо
    d.polygon([(S * .73, S * .50), (S * .73, S * .21), (S * .54, S * .35)], fill=w)      # правое ухо
    d.ellipse((S * .31, S * .58, S * .69, S * .84), fill=w)                              # тело
    d.arc((S * .56, S * .58, S * .90, S * .92), 290, 80, fill=w, width=int(S * .06))     # хвост
    return img.resize((size, size), Image.LANCZOS)


def _vklive_badge(fg_hex, size=144):
    """VK Видео Live (приближение): сине-фиолетовая плитка, белый «play» и красная точка эфира.
    Оригинальный логотип можно положить в assets/icons/vklive.png — он заменит этот рисунок."""
    from PIL import Image, ImageDraw
    S, img, d = _rounded_tile(size, "#3b6cff", radius=0.30)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(ov).ellipse((S * .35, -S * .25, S * 1.25, S * .65), fill=(150, 90, 255, 120))
    img = Image.alpha_composite(img, ov)
    d = ImageDraw.Draw(img)
    d.polygon([(S * .38, S * .26), (S * .38, S * .74), (S * .76, S * .50)], fill=(255, 255, 255, 255))
    r = S * 0.12
    cx, cy = S * 0.80, S * 0.22
    d.ellipse((cx - r - S * .03, cy - r - S * .03, cx + r + S * .03, cy + r + S * .03), fill=(255, 255, 255, 255))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(235, 52, 64, 255))
    return img.resize((size, size), Image.LANCZOS)


def _card_badge(fg_hex, size=144):
    """Банковская карта: белая карта с тёмной полосой и золотым чипом на зелёной плитке."""
    from PIL import Image, ImageDraw
    S, img, d = _rounded_tile(size, fg_hex, radius=0.26)
    d.rounded_rectangle((S * .16, S * .28, S * .84, S * .72), radius=int(S * .07), fill=(255, 255, 255, 245))
    d.rectangle((S * .16, S * .38, S * .84, S * .47), fill=(40, 52, 66, 255))
    d.rounded_rectangle((S * .23, S * .54, S * .39, S * .65), radius=int(S * .02), fill=(240, 188, 70, 255))
    d.rectangle((S * .56, S * .58, S * .77, S * .62), fill=(170, 180, 190, 255))
    return img.resize((size, size), Image.LANCZOS)


def _donate_badge(fg_hex, size=144):
    """«Донат»: фиолетовая плитка с белым сердцем."""
    from PIL import Image, ImageDraw
    S, img, d = _rounded_tile(size, fg_hex, radius=0.26)
    w = (255, 255, 255, 255)
    d.ellipse((S * .22, S * .25, S * .52, S * .56), fill=w)
    d.ellipse((S * .48, S * .25, S * .78, S * .56), fill=w)
    d.polygon([(S * .23, S * .47), (S * .77, S * .47), (S * .50, S * .79)], fill=w)
    return img.resize((size, size), Image.LANCZOS)


def _paypal_badge(fg_hex, size=144):
    """PayPal (приближение): тёмно-синяя плитка и двойная буква P."""
    from PIL import Image, ImageDraw
    from .render import font
    S, img, d = _rounded_tile(size, fg_hex, radius=0.26)
    f = font(int(S * .62), True)
    d.text((S * .56, S * .54), "P", font=f, fill=(0, 156, 222, 255), anchor="mm")
    d.text((S * .48, S * .48), "P", font=f, fill=(255, 255, 255, 255), anchor="mm")
    return img.resize((size, size), Image.LANCZOS)


def _season_badge(fg_hex, size=144):
    """Сезонное оформление: белый листок на зелёной плитке."""
    from PIL import Image
    S, img, d = _rounded_tile(size, fg_hex, radius=0.26)
    w = (255, 255, 255, 255)
    d.polygon([(S * .50, S * .16), (S * .76, S * .40), (S * .70, S * .66), (S * .50, S * .84), (S * .30, S * .66), (S * .24, S * .40)], fill=w)
    d.line([(S * .50, S * .30), (S * .50, S * .92)], fill=(47, 158, 85, 255), width=max(2, int(S * .035)))
    return img.resize((size, size), Image.LANCZOS)


def _standard_badge(fg_hex, size=144):
    """Стандартное оформление: белый месяц на тёмно-синей плитке."""
    from PIL import Image
    S, img, d = _rounded_tile(size, fg_hex, radius=0.26)
    d.ellipse((S * .22, S * .20, S * .78, S * .76), fill=(255, 255, 255, 255))
    d.ellipse((S * .38, S * .12, S * .90, S * .64), fill=(36, 60, 122, 255))
    d.ellipse((S * .64, S * .62, S * .72, S * .70), fill=(255, 255, 255, 255))
    return img.resize((size, size), Image.LANCZOS)


def _holiday_badge(fg_hex, size=144):
    """Праздничное оформление: белая снежинка на красной плитке."""
    import math
    from PIL import Image
    S, img, d = _rounded_tile(size, fg_hex, radius=0.26)
    cx = cy = S / 2
    for k in range(3):
        a = k * math.pi / 3
        dx, dy = math.cos(a) * S * .30, math.sin(a) * S * .30
        d.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=(255, 255, 255, 255), width=max(3, int(S * .05)))
    for k in range(6):
        a = k * math.pi / 3
        ex, ey = cx + math.cos(a) * S * .22, cy + math.sin(a) * S * .22
        for sgn in (-1, 1):
            b = a + sgn * 0.8
            d.line([(ex, ey), (ex + math.cos(b) * S * .09, ey + math.sin(b) * S * .09)], fill=(255, 255, 255, 255), width=max(2, int(S * .035)))
    return img.resize((size, size), Image.LANCZOS)


def _override(kind, size):
    """Если рядом лежит своя картинка assets/icons/<kind>.png — берём её (оригинальные логотипы)."""
    try:
        import os
        from PIL import Image
        from .paths import resource
        p = resource("assets", "icons", kind + ".png")
        if os.path.isfile(p):
            im = Image.open(p).convert("RGBA")
            im.thumbnail((size, size), Image.LANCZOS)
            out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            out.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
            return out
    except Exception:
        pass
    return None


@functools.lru_cache(maxsize=64)
def badge(kind, size=40, hover=False):
    """RGBA-картинка значка. kind: youtube / vk / telegram / github / vklive."""
    ov = _override(kind, size)
    if ov is not None:
        return ov
    fg = _BRAND[kind][1 if hover else 0]
    fn = {"youtube": _youtube_badge, "vk": _vk_badge, "telegram": _telegram_badge, "github": _github_badge, "vklive": _vklive_badge,
          "card": _card_badge, "donate": _donate_badge, "paypal": _paypal_badge,
          "season": _season_badge, "standard": _standard_badge, "holiday": _holiday_badge}[kind]
    return fn(fg, size * 3).resize((size, size), __import__("PIL.Image", fromlist=["Image"]).LANCZOS)
