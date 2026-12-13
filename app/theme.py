"""Палитра и прозрачность. Цвета меняются по теме: обычная (ночная), зима, весна, лето, осень."""
import datetime

TEXT = "#eef4fb"
MUTED = "#9bb3cf"

PALETTES = {      # акцент повторяет цвет автобуса на картинке сезона
    "default": dict(accent="#3a86e8", hover="#6fb0ff", dark="#04142e", tint=(7, 14, 30)),      # ночь: синий автобус
    "newyear": dict(accent="#3d8bf2", hover="#8fc0ff", dark="#051c3a", tint=(8, 14, 40)),     # Новый год: синий автобус, золотые огни
    "winter": dict(accent="#3d8bf2", hover="#86bcff", dark="#051c3a", tint=(8, 18, 44)),       # синий
    "spring": dict(accent="#e0479e", hover="#f27cbd", dark="#3a0a24", tint=(34, 12, 28)),      # розовый
    "summer": dict(accent="#4cc15a", hover="#86dc8e", dark="#082a10", tint=(10, 26, 18)),      # зелёный
    "autumn": dict(accent="#ee7a2e", hover="#ffa05c", dark="#3a1500", tint=(34, 16, 10)),      # оранжевый
}

# Прозрачность стеклянных панелей: 0 — полностью прозрачные, 1 — сплошные
PANEL_ALPHA = 0.05     # главная панель
BAR_ALPHA = 0.30       # верхняя и нижняя панели
SIDE_ALPHA = 0.10      # левая панель
PLATE_ALPHA = 0.30     # подложки под текстом
DIM = 0.0              # общее затемнение фона (режим «лучшей читаемости»)

THEME = "default"
ACCENT = "#3a86e8"
ACCENT_HOVER = "#6fb0ff"
ACCENT_DARK = "#04142e"
ACCENT_RGB = (58, 134, 232)
HOVER_RGB = (111, 176, 255)
TINT = (7, 14, 30)


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def season_for(date=None):
    """Сезон по календарю: зима 12-2, весна 3-5, лето 6-8, осень 9-11."""
    m = (date or datetime.date.today()).month
    return "winter" if m in (12, 1, 2) else "spring" if m in (3, 4, 5) else "summer" if m in (6, 7, 8) else "autumn"


def apply(name, readable=True):
    """Применить тему: цвета акцентов, тон стекла, затемнение для читаемости."""
    global THEME, ACCENT, ACCENT_HOVER, ACCENT_DARK, ACCENT_RGB, HOVER_RGB, TINT
    global PANEL_ALPHA, BAR_ALPHA, SIDE_ALPHA, PLATE_ALPHA, DIM
    p = PALETTES.get(name, PALETTES["default"])
    THEME = name if name in PALETTES else "default"
    ACCENT, ACCENT_HOVER, ACCENT_DARK = p["accent"], p["hover"], p["dark"]
    ACCENT_RGB, HOVER_RGB, TINT = _rgb(p["accent"]), _rgb(p["hover"]), p["tint"]
    seasonal = THEME != "default"                   # яркие картинки — панели и подложки плотнее
    PANEL_ALPHA = 0.05 + (0.05 if seasonal else 0) + (0.05 if readable else 0)
    BAR_ALPHA = 0.30 + (0.10 if seasonal else 0) + (0.08 if readable else 0)
    SIDE_ALPHA = 0.10 + (0.12 if seasonal else 0) + (0.06 if readable else 0)
    PLATE_ALPHA = 0.30 + (0.22 if seasonal else 0) + (0.06 if readable else 0)
    DIM = (0.10 if readable else 0.0) + (0.04 if seasonal and readable else 0.0)


apply("default", True)
