from pathlib import Path
from PIL import Image
import math

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "readme-gifs"
OUT.mkdir(exist_ok=True)
SOURCES = [
    "screen_home.jpg", "themes.jpg", "screen_auto.jpg",
    "screen_routes.jpg", "screen_settings.jpg", "screen_update.jpg",
    "screen_appearance.jpg", "screen_holiday.jpg", "screen_donate.jpg",
]
FRAMES = 20
WIDTH = 900

for filename in SOURCES:
    source = ROOT / filename
    if not source.exists():
        print(f"Skip missing image: {filename}")
        continue
    with Image.open(source) as original:
        original = original.convert("RGB")
        ratio = min(1.0, WIDTH / original.width)
        base = original.resize((round(original.width * ratio), round(original.height * ratio)), Image.Resampling.LANCZOS)
        w, h = base.size
        frames = []
        for i in range(FRAMES):
            # A gentle breathing zoom that returns smoothly to the original scale.
            phase = (1 - math.cos(2 * math.pi * i / FRAMES)) / 2
            scale = 1.0 + 0.035 * phase
            nw, nh = round(w * scale), round(h * scale)
            enlarged = base.resize((nw, nh), Image.Resampling.LANCZOS)
            left, top = (nw - w) // 2, (nh - h) // 2
            frame = enlarged.crop((left, top, left + w, top + h))
            frames.append(frame.convert("P", palette=Image.Palette.ADAPTIVE, colors=128))
        target = OUT / (Path(filename).stem + ".gif")
        frames[0].save(
            target, save_all=True, append_images=frames[1:],
            duration=100, loop=0, optimize=True, disposal=2
        )
        print(f"Created {target.relative_to(ROOT)} ({target.stat().st_size} bytes)")
