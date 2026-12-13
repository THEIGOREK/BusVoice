"""Живой фон — ЛЁГКИЙ вариант (Tk сам двигает готовые картинки, Python почти не нагружается).

Фон — неподвижная картинка. Поверх неё:
- «покачивание» деревьев и неба: короткие циклы заранее посчитанных кадров участков картинки (считаются один раз в фоне);
- частицы (листья, снег, лепестки): маленькие картинки, которые просто двигаются;
- мерцание света фонарей: переключение нескольких готовых картинок.
Сцена выбирается по теме (ночь / зима / весна / лето / осень). Уровни анимации: 0 — выкл, 1 — лёгкая (частицы и свет),
2 — полная (ещё покачивание деревьев и неба)."""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

from .paths import resource

TAU = 2 * math.pi

# (вид, прямоугольник в координатах исходной картинки, размах в px, период в секундах, фаза)
SCENES = {
    # координаты — в пикселях исходных картинок 1672x941
    "default": dict(          # ночь (Основа.png)
        img="background.png",
        regions=[("tree", (0, 0, 330, 660), 4.0, 3.2, 0.0), ("tree", (1380, 400, 1672, 780), 3.0, 3.0, 1.4),
                 ("sky", (330, 0, 1672, 300), 2.5, 7.0, 0.0)],
        moon=(1442, 92, 46), lamps=[(310, 190, 1.0), (1405, 474, 0.6), (1048, 555, 0.5), (730, 632, 0.45), (332, 511, 0.4)],
        particles=None),
    "spring": dict(
        img="backgrounds/spring.jpg",
        regions=[("tree", (0, 0, 600, 660), 5.0, 3.4, 0.0), ("tree", (1130, 330, 1672, 700), 3.5, 3.0, 1.2),
                 ("sky", (330, 0, 1672, 320), 2.0, 7.0, 0.0)],
        moon=None, lamps=[(505, 137, 0.7)], particles="petals"),
    "summer": dict(
        img="backgrounds/summer.jpg",
        regions=[("tree", (0, 0, 600, 660), 5.0, 3.2, 0.0), ("tree", (1400, 130, 1672, 680), 4.0, 3.0, 1.4),
                 ("sky", (330, 0, 1300, 340), 2.0, 7.0, 0.0)],
        moon=None, lamps=[], particles=None),
    "autumn": dict(
        img="backgrounds/autumn.jpg",
        regions=[("tree", (0, 0, 600, 660), 5.0, 3.3, 0.0), ("tree", (1420, 130, 1672, 700), 4.0, 3.0, 1.4),
                 ("sky", (330, 0, 1672, 330), 2.0, 7.0, 0.0)],
        moon=None, lamps=[], particles="leaves"),
    "newyear": dict(          # Новый год (Настройки -> Праздники): ёлка и гирлянды мерцают, идёт снег
        img="backgrounds/newyear.jpg",
        regions=[("tree", (0, 0, 560, 640), 3.0, 3.4, 0.0), ("sky", (440, 0, 1672, 300), 1.5, 7.0, 0.0)],
        moon=None, lamps=[(505, 105, 0.9), (141, 600, 0.46, (255, 240, 196), 1.1), (509, 125, 0.46, (255, 214, 120), 1.4), (122, 463, 0.46, (255, 214, 120), 1.7), (50, 285, 0.46, (255, 240, 196), 2.0), (66, 603, 0.46, (255, 214, 120), 2.3), (122, 221, 0.46, (255, 214, 120), 2.6), (1454, 534, 0.46, (255, 240, 196), 1.2), (1190, 573, 0.46, (255, 214, 120), 1.5), (1025, 590, 0.46, (255, 214, 120), 1.8), (81, 198, 0.46, (255, 240, 196), 2.1), (1160, 557, 0.46, (255, 214, 120), 2.4), (320, 632, 0.46, (255, 214, 120), 2.7), (259, 632, 0.46, (255, 240, 196), 1.3), (1121, 547, 0.46, (255, 214, 120), 1.6), (1579, 477, 0.46, (255, 214, 120), 1.9), (131, 558, 0.46, (255, 240, 196), 2.2), (1137, 568, 0.46, (255, 214, 120), 2.5), (1475, 575, 0.46, (255, 214, 120), 1.1), (97, 288, 0.46, (255, 240, 196), 1.4), (1544, 524, 0.46, (255, 214, 120), 1.7), (55, 196, 0.46, (255, 214, 120), 2.0), (1315, 631, 0.46, (255, 240, 196), 2.3), (169, 512, 0.46, (255, 214, 120), 2.6), (208, 17, 0.34, (255, 214, 120), 1.2), (165, 200, 0.34, (255, 240, 196), 1.5), (262, 360, 0.34, (255, 214, 120), 1.8), (8, 263, 0.34, (255, 214, 120), 2.1), (7, 611, 0.34, (255, 240, 196), 2.4), (67, 233, 0.34, (255, 214, 120), 2.7), (605, 415, 0.34, (255, 214, 120), 1.3), (1563, 433, 0.34, (255, 240, 196), 1.6), (27, 222, 0.34, (255, 214, 120), 1.9), (1090, 617, 0.34, (255, 214, 120), 2.2), (1623, 495, 0.34, (255, 240, 196), 2.5), (1605, 515, 0.34, (255, 214, 120), 1.1), (1605, 460, 0.34, (255, 214, 120), 1.4), (1009, 472, 0.34, (255, 240, 196), 1.7), (339, 578, 0.34, (255, 214, 120), 2.0), (1274, 601, 0.34, (255, 214, 120), 2.3), (1606, 397, 0.34, (255, 240, 196), 2.6), (1512, 499, 0.34, (255, 214, 120), 1.2), (1484, 513, 0.34, (255, 214, 120), 1.5), (52, 633, 0.34, (255, 240, 196), 1.8), (508, 102, 0.34, (255, 214, 120), 2.1), (302, 327, 0.34, (255, 214, 120), 2.4), (1339, 623, 0.34, (255, 240, 196), 2.7), (1105, 423, 0.34, (255, 214, 120), 1.3), (1140, 477, 0.34, (255, 214, 120), 1.6), (1619, 627, 0.34, (255, 240, 196), 1.9), (46, 523, 0.34, (255, 214, 120), 2.2), (27, 169, 0.34, (255, 214, 120), 2.5), (1638, 474, 0.34, (255, 240, 196), 1.1), (417, 138, 0.34, (255, 214, 120), 1.4), (309, 132, 0.34, (255, 214, 120), 1.7), (845, 428, 0.34, (255, 240, 196), 2.0), (164, 172, 0.34, (255, 214, 120), 2.3), (234, 197, 0.34, (255, 214, 120), 2.6), (1549, 475, 0.34, (255, 240, 196), 1.2), (1089, 505, 0.34, (255, 214, 120), 1.5), (1035, 513, 0.34, (255, 214, 120), 1.8), (1663, 499, 0.34, (255, 240, 196), 2.1), (249, 592, 0.34, (255, 214, 120), 2.4), (1615, 440, 0.34, (255, 214, 120), 2.7), (200, 615, 0.34, (255, 240, 196), 1.3), (52, 152, 0.34, (255, 214, 120), 1.6), (338, 154, 0.34, (255, 214, 120), 1.9), (389, 502, 0.34, (255, 240, 196), 2.2), (1382, 544, 0.34, (255, 214, 120), 2.5), (152, 337, 0.34, (255, 214, 120), 1.1), (253, 476, 0.34, (255, 240, 196), 1.4), (369, 222, 0.34, (255, 214, 120), 1.7), (1643, 372, 0.34, (255, 214, 120), 2.0), (1064, 518, 0.34, (255, 240, 196), 2.3), (50, 561, 0.34, (255, 214, 120), 2.6), (315, 194, 0.34, (255, 214, 120), 1.2), (381, 537, 0.34, (255, 240, 196), 1.5), (243, 226, 0.34, (255, 214, 120), 1.8), (273, 329, 0.34, (255, 214, 120), 2.1), (981, 498, 0.34, (255, 240, 196), 2.4), (1218, 574, 0.34, (255, 214, 120), 2.7), (83, 151, 0.34, (255, 214, 120), 1.3), (148, 228, 0.34, (255, 240, 196), 1.6), (1662, 411, 0.34, (255, 214, 120), 1.9), (1013, 439, 0.34, (255, 214, 120), 2.2), (281, 430, 0.34, (255, 240, 196), 2.5), (1292, 544, 0.34, (255, 214, 120), 1.1), (1479, 548, 0.34, (255, 214, 120), 1.4), (1371, 626, 0.34, (255, 240, 196), 1.7), (222, 139, 0.34, (255, 214, 120), 2.0), (1333, 178, 1.0, (255, 236, 170), 0.9)], particles="snow"),
    "winter": dict(
        img="backgrounds/winter.jpg",
        regions=[("tree", (0, 0, 600, 680), 4.0, 3.2, 0.0), ("tree", (1420, 130, 1672, 700), 3.0, 3.0, 1.4),
                 ("sky", (330, 0, 1672, 330), 2.0, 7.0, 0.0)],
        moon=None, lamps=[(505, 137, 0.9)], particles="snow"),
}
# если положить свою картинку assets/backgrounds/default.jpg (или .png) — ночная тема возьмёт её; области задаются долями кадра
CUSTOM_DEFAULT = dict(
    regions=[("tree", (0.0, 0.0, 0.38, 0.66), 4.5, 3.2, 0.0), ("tree", (0.70, 0.0, 1.0, 0.62), 3.5, 3.0, 1.3),
             ("sky", (0.25, 0.0, 1.0, 0.30), 2.5, 7.0, 0.0)],
    moon=None, lamps=[], particles=None)

FRAMES_TREE, FRAMES_SKY = 24, 12


def _feather_mask(w, h, f):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((f, f, w - f, h - f), radius=f, fill=255)
    return m.filter(ImageFilter.GaussianBlur(f / 2.0))


def _leaf_sprite(color, size, angle):
    S = 4
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(n * .5, n * .06), (n * .78, n * .38), (n * .70, n * .70), (n * .5, n * .94), (n * .30, n * .70), (n * .22, n * .38)], fill=color + (235,))
    d.line([(n * .5, n * .10), (n * .5, n * .92)], fill=(90, 40, 10, 200), width=max(1, S // 2))
    return im.rotate(angle, resample=Image.BICUBIC).resize((size, size), Image.LANCZOS)


def _dot_sprite(size, alpha):
    S = 4
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((S, S, n - S, n - S), fill=(255, 255, 255, alpha))
    return im.filter(ImageFilter.GaussianBlur(S * 0.5)).resize((size, size), Image.LANCZOS)


def _find_custom(names=("default.jpg", "default.jpeg", "default.png")):
    for n in names:
        p = resource("assets", "backgrounds", n)
        if os.path.isfile(p):
            return p
    return None


class Scene:
    def __init__(self, name="default", dim=0.0):
        self.name = name if name in SCENES else "default"
        self.dim = dim
        self.cfg = SCENES[self.name]
        self.custom = False
        src_path = resource("assets", *self.cfg["img"].split("/"))
        regions = self.cfg["regions"]
        self.moon_cfg, self.lamps_cfg, self.particles_kind = self.cfg["moon"], self.cfg["lamps"], self.cfg["particles"]
        if self.name == "default":
            cp = _find_custom()
        elif self.name == "newyear":              # праздничная картинка автора: assets/backgrounds/holiday.jpg встаёт сама
            cp = _find_custom(("holiday.jpg", "holiday.jpeg", "holiday.png"))
        else:
            cp = None
        if cp:
            src_path, self.custom = cp, True
        try:
            self.src = Image.open(src_path).convert("RGB")
        except Exception:
            self.src = Image.new("RGB", (1920, 1080), (10, 20, 38))
        if self.custom:                       # области — в долях кадра -> в пиксели картинки
            sw, sh = self.src.size
            regions = [(k, (int(b[0] * sw), int(b[1] * sh), int(b[2] * sw), int(b[3] * sh)), a, p, ph)
                       for k, b, a, p, ph in CUSTOM_DEFAULT["regions"]]
            self.moon_cfg, self.lamps_cfg, self.particles_kind = None, [], None
        self.regions_cfg = regions
        self._size = None

    # ------------------------------------------------------------------ подготовка под размер окна
    def prepare(self, w, h):
        """Неподвижный фон под размер окна + описания лёгких анимаций. Быстро (доли секунды)."""
        if self._size == (w, h):
            return
        sw, sh = self.src.size
        k = max(w / sw, h / sh)
        nw, nh = int(sw * k + 0.5), int(sh * k + 0.5)
        ox, oy = (nw - w) // 2, (nh - h) // 2
        base = self.src.resize((nw, nh), Image.LANCZOS).crop((ox, oy, ox + w, oy + h))
        if self.dim > 0:
            base = Image.blend(base, Image.new("RGB", base.size, (0, 0, 0)), self.dim)
        self.base, self.k, self.ox, self.oy, self._size = base, k, ox, oy, (w, h)
        # области покачивания (в координатах окна)
        self.regions = []
        for kind, box, amp, period, phase in self.regions_cfg:
            x0, y0 = max(0, int(box[0] * k - ox)), max(0, int(box[1] * k - oy))
            x1, y1 = min(w, int(box[2] * k - ox)), min(h, int(box[3] * k - oy))
            if x1 - x0 >= 40 and y1 - y0 >= 40:
                self.regions.append(dict(kind=kind, box=(x0, y0, x1, y1), amp=amp * k, period=period, phase=phase))
        # луна не должна «плавать» вместе с небом
        self.moon = None
        if self.moon_cfg:
            mx, my, mr = self.moon_cfg
            cx, cy, r = mx * k - ox, my * k - oy, mr * k
            b = (int(cx - r), int(cy - r), int(cx + r), int(cy + r))
            m = Image.new("L", (b[2] - b[0], b[3] - b[1]), 0)
            ImageDraw.Draw(m).ellipse((2, 2, m.width - 2, m.height - 2), fill=255)
            patch = base.crop(b).convert("RGBA")
            patch.putalpha(m.filter(ImageFilter.GaussianBlur(3)))
            self.moon = (b, patch)
        # свет фонарей: картинки с разной яркостью (Tk сам смешивает их с фоном)
        self.lamps = []
        cache = {}
        for cfg in self.lamps_cfg:
            lx, ly, sc = cfg[0], cfg[1], cfg[2]
            color = tuple(cfg[3]) if len(cfg) > 3 else (255, 196, 110)
            speed = cfg[4] if len(cfg) > 4 else 1.6
            r = max(8, int(70 * sc * k))
            lx_, ly_ = int(lx * k - ox), int(ly * k - oy)
            if not (-r <= lx_ <= w + r and -r <= ly_ <= h + r):
                continue                                   # огонёк за краем кадра
            key = (r, color)
            if key not in cache:                           # одинаковые огоньки делят одни и те же картинки (экономим память)
                g = Image.new("L", (r * 4, r * 4), 0)
                ImageDraw.Draw(g).ellipse((r, r, r * 3, r * 3), fill=150)
                g = g.filter(ImageFilter.GaussianBlur(r * 0.7))
                levels = []
                for a in (0.22, 0.38, 0.54, 0.70, 0.86):
                    im = Image.new("RGBA", g.size, color + (0,))
                    im.putalpha(g.point(lambda v, a=a: int(v * a)))
                    levels.append(im)
                cache[key] = levels
            self.lamps.append(dict(x=lx_, y=ly_, levels=cache[key], ph=random.random() * 6.28, sp=speed))
        # частицы: листья / снег / лепестки
        self.parts = []
        rnd = random.Random(5)
        sc = h / 1080.0
        kind = self.particles_kind
        if kind == "leaves":
            cols = [(236, 130, 30), (250, 180, 40), (205, 70, 30), (170, 90, 30)]
            for i in range(34):
                s_ = max(6, int(rnd.choice((14, 20, 27)) * sc))
                spr = _leaf_sprite(rnd.choice(cols), s_, rnd.uniform(0, 360))
                self.parts.append(dict(sp=spr, x=rnd.random() * w, y=rnd.random() * (h + 60), vy=rnd.uniform(38, 80) * sc,
                                       ax=rnd.uniform(14, 40) * sc, om=rnd.uniform(0.5, 1.2), ph=rnd.uniform(0, 6.28)))
        elif kind == "snow":
            sprites = [_dot_sprite(max(3, int(s_ * sc)), a) for s_ in (4, 6, 9) for a in (150, 210)]
            for i in range(80):
                self.parts.append(dict(sp=rnd.choice(sprites), x=rnd.random() * w, y=rnd.random() * (h + 40), vy=rnd.uniform(24, 58) * sc,
                                       ax=rnd.uniform(6, 18) * sc, om=rnd.uniform(0.3, 0.9), ph=rnd.uniform(0, 6.28)))
        elif kind == "petals":
            cols = [(255, 190, 215), (250, 160, 195), (255, 220, 232)]
            for i in range(20):
                s_ = max(5, int(rnd.choice((10, 14)) * sc))
                spr = _leaf_sprite(rnd.choice(cols), s_, rnd.uniform(0, 360))
                self.parts.append(dict(sp=spr, x=rnd.random() * w, y=rnd.random() * (h + 40), vy=rnd.uniform(22, 50) * sc,
                                       ax=rnd.uniform(14, 34) * sc, om=rnd.uniform(0.4, 1.0), ph=rnd.uniform(0, 6.28)))

    def static(self, w, h):
        self.prepare(w, h)
        return self.base.copy()

    @staticmethod
    def particle_xy(p, t, h):
        return p["x"] + p["ax"] * math.sin(p["om"] * t + p["ph"]), (p["y"] + p["vy"] * t) % (h + 60) - 30

    # ------------------------------------------------------------------ готовые кадры покачивания (тяжёлое — в фоновом потоке)
    def build_patches(self, cancel=None):
        """Для каждой области — цикл кадров. Возвращает [{box, frames:[RGBA], fps}]. Один раз при смене темы/размера."""
        out = []
        for reg in self.regions:
            if cancel is not None and cancel.is_set():
                return []
            n = FRAMES_TREE if reg["kind"] == "tree" else FRAMES_SKY
            x0, y0, x1, y1 = reg["box"]
            w, h = x1 - x0, y1 - y0
            mask = _feather_mask(w, h, max(8, int(min(w, h) * 0.06)))
            crop = self.base.crop(reg["box"])
            frames = []
            for i in range(n):
                if cancel is not None and cancel.is_set():
                    return []
                fr = self._warp(crop, w, h, reg, i / float(n)).convert("RGBA")
                fr.putalpha(mask)
                frames.append(fr)
            out.append(dict(box=reg["box"], frames=frames, fps=n / float(reg["period"])))
        return out

    @staticmethod
    def _warp(crop, w, h, reg, ph_t):
        cols, rows = 7, 6
        amp, kind, ph = reg["amp"], reg["kind"], reg["phase"]

        def disp(i, j):
            fx, fy = i / cols, j / rows
            taper = math.sin(math.pi * fx)                      # по бокам участок не двигается — шва не видно
            wgt = ((1.0 - fy) * 0.9 + 0.1) if kind == "tree" else (0.5 + 0.5 * math.sin(math.pi * fy))
            dx = amp * taper * wgt * math.sin(TAU * (ph_t + fx * 0.8 + fy * 0.5 + ph))
            dy = amp * 0.35 * taper * wgt * math.sin(TAU * (ph_t + fx * 0.6 + ph * 1.7))
            return dx, dy

        cw, ch = w / cols, h / rows
        mesh = []
        for j in range(rows):
            for i in range(cols):
                dst = (int(i * cw), int(j * ch), int((i + 1) * cw) if i < cols - 1 else w, int((j + 1) * ch) if j < rows - 1 else h)
                nw, sw_, se, ne = disp(i, j), disp(i, j + 1), disp(i + 1, j + 1), disp(i + 1, j)
                quad = (i * cw + nw[0], j * ch + nw[1], i * cw + sw_[0], (j + 1) * ch + sw_[1],
                        (i + 1) * cw + se[0], (j + 1) * ch + se[1], (i + 1) * cw + ne[0], j * ch + ne[1])
                mesh.append((dst, quad))
        return crop.transform((w, h), Image.MESH, mesh, Image.BILINEAR)
