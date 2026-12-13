"""Автобус, нарисованный кодом (вид сбоку, едет вправо)."""
import functools
from PIL import Image, ImageChops, ImageDraw, ImageFilter

DW, DH = 300, 108


def _vgrad(w, h, top, bot):
    g = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(g)
    for y in range(h):
        k = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * k) for i in range(3)) + (255,))
    return g


@functools.lru_cache(maxsize=16)
def bus_sprite(width):
    S = 3
    W, H = DW * S, DH * S
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # крыша-кондиционер
    d.rounded_rectangle((70 * S, 4 * S, 150 * S, 14 * S), radius=4 * S, fill=(150, 175, 190, 255))
    # корпус с градиентом
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((2 * S, 11 * S, 298 * S, 87 * S), radius=16 * S, fill=255)
    body = _vgrad(W, H, (52, 208, 190), (18, 122, 118))
    im.paste(body, (0, 0), mask)
    # полоса и нижняя юбка (обрезаются по корпусу)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rectangle((0, 62 * S, W, 67 * S), fill=(255, 255, 255, 235))
    ld.rectangle((0, 76 * S, W, 90 * S), fill=(8, 52, 60, 255))
    lay.putalpha(ImageChops.multiply(lay.getchannel("A"), mask))
    im = Image.alpha_composite(im, lay)
    d = ImageDraw.Draw(im)
    # окна
    win_top, win_bot = (34, 64, 98), (14, 30, 54)
    def window(poly):
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in poly], fill=255)
        im.paste(_vgrad(W, H, win_top, win_bot), (0, 0), m)
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        xs = [p[0] for p in poly]
        x0, x1 = min(xs), max(xs)
        ImageDraw.Draw(g).polygon([((x0 + 4) * S, 22 * S), ((x0 + 14) * S, 22 * S), ((x0 + 2) * S, 50 * S), ((x0 - 8) * S, 50 * S)], fill=(255, 255, 255, 38))
        g.putalpha(ImageChops.multiply(g.getchannel("A"), m))
        return g
    for x in (14, 58, 102, 146):
        im = Image.alpha_composite(im, window([(x, 22), (x + 38, 22), (x + 38, 50), (x, 50)]))
    im = Image.alpha_composite(im, window([(226, 22), (280, 22), (291, 35), (291, 52), (226, 52)]))
    d = ImageDraw.Draw(im)
    # двери
    for x in (192, 208):
        d.rounded_rectangle((x * S, 22 * S, (x + 14) * S, 78 * S), radius=3 * S, fill=(20, 48, 72, 255), outline=(190, 235, 230, 255), width=S)
    # табличка маршрута
    d.rounded_rectangle((236 * S, 13 * S, 282 * S, 19 * S), radius=2 * S, fill=(255, 190, 70, 255))
    # фары
    d.rounded_rectangle((290 * S, 66 * S, 298 * S, 75 * S), radius=3 * S, fill=(255, 244, 205, 255))
    d.rounded_rectangle((2 * S, 66 * S, 8 * S, 75 * S), radius=2 * S, fill=(235, 55, 65, 255))
    # колёса
    for cx in (66, 236):
        cy = 88
        d.ellipse(((cx - 21) * S, (cy - 21) * S, (cx + 21) * S, (cy + 21) * S), fill=(6, 12, 20, 255))
        d.ellipse(((cx - 17) * S, (cy - 17) * S, (cx + 17) * S, (cy + 17) * S), fill=(20, 22, 28, 255))
        d.ellipse(((cx - 9) * S, (cy - 9) * S, (cx + 9) * S, (cy + 9) * S), fill=(150, 162, 178, 255))
        d.ellipse(((cx - 3) * S, (cy - 3) * S, (cx + 3) * S, (cy + 3) * S), fill=(60, 66, 80, 255))
    h = max(1, round(width * DH / DW))
    return im.resize((width, h), Image.LANCZOS)


@functools.lru_cache(maxsize=8)
def bus_with_light(width):
    """Автобус + мягкий свет фар впереди и тень под колёсами."""
    bus = bus_sprite(width)
    k = width / DW
    pad_r, pad_b = int(150 * k), int(14 * k)
    W, H = bus.width + pad_r, bus.height + pad_b
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((int(10 * k), bus.height - int(8 * k), bus.width, bus.height + int(10 * k)), fill=(0, 0, 0, 120))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(2, int(5 * k)))))
    beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bx, by = bus.width - int(4 * k), int(72 * k)
    ImageDraw.Draw(beam).polygon([(bx, by), (bx + pad_r - int(40 * k), by - int(6 * k)), (bx + pad_r - int(40 * k), by + int(34 * k)), (bx, by + int(8 * k))], fill=(255, 235, 170, 70))
    out.alpha_composite(beam.filter(ImageFilter.GaussianBlur(max(2, int(6 * k)))))
    out.alpha_composite(bus, (0, 0))
    return out


@functools.lru_cache(maxsize=16)
def bus_front(size):
    """Автобус спереди («морда») — значок для логотипа."""
    S = 4
    n = 100 * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # колёса, выглядывающие снизу
    d.rounded_rectangle((12 * S, 82 * S, 26 * S, 98 * S), radius=3 * S, fill=(14, 18, 24, 255))
    d.rounded_rectangle((74 * S, 82 * S, 88 * S, 98 * S), radius=3 * S, fill=(14, 18, 24, 255))
    # зеркала
    d.rounded_rectangle((1 * S, 30 * S, 8 * S, 52 * S), radius=3 * S, fill=(20, 40, 50, 255))
    d.rounded_rectangle((92 * S, 30 * S, 99 * S, 52 * S), radius=3 * S, fill=(20, 40, 50, 255))
    # корпус
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).rounded_rectangle((8 * S, 8 * S, 92 * S, 90 * S), radius=14 * S, fill=255)
    im.paste(_vgrad(n, n, (74, 196, 208), (18, 112, 128)), (0, 0), mask)
    d = ImageDraw.Draw(im)
    # табло маршрута
    d.rounded_rectangle((26 * S, 12 * S, 74 * S, 20 * S), radius=3 * S, fill=(12, 20, 28, 255))
    d.rounded_rectangle((29 * S, 14 * S, 71 * S, 18 * S), radius=2 * S, fill=(255, 190, 70, 255))
    # лобовое стекло
    wm = Image.new("L", (n, n), 0)
    ImageDraw.Draw(wm).rounded_rectangle((15 * S, 24 * S, 85 * S, 58 * S), radius=8 * S, fill=255)
    im.paste(_vgrad(n, n, (40, 74, 112), (12, 26, 48)), (0, 0), wm)
    gl = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(gl).polygon([(22 * S, 24 * S), (40 * S, 24 * S), (28 * S, 58 * S), (15 * S, 58 * S)], fill=(255, 255, 255, 46))
    gl.putalpha(ImageChops.multiply(gl.getchannel("A"), wm))
    im = Image.alpha_composite(im, gl)
    d = ImageDraw.Draw(im)
    d.line([(50 * S, 24 * S), (50 * S, 58 * S)], fill=(10, 18, 30, 255), width=2 * S)       # разделитель стекла
    # решётка и фары
    d.rounded_rectangle((34 * S, 66 * S, 66 * S, 78 * S), radius=3 * S, fill=(8, 46, 58, 255))
    for x in (40, 46, 52, 58):
        d.line([(x * S, 68 * S), (x * S, 76 * S)], fill=(60, 140, 140, 255), width=S)
    for cx in (22, 78):
        d.ellipse(((cx - 8) * S, 62 * S, (cx + 8) * S, 78 * S), fill=(10, 30, 36, 255))
        d.ellipse(((cx - 6) * S, 64 * S, (cx + 6) * S, 76 * S), fill=(255, 246, 214, 255))
        d.ellipse(((cx - 2) * S, 68 * S, (cx + 2) * S, 72 * S), fill=(255, 255, 255, 255))
    # бампер и номер
    d.rounded_rectangle((12 * S, 80 * S, 88 * S, 88 * S), radius=4 * S, fill=(10, 40, 46, 255))
    d.rounded_rectangle((42 * S, 81 * S, 58 * S, 87 * S), radius=1 * S, fill=(240, 244, 248, 255))
    return im.resize((size, size), Image.LANCZOS)
