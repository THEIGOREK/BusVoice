"""Флаги стран, нарисованные кодом: русский, украинский, английский (Union Jack)."""
import functools
from PIL import Image, ImageChops, ImageDraw


@functools.lru_cache(maxsize=32)
def flag(code, w=30, h=20):
    S = 5
    W, H = w * S, h * S
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if code == "ru":
        d.rectangle((0, 0, W, H // 3), fill=(244, 246, 250, 255))
        d.rectangle((0, H // 3, W, 2 * H // 3), fill=(0, 57, 166, 255))
        d.rectangle((0, 2 * H // 3, W, H), fill=(213, 43, 30, 255))
    elif code == "uk":
        d.rectangle((0, 0, W, H // 2), fill=(0, 87, 183, 255))
        d.rectangle((0, H // 2, W, H), fill=(255, 215, 0, 255))
    else:  # en — Union Jack
        blue, white, red = (1, 33, 105, 255), (255, 255, 255, 255), (200, 16, 46, 255)
        d.rectangle((0, 0, W, H), fill=blue)
        d.line([(0, 0), (W, H)], fill=white, width=int(H * 0.22))
        d.line([(0, H), (W, 0)], fill=white, width=int(H * 0.22))
        d.line([(0, 0), (W, H)], fill=red, width=int(H * 0.08))
        d.line([(0, H), (W, 0)], fill=red, width=int(H * 0.08))
        d.rectangle((W * 0.5 - H * 0.18, 0, W * 0.5 + H * 0.18, H), fill=white)
        d.rectangle((0, H * 0.5 - H * 0.18, W, H * 0.5 + H * 0.18), fill=white)
        d.rectangle((W * 0.5 - H * 0.10, 0, W * 0.5 + H * 0.10, H), fill=red)
        d.rectangle((0, H * 0.5 - H * 0.10, W, H * 0.5 + H * 0.10), fill=red)
    # скругление, блик и тонкая рамка
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, H - 1), radius=4 * S, fill=255)
    im.putalpha(ImageChops.multiply(im.getchannel("A"), mask))
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(gl).polygon([(0, 0), (W * 0.7, 0), (W * 0.3, H), (0, H)], fill=(255, 255, 255, 34))
    gl.putalpha(ImageChops.multiply(gl.getchannel("A"), mask))
    im = Image.alpha_composite(im, gl)
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.rounded_rectangle((0, 0, W - 1, H - 1), radius=4 * S, outline=(255, 255, 255, 110), width=S)
    im = Image.alpha_composite(im, ring)
    return im.resize((w, h), Image.LANCZOS)
