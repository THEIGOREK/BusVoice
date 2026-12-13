"""Состояние программы и отрисовка кадра (без tkinter — поэтому легко проверять картинкой)."""
import math
import time
import webbrowser
from PIL import Image, ImageDraw
from . import theme as T, settings as S, render as R
from .scene import Scene
from .paths import resource
from .bus import bus_front
from .i18n import LANGS, tr, tip
from .tts import VOICES, voice_label
from .icons import badge
from .render import (BlendDraw, font, text, panel, bar_sprite, slider_sprite, toggle_sprite,
                     blit, glow_sprite, button_anim, donate_sprite, rrect, status_icon, icon)
from .version import APP_NAME, VERSION, AUTHOR, GITHUB_URL, SUPPORT_URL, DONATE_CARD_URL, LINKS

TAB_KEYS = ["home", "routes", "music", "auto", "settings", "weather"]
DEV_TABS = ("weather",)        # разделы «в разработке»: кнопка есть, но недоступна
RIGHT = [("langs", "nav_langs", 118), ("guide", "nav_guide", 92), ("update", "nav_update", 126)]
TAB_ICONS = {"home": "grid", "routes": "route", "music": "music", "auto": "wheel", "settings": "gear", "weather": "cloud"}
RIGHT_ICONS = {"guide": "book", "update": "reset"}
# (подпись = ключ в LINKS, значок). Пятая кнопка идёт на всю ширину отдельным рядом.
SOCIAL = [("YouTube", "youtube"), ("VK", "vk"), ("Telegram", "telegram"), ("GitHub", "github")]
SOC_H = 2 * 40 + 6         # два ряда кнопок связи
MONTHS = {
    "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
    "uk": ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
}
TOP, BOT = 14, 76          # верхний отступ / низ главной панели
SIDE = 16                  # внешний отступ
SB_W = 250                 # ширина левой панели
CX0 = SIDE + SB_W + 12     # левый край главной области
CLOCK_W = 240
WEEKDAYS = {"ru": ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"],
            "uk": ["Понеділок", "Вівторок", "Середа", "Четвер", "П’ятниця", "Субота", "Неділя"],
            "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]}

STATUS_COLOR = {"common": (136, 156, 182), "map": (92, 204, 142), "manual": (242, 192, 84), "none": (232, 92, 104)}
STATUS_KEY = {"common": "st_common", "map": "st_map", "manual": "st_manual", "none": "st_none"}


def wrap(txt, f, maxw):
    """Перенос текста по ширине (по словам)."""
    lines, cur = [], ""
    for word in txt.split():
        t = (cur + " " + word).strip()
        if f.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit(txt, f, maxw):
    """Обрезает строку с многоточием, чтобы влезла в ширину."""
    if f.getlength(txt) <= maxw:
        return txt
    while txt and f.getlength(txt + "…") > maxw:
        txt = txt[:-1]
    return txt + "…"


def mlib_fmt(sec):
    sec = int(max(0, sec))
    return "%d:%02d" % (sec // 60, sec % 60) if sec < 3600 else "%d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)


class Screen:
    def __init__(self):
        self.page, self.hover, self.press = "home", None, None
        self.data = S.load()
        if self.data.get("lang") not in [c for c, _ in LANGS]:
            self.data["lang"] = "ru"
        self.i = 0                  # номер текущей остановки на пульте
        self.hot = []
        self.status = None          # None -> «Готово» на текущем языке
        self.status_kind = None     # "ok" / "err" / None
        self.sliders = {}           # id -> (x, ширина, мин, макс, шаг, ключ в настройках)
        self.anim = {}              # id -> 0..1, плавность наведения
        self._tm = time.perf_counter()
        self._t0 = time.perf_counter()
        self.handler = None         # обработчик действий окна (ставит App): handler(id)
        self.map_cur = ""           # текущая карта
        self.route_cur = ""         # текущий маршрут
        self.rows = []              # [(остановка, статус, путь)]
        self.sel, self.scroll = -1, 0
        self.set_scroll = 0         # прокрутка страницы «Настройки»
        self.recording = None       # действие, для которого записывается сочетание клавиш
        self.hk_edit = dict(self.data["hotkeys"])
        self.rects, self.tbl = {}, None
        self.mouse, self.hover_since = (0, 0), 0.0
        self._ui, self._ui_sig = None, None
        self._set_hc = 2400
        self.auto = {"running": False, "next": "\u2014", "route": "", "folder": "", "hof": "",
                     "trips": [], "trip": -1, "telem": False}
        self.mu_provider = None      # функция, дающая модель раздела «Музыка» (задаёт приложение)
        self.mu_scroll, self.mu_key, self.mu_box = 0, None, None
        self.popup = None            # открытое всплывающее окно ("donate" / "theme")
        # обновления: state = idle / checking / none / avail / downloading / done_wait / error
        self.upd = {"state": "idle", "info": None, "progress": 0.0, "error": "", "done": None}
        self.scene = None
        self.edge_state = "missing"   # нейроголоса: ready / missing / installing / error
        self.refresh_theme()

    def tr(self, key):
        return tr(key, self.data["lang"])

    # ------------------------------------------------------------ тема и живой фон
    def theme_name(self):
        mode = self.data.get("theme_mode", "season")
        if mode == "holiday":
            return "newyear"                                   # праздничное оформление (картинку заливает автор, см. assets/README.txt)
        return "default" if mode == "standard" else T.season_for()

    def refresh_theme(self):
        """Выбрать тему по календарю (или обычную), применить цвета и подготовить фон."""
        name = self.theme_name()
        T.apply(name, self.data.get("theme_readable", True))
        R.refresh_theme()
        self.scene = Scene(name, T.DIM)
        self._ui_sig = None

    def now(self):
        return time.perf_counter() - self._t0

    def set_hover(self, id, x, y):
        if id != self.hover:
            self.hover = id
            self.mouse = (x, y)
            self.hover_since = time.perf_counter()

    # ------------------------------------------------------------ подложки под текстом
    def _plates(self, w, h):
        """Полупрозрачные тёмные подложки под текстом — чтобы читалось на любом фоне."""
        cx = (CX0 + w - SIDE) // 2
        sy = h - SIDE - 12 - 62 - 12 - SOC_H
        out = [(SIDE + 10, TOP + 8, SB_W - 20, 120),                       # логотип и подпись
               (SIDE + 10, sy - 60, SB_W - 20, SOC_H + 64)]                # блок связи
        if self.page == "home":
            cy = (84 + h - BOT - 130) // 2
            out += [(cx - 300, cy - 186, 600, 428)]
        elif self.page in ("routes", "auto", "settings", "update", "music"):
            out += [(CX0 + 12, 92, w - SIDE - CX0 - 24, h - BOT - 100)]
        else:
            cy = (84 + h - BOT - 90) // 2
            if self.page == "langs":
                out += [(cx - 260, cy - 180, 520, 340)]
            elif self.page == "guide":
                out += [(cx - 330, cy - 132, 660, 270)]
            else:
                out += [(cx - 330, cy - 70, 660, 160)]
        return out

    # ------------------------------------------------------------ кадр: живой фон + слой интерфейса
    def _sig(self, w, h):
        return repr((w, h, self.page, self.hover, self.press, self.i, self.sel, self.scroll, self.set_scroll, self.status,
                     self.status_kind, self.map_cur, self.route_cur, hash(tuple(self.rows)), self.recording,
                     tuple(sorted(self.hk_edit.items())), tuple(sorted((k, round(v, 2)) for k, v in self.anim.items())),
                     repr(self.data), repr(self.auto), time.localtime().tm_sec, T.THEME, self.edge_state, self.popup, repr(self.upd),
                     (self.mu_provider()["sig"], self.mu_scroll) if (self.page == "music" and self.mu_provider) else None))

    def ui_layer(self, w, h):
        """Прозрачный слой интерфейса. Возвращает (картинка, изменился_ли). Перерисовывается, только когда что-то изменилось."""
        sig = self._sig(w, h)
        changed = sig != self._ui_sig
        if changed:
            ui = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            self.hot = []
            self._draw_ui(ui, w, h)
            self._ui, self._ui_sig = ui, sig
        return self._ui, changed

    def render(self, w, h):
        """Статичный кадр целиком (для проверки внешнего вида). В окне фон и интерфейс — отдельные слои."""
        ui, _ = self.ui_layer(w, h)
        out = self.scene.static(w, h).convert("RGBA")
        out.alpha_composite(ui)
        return out.convert("RGB")

    def _draw_ui(self, ui, w, h):
        cw = w - SIDE - CX0
        panel(ui, (SIDE, TOP, SB_W, h - TOP - SIDE), 26, T.SIDE_ALPHA)
        panel(ui, (CX0, TOP, cw, 64), 30, T.BAR_ALPHA)
        panel(ui, (CX0, 84, cw, h - 84 - BOT), 26, T.PANEL_ALPHA)
        panel(ui, (CX0, h - 62, cw, 46), 23, T.BAR_ALPHA)
        for (x, y, pw, ph) in self._plates(w, h):
            panel(ui, (x, y, pw, ph), 24, T.PLATE_ALPHA, (175, 215, 245, 80))
        panel(ui, (w - SIDE - 22 - CLOCK_W - 12, TOP + 4, CLOCK_W + 24, 56), 18, 0.55, (175, 215, 245, 70))
        d = BlendDraw(ui)
        self._side(ui, d, w, h)
        self._top(ui, d, w)
        page = {"home": self._home, "settings": self._settings, "guide": self._guide,
                "langs": self._langs, "routes": self._routes, "auto": self._auto, "update": self._update, "music": self._music}.get(self.page)
        (page or self._stub)(ui, d, w, h)
        self._bottom(ui, d, w, h)
        if self.popup == "donate":
            self._donate_popup(ui, d, w, h)
        elif self.popup == "theme":
            self._theme_popup(ui, d, w, h)

    def _t(self, id):
        return self.anim.get(id, 0.0)

    def _pressed(self, id):
        return self.press == id and self.hover == id

    def step(self):
        """Один шаг плавной анимации наведения. Возвращает True, пока что-то ещё меняется."""
        now = time.perf_counter()
        dt = min(0.1, now - self._tm)
        self._tm = now
        k = 1 - math.exp(-dt * 16)
        busy = False
        for id in set(self.anim) | ({self.hover} if self.hover else set()):
            target = 1.0 if id == self.hover else 0.0
            cur = self.anim.get(id, 0.0)
            cur += (target - cur) * k
            if abs(target - cur) < 0.012:
                cur = target
            else:
                busy = True
            if cur == 0.0 and target == 0.0:
                self.anim.pop(id, None)
            else:
                self.anim[id] = cur
        return busy

    def _btn(self, img, id, x, y, w, h, label, kind="ghost", ic=None, size=14):
        t = 0.0 if kind == "off" else self._t(id)
        pressed = False if kind == "off" else self._pressed(id)
        # подбираем размер шрифта, чтобы подпись вошла в кнопку (длинные слова на других языках)
        reserve = 16 + (int(size * 1.9) + 8 if ic and ic.startswith("flag:") else (int(size * 1.2) + 8 if ic else 0))
        while size > 11 and font(size, True).getlength(label) > w - reserve:
            size -= 1
        base_a = {"primary": 120, "danger": 40}.get(kind, 0)
        top_a = {"primary": 170, "danger": 120}.get(kind, 80)
        ga = int((base_a + (top_a - base_a) * t) // 10 * 10)
        if ga > 0:
            col = {"primary": T.ACCENT_RGB, "danger": (224, 71, 91)}.get(kind, (140, 190, 240)) + (ga,)
            blit(img, glow_sprite(w, h, col), x - 12, y - 12)
        lift = -int(round(t * 2)) + (1 if pressed else 0)
        blit(img, button_anim(label, w, h, kind, int(round(t * 8)), pressed, ic, size), x, y + lift)
        self.hot.append((x, y, w, h, id))

    # ------------------------------------------------------------ подсказки при наведении
    def tip_message(self):
        """Текст подсказки для элемента под мышью (после короткой паузы). Показывает его отдельное окно в App."""
        if not self.hover or time.perf_counter() - self.hover_since < 0.45:
            return ""
        return tip(self.hover, self.data["lang"])

    # ------------------------------------------------------------ левая панель
    def _side(self, img, d, w, h):
        x = SIDE + 22
        blit(img, glow_sprite(52, 52, T.ACCENT_RGB + (70,), 8, 8), x - 8, TOP + 18 - 8)
        blit(img, bus_front(52), x, TOP + 18)
        tx = x + 66
        text(d, (tx, TOP + 32), "BUSVOICE", font(22, True), T.TEXT, "lm")
        f2 = font(13, True)
        text(d, (tx, TOP + 54), "PROJECT", f2, T.ACCENT, "lm", False)
        text(d, (tx + d.textlength("PROJECT", font=f2) + 9, TOP + 54), "v" + VERSION, f2, "#cfe3f7", "lm", False)
        text(d, (x, TOP + 86), self.tr("sub1"), font(14), "#d3e3f5", "lm")
        f4 = font(14)
        pre = self.tr("sub2") + " "
        text(d, (x, TOP + 107), pre, f4, "#d3e3f5", "lm")
        text(d, (x + d.textlength(pre, font=f4), TOP + 107), "OPENOMSI", font(16, True), T.ACCENT_HOVER, "lm")
        # низ панели: поддержка, над ней блок связи
        dy = h - SIDE - 12 - 62
        sy = dy - 12 - SOC_H
        # главное меню (кнопки подстраиваются под высоту окна)
        top = TOP + 8 + 120 + 12
        bottom = sy - 62
        n, gap = len(TAB_KEYS) + 1, 6
        bh = int(max(34, min(48, (bottom - top - gap * (n - 1)) / n)))
        for i, key in enumerate(TAB_KEYS):
            if key in DEV_TABS:
                bx0, by0 = SIDE + 12, top + i * (bh + gap)
                self._btn(img, "dev:" + key, bx0, by0, SB_W - 24, bh, self.tr("tab_" + key) + " " * 11, "off", TAB_ICONS[key], 15)
                tg = self.tr("th_dev")
                d.rounded_rectangle((bx0 + SB_W - 24 - 82, by0 + bh // 2 - 9, bx0 + SB_W - 24 - 8, by0 + bh // 2 + 9), radius=9,
                                    fill=(255, 190, 80, 46), outline=(255, 190, 80, 150))
                text(d, (bx0 + SB_W - 24 - 45, by0 + bh // 2 + 1), tg, font(10, True), (255, 205, 120), "mm", False)
                continue
            self._btn(img, "nav:" + key, SIDE + 12, top + i * (bh + gap), SB_W - 24, bh, self.tr("tab_" + key),
                      "primary" if self.page == key else "nav", TAB_ICONS[key], 15)
        self._btn(img, "theme:open", SIDE + 12, top + len(TAB_KEYS) * (bh + gap), SB_W - 24, bh, self.tr("tab_theme"),
                  "primary" if self.popup == "theme" else "nav", "palette", 15)
        # блок связи: подпись с запасом над кнопками
        text(d, (x, sy - 50), self.tr("author") + " " + AUTHOR, font(15, True), T.TEXT, "lm")
        text(d, (x, sy - 25), self.tr("contact"), font(16, True), T.ACCENT_HOVER, "lm", False)
        bw2 = (SB_W - 24 - 8) // 2
        for i, (name, kind) in enumerate(SOCIAL):
            bx, by, bw = SIDE + 12 + (i % 2) * (bw2 + 8), sy + (i // 2) * 46, bw2
            self._btn(img, "link:" + name, bx, by, bw, 40, name, "ghost", "badge:" + kind, 13)
        bx, by, bw, bh = SIDE + 12, dy, SB_W - 24, 62
        t, pressed = self._t("support"), self._pressed("support")
        blit(img, glow_sprite(bw, bh, (255, 110, 160, int((50 + 90 * t) // 10 * 10)), 14, 10), bx - 14, by - 14)
        blit(img, donate_sprite(bw, bh, int(round(t * 8)), pressed, self.tr("support1"), self.tr("support2")), bx, by - int(round(t * 2)) + (1 if pressed else 0))
        self.hot.append((bx, by, bw, bh, "support"))

    # ------------------------------------------------------------ верхняя панель
    def _top(self, img, d, w):
        x1 = w - SIDE
        title = self.tr({"langs": "nav_langs", "guide": "nav_guide", "update": "nav_update"}.get(self.page, "tab_" + self.page))
        text(d, (CX0 + 26, TOP + 32), title, font(23, True), T.TEXT, "lm")
        self._clock(d, x1 - 22 - CLOCK_W, TOP, CLOCK_W)
        rw = sum(b[2] for b in RIGHT) + 8 * (len(RIGHT) - 1)
        x = x1 - 22 - CLOCK_W - 28 - rw
        for key, label, bw in RIGHT:
            ic = "flag:" + self.data["lang"] if key == "langs" else RIGHT_ICONS.get(key)
            if key == "guide":                              # «Гайд» пока недоступен
                self._btn(img, "dev:guide", x, TOP + 10, bw, 44, self.tr(label), "off", ic, 14)
                x += bw + 8
                continue
            self._btn(img, "nav:" + key, x, TOP + 10, bw, 44, self.tr(label), "primary" if self.page == key else "ghost", ic, 14)
            if key == "update" and self.upd["state"] in ("avail", "downloading"):          # красная точка: есть обновление
                cx, cy = x + bw - 6, TOP + 14
                d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=(255, 255, 255, 235))
                d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(235, 48, 64, 255))
                text(d, (cx, cy + 1), "!", font(12, True), (255, 255, 255), "mm", False)
            x += bw + 8

    def _clock(self, d, x, y, w):
        """Часы с секундами (цифры в ячейках одинаковой ширины — не дёргаются) и под ними «День недели, число месяц год»."""
        t = time.localtime()
        f = font(26, True)
        cell = max(f.getlength(c) for c in "0123456789") + 2
        col = f.getlength(":") + 2
        cx = x + (w - (6 * cell + 2 * col)) / 2
        cy = y + 22
        for ch in "%02d:%02d:%02d" % (t.tm_hour, t.tm_min, t.tm_sec):
            if ch == ":":
                text(d, (cx + col / 2, cy - 1), ":", f, T.HOVER_RGB + (255 if t.tm_sec % 2 == 0 else 120,), "mm", False)
                cx += col
            else:
                text(d, (cx + cell / 2, cy), ch, f, (255, 255, 255, 255), "mm", False)
                cx += cell
        lang = self.data["lang"]
        days = WEEKDAYS.get(lang, WEEKDAYS["ru"])
        months = MONTHS.get(lang, MONTHS["ru"])
        date = "%s, %02d %s %d" % (days[t.tm_wday], t.tm_mday, months[t.tm_mon - 1], t.tm_year)
        fd = font(14, True)
        while fd.size > 11 and fd.getlength(date) > w - 6:
            fd = font(fd.size - 1, True)
        text(d, (x + w / 2, y + 49), date, fd, "#e6f0fb", "mm", False)

    # ------------------------------------------------------------ нижняя панель
    def _bottom(self, img, d, w, h):
        y = h - 62
        x = CX0 + 26
        k = self.status_kind
        if k:
            blit(img, status_icon(k == "ok", 26), x - 4, y + 10)
            x += 32
        col = {"ok": (150, 244, 186), "err": (255, 160, 170)}.get(k, (255, 255, 255))
        msg = self.status or self.tr("ready")
        f = font(16, True)
        text(d, (x, y + 23), fit(msg, f, w - SIDE - 40 - x), f, col, "lm", True)

    # ------------------------------------------------------------ Пульт: работает по выбранному маршруту
    def _home(self, img, d, w, h):
        stops = [r[0] for r in self.rows]
        n = len(stops)
        self.i = max(0, min(self.i, n - 1)) if n else 0
        cx = (CX0 + w - SIDE) // 2
        cy = (84 + h - BOT - 130) // 2
        info = " · ".join(x for x in (self.map_cur, self.route_cur) if x)
        if info:
            text(d, (cx, cy - 163), fit(info, font(15), 560), font(15), "#b8cbe2", "mm", False)
        text(d, (cx, cy - 138), self.tr("now"), font(14, True), "#b8cbe2", "mm", False)
        cur = stops[self.i] if n else "\u2014"
        f = font(46, True)
        while f.size > 24 and f.getlength(cur) > 560:
            f = font(f.size - 2, True)
        text(d, (cx, cy - 92), cur, f, T.TEXT, "mm")
        text(d, (cx, cy - 22), self.tr("next"), font(14, True), "#b8cbe2", "mm", False)
        nxt = stops[self.i + 1] if self.i + 1 < n else "\u2014"
        text(d, (cx, cy + 14), fit(nxt, font(28, True), 560), font(28, True), T.ACCENT_HOVER, "mm")
        if n:
            text(d, (cx, cy + 56), "%d / %d" % (self.i + 1, n), font(15), "#b8cbe2", "mm", False)
        else:
            text(d, (cx, cy + 56), self.tr("home_empty"), font(15), (255, 190, 120), "mm", False)
        bw = min(520, w - CX0 - 200)
        img.alpha_composite(bar_sprite(bw, 12, int((self.i + 1) * 100 / n) if n else 0), (cx - bw // 2, cy + 82))
        y1, y2 = cy + 118, cy + 176
        self._btn(img, "prev", cx - 206, y1, 190, 46, self.tr("btn_prev"), "ghost", "prev", 16)
        self._btn(img, "next", cx + 16, y1, 190, 46, self.tr("btn_next"), "primary", "next", 16)
        self._btn(img, "reset", cx - 206, y2, 190, 46, self.tr("btn_reset"), "ghost", "reset", 16)
        self._btn(img, "stop", cx + 16, y2, 190, 46, self.tr("btn_stop"), "danger", "stop", 16)

    # ------------------------------------------------------------ «Настройки» (прокручиваются колёсиком)
    def _settings(self, img, d, w, h):
        vx0, vy0 = CX0 + 16, 84 + 10
        vw, vh = w - SIDE - CX0 - 32, h - BOT - 84 - 20
        lay = Image.new("RGBA", (vw, 3000), (0, 0, 0, 0))
        ld = BlendDraw(lay)
        saved, self.hot = self.hot, []
        self.sliders = {}
        end = self._settings_content(lay, ld, vw, vx0)
        inner, self.hot = self.hot, saved
        maxs = max(0, end + 20 - vh)
        self.set_scroll = max(0, min(self.set_scroll, maxs))
        img.alpha_composite(lay.crop((0, self.set_scroll, vw, self.set_scroll + vh)), (vx0, vy0))
        for (x, y, ww, hh, id) in inner:                     # зоны нажатия переносим с учётом прокрутки и обрезаем по окну
            y0, y1 = max(0, y - self.set_scroll), min(vh, y - self.set_scroll + hh)
            if y1 - y0 > 6:
                self.hot.append((vx0 + x, vy0 + y0, ww, y1 - y0, id))
        self._sb = None
        if maxs > 0:
            th = max(36, int(vh * vh / (vh + maxs)))
            ty = vy0 + int((vh - th) * self.set_scroll / maxs)
            x = vx0 + vw - 10
            ImageDraw.Draw(img).rounded_rectangle((x, vy0 + 4, x + 4, vy0 + vh - 4), radius=2, fill=(255, 255, 255, 40))
            ImageDraw.Draw(img).rounded_rectangle((x, ty, x + 4, ty + th), radius=2, fill=T.ACCENT_RGB + (230,))
            self.hot.append((x - 8, vy0, 22, vh, "scrollbar"))
            self._sb = (vy0, vh, th, maxs)

    def _settings_content(self, lay, ld, vw, vx0):
        x0, cw = 26, vw - 64
        f16, f14 = font(16), font(14)
        st = {"y": 12}
        d_ = self.data

        def title(txt):
            y = st["y"]
            text(ld, (x0, y + 14), txt, font(20, True), T.TEXT, "lm")
            ld.rounded_rectangle((x0, y + 36, x0 + cw, y + 38), radius=1, fill=T.ACCENT_RGB + (130,))
            st["y"] += 56

        def toggle(id, label, on, enabled=True, tag=None):
            y = st["y"]
            lines = wrap(label, f16, cw - 80 - (130 if tag else 0))
            rh = max(36, len(lines) * 22 + 12)
            sp = toggle_sprite(bool(on), self.hover == id and enabled)
            if not enabled:
                sp = sp.copy()
                sp.putalpha(sp.getchannel("A").point(lambda v: int(v * 0.45)))
            blit(lay, sp, x0, y + (rh - 30) // 2)
            col = "#eef4fb" if enabled else "#9fb2c9"
            mx = 0
            for i, ln in enumerate(lines):
                text(ld, (x0 + 68, y + rh / 2 + (i - (len(lines) - 1) / 2) * 22), ln, f16, col, "lm", False)
                mx = max(mx, int(f16.getlength(ln)))
            if tag:
                text(ld, (x0 + 68 + mx + 14, y + rh / 2 + ((len(lines) - 1) / 2) * 22), "(" + tag + ")", font(14, True), "#f0c46a", "lm", False)
            if enabled:
                self.hot.append((x0, y, 68 + mx, rh, id))
            st["y"] += rh + 6

        def slider(id, label, key, vmin, vmax, step, fmt):
            y = st["y"]
            text(ld, (x0, y + 14), label, f16, "#eef4fb", "lm", False)
            sx, sw = x0 + 290, max(160, min(520, cw - 290 - 100))
            val = d_.get(key, vmin)
            frac = (val - vmin) / float(vmax - vmin)
            blit(lay, slider_sprite(sw, int(frac * 100), self.hover == id or self.press == id), sx, y)
            text(ld, (sx + sw + 18, y + 14), fmt(val), font(17, True), T.TEXT, "lm", False)
            self.sliders[id] = (vx0 + sx, sw, vmin, vmax, step, key)
            self.hot.append((sx - 6, y - 4, sw + 12, 36, id))
            st["y"] += 46

        def file_row(own_id, test_id, key):
            y = st["y"]
            self._btn(lay, own_id, x0 + 68, y, 150, 38, self.tr("own_file"), "ghost", None, 14)
            self._btn(lay, test_id, x0 + 68 + 160, y, 130, 38, self.tr("check"), "ghost", None, 14)
            fn = d_.get(key, "")
            if fn:
                text(ld, (x0 + 68 + 304, y + 19), fit(fn.replace("\\", "/").split("/")[-1], f14, cw - 68 - 320), f14, "#aebfd4", "lm", False)
            st["y"] += 48

        # ---- Звук
        title(self.tr("s_sound"))
        slider("slider:vol", self.tr("volume"), "volume", 0, 100, 1, lambda v: "%d%%" % v)
        slider("slider:pause", self.tr("pause"), "pause", 0.0, 3.0, 0.1, lambda v: ("%.1f %s" % (v, self.tr("sec"))))
        st["y"] += 10
        # ---- Поведение
        title(self.tr("s_behavior"))
        toggle("set:play_next", self.tr("b_next"), d_["play_next"])
        file_row("set:own_next", "set:test_next", "file_next")
        toggle("set:play_prev", self.tr("b_prev"), d_["play_prev"])
        toggle("set:play_terminus", self.tr("b_term"), d_["play_terminus"])
        file_row("set:own_term", "set:test_term", "file_terminus")
        toggle("set:play_signal", self.tr("b_signal"), d_["play_signal"])
        toggle("set:interrupt", self.tr("b_interrupt"), d_["interrupt"])
        toggle("set:topmost", self.tr("b_topmost"), d_["topmost"])
        toggle("set:speak_missing", self.tr("b_speak"), d_["speak_missing"])
        toggle("set:mini_panel", self.tr("b_mini"), d_["mini_panel"])
        st["y"] += 10
        # ---- Интерфейс
        title(self.tr("s_interface"))
        toggle("set:notify_sounds", self.tr("tog_notify"), d_["notify_sounds"])
        y = st["y"]
        text(ld, (x0, y + 20), self.tr("tog_anim"), f16, "#eef4fb", "lm", False)
        lvl = min(1, int(d_.get("bg_anim", 1)))
        for i, key in enumerate(("an_off", "an_light")):
            self._btn(lay, "anim:%d" % i, x0 + 290 + i * 118, y, 110, 40, self.tr(key), "primary" if lvl == i else "ghost", None, 14)
        st["y"] += 54
        for ln in wrap(self.tr("an_hint"), f14, cw - 10):
            text(ld, (x0, st["y"] + 9), ln, f14, "#aebfd4", "lm", False)
            st["y"] += 20
        st["y"] += 14
        # ---- Голос озвучки
        title(self.tr("s_voice"))
        y = st["y"]
        text(ld, (x0, y + 20), self.tr("v_lang"), f16, "#eef4fb", "lm", False)
        lang = d_.get("tts_lang", "ru")
        for i, (code, lab) in enumerate((("ru", "RUS"), ("uk", "UK"), ("en", "ENG"))):
            self._btn(lay, "tts:" + code, x0 + 290 + i * 100, y, 92, 40, lab, "primary" if lang == code else "ghost", None, 14)
        st["y"] += 54
        y = st["y"]
        text(ld, (x0, y + 20), self.tr("v_voice"), f16, "#eef4fb", "lm", False)
        code = d_["tts_voice"].get(lang) or VOICES[lang][0][0]
        self._dd(lay, ld, "voice:dd", x0 + 290, y, 320, 40, voice_label(lang, code))
        self._btn(lay, "voice:test", x0 + 290 + 336, y, 180, 40, self.tr("v_test"), "ghost", None, 14)
        st["y"] += 54
        y = st["y"]
        self._btn(lay, "voice:install", x0 + 290, y, 200, 40, self.tr("v_install"), "primary" if self.edge_state != "ready" else "ghost", None, 14)
        stt = {"ready": ("v_ready", "#8fe3a8"), "missing": ("v_missing", "#f0d98a"), "installing": ("v_installing", "#f0d98a"),
               "error": ("v_error", "#ff9aa6")}[self.edge_state]
        text(ld, (x0 + 290 + 214, y + 20), fit(self.tr(stt[0]), f14, cw - 290 - 224), f14, stt[1], "lm", False)
        st["y"] += 54
        for ln in wrap(self.tr("v_hint"), f14, cw - 10):
            text(ld, (x0, st["y"] + 9), ln, f14, "#aebfd4", "lm", False)
            st["y"] += 20
        st["y"] += 24
        # ---- Горячие клавиши
        title(self.tr("s_hotkeys"))
        for a in S.HOTKEY_ORDER:
            y = st["y"]
            text(ld, (x0, y + 19), fit(self.tr("hk_" + a), f16, 280), f16, "#eef4fb", "lm", False)
            bx, bw = x0 + 290, max(150, min(260, cw - 290 - 200))
            rec = self.recording == a
            blit(lay, rrect(bw, 38, 12, T.ACCENT_RGB + (50,) if rec else (255, 255, 255, 22), T.ACCENT_RGB + (230,) if rec else (170, 200, 235, 90), False, "v"), bx, y)
            txt = self.tr("hk_press") if rec else (self.hk_edit.get(a) or "\u2014")
            text(ld, (bx + 16, y + 19), txt, font(16, True) if not rec else f16, T.HOVER_RGB + (255,) if not rec else "#ffffff", "lm", False)
            self._btn(lay, "hk:rec:" + a, bx + bw + 10, y, 132, 38, self.tr("hk_record"), "ghost", "rec", 13)
            self._btn(lay, "hk:clr:" + a, bx + bw + 150, y, 40, 38, "\u00d7", "ghost", None, 16)
            st["y"] += 46
        st["y"] += 8
        self._btn(lay, "hk:rehook", x0, st["y"], 270, 40, self.tr("hk_rehook"), "ghost", "reset", 14)
        st["y"] += 48
        for ln in wrap(self.tr("hk_hint"), f14, cw - 10):
            text(ld, (x0, st["y"] + 9), ln, f14, "#aebfd4", "lm", False)
            st["y"] += 20
        st["y"] += 14
        self._btn(lay, "hk:apply", x0, st["y"], 250, 46, self.tr("hk_apply"), "primary", None, 15)
        self._btn(lay, "hk:reset", x0 + 266, st["y"], 150, 46, self.tr("hk_reset"), "ghost", None, 15)
        st["y"] += 70
        return st["y"] + 20

    def _langs(self, img, d, w, h):
        cx = (CX0 + w - SIDE) // 2
        cy = (84 + h - BOT - 90) // 2
        text(d, (cx, cy - 150), self.tr("langs_title"), font(32, True), T.TEXT, "mm")
        text(d, (cx, cy - 106), self.tr("langs_hint"), font(16), "#b8cbe2", "mm", False)
        y = cy - 70
        for code, name in LANGS:
            self._btn(img, "lang:" + code, cx - 190, y, 380, 62, name,
                      "primary" if self.data["lang"] == code else "ghost", "flag:" + code, 17)
            y += 78

    def _guide(self, img, d, w, h):
        cx = (CX0 + w - SIDE) // 2
        cy = (84 + h - BOT - 90) // 2
        text(d, (cx, cy - 90), APP_NAME, font(34, True), T.TEXT, "mm")
        text(d, (cx, cy - 44), "%s %s  ·  %s %s" % (self.tr("version"), VERSION, self.tr("author"), AUTHOR),
             font(16), "#b8cbe2", "mm", False)
        text(d, (cx, cy + 6), self.tr("contact"), font(16, True), T.ACCENT_HOVER, "mm", False)
        rows = [SOCIAL[:3], SOCIAL[3:]]
        for r, row in enumerate(rows):
            x = cx - (len(row) * 160 + (len(row) - 1) * 12) // 2
            for name, kind in row:
                self._btn(img, "link:" + name, x, cy + 30 + r * 56, 160, 46, name, "ghost", "badge:" + kind, 14)
                x += 172

    # ------------------------------------------------------------ Музыка
    def _music(self, img, d, w, h):
        vm = self.mu_provider() if self.mu_provider else None
        if not vm:
            return self._stub(img, d, w, h)
        if vm["view_key"] != self.mu_key:
            self.mu_key, self.mu_scroll = vm["view_key"], 0
        pb = h - BOT
        px0, px1 = CX0 + 28, w - SIDE - 28
        y = 84 + 20
        text(d, (px0, y + 10), self.tr("mu_title"), font(26, True), T.TEXT, "lm")
        # строка состояния справа от заголовка
        msg, col = "", "#b8cbe2"
        if vm["prep"]:
            fr = vm["prep"]["frac"]
            msg = (self.tr("mu_prep") % (vm["prep"]["msg"], int(fr * 100))) if fr is not None else (self.tr("mu_prep2") % vm["prep"]["msg"])
            col = (255, 214, 120)
        elif vm["err"]:
            msg, col = self.tr("mu_err") % vm["err"], (255, 160, 170)
        elif vm["now"]["duck"]:
            msg, col = self.tr("mu_ducked"), (255, 214, 120)
        if msg:
            text(d, (px1, y + 10), fit(msg, font(14), px1 - px0 - 220), font(14), col, "rm", False)
        top = y + 48
        # --- левая колонка: источники
        tw = 232
        tabs = (("local", "mu_local"), ("radio", "mu_radio"), ("links", "mu_links"), ("yandex", "mu_yandex"), ("vk", "mu_vk"), ("spotify", "mu_spotify"))
        for i, (key, lab) in enumerate(tabs):
            ty = top + i * 52
            if key in ("yandex", "vk", "spotify"):
                self._btn(img, "mu:dev:" + key, px0, ty, tw, 44, self.tr(lab) + " " * 7, "off", None, 15)
                d.rounded_rectangle((px0 + tw - 62, ty + 13, px0 + tw - 8, ty + 31), radius=9, fill=(255, 190, 80, 46), outline=(255, 190, 80, 150))
                text(d, (px0 + tw - 35, ty + 23), self.tr("mu_soon"), font(10, True), (255, 205, 120), "mm", False)
            else:
                self._btn(img, "mu:tab:" + key, px0, ty, tw, 44, self.tr(lab), "primary" if vm["tab"] == key else "ghost", None, 15)
        # --- правая часть
        rx = px0 + tw + 18
        rw = px1 - rx
        ph = 150
        py = pb - ph - 6
        bx = rx
        if vm["can_back"]:
            self._btn(img, "mu:back", bx, top, 120, 40, self.tr("mu_back"), "ghost", None, 14)
            text(d, (bx + 134, top + 20), fit(vm["title"], font(17, True), rw - 150 - 300), font(17, True), T.TEXT, "lm", False)
        bx2 = px1
        for id, lab in reversed(vm["toolbar"]):
            bw_ = int(font(14, True).getlength(self.tr(lab))) + 40
            bx2 -= bw_
            self._btn(img, id, bx2, top, bw_, 40, self.tr(lab), "primary", None, 14)
            bx2 -= 8
        ly, lh = top + 50, py - (top + 50) - 10
        blit(img, rrect(rw, lh, 14, (8, 16, 30, 120), (80, 110, 150, 90), False, "v"), rx, ly)
        rows = vm["rows"]
        rowh = 48
        vis = max(1, (lh - 8) // rowh)
        mx = max(0, len(rows) - vis)
        self.mu_scroll = max(0, min(self.mu_scroll, mx))
        self.mu_box = (rx, ly, rw, lh)
        f1, f2, f3 = font(15, True), font(12), font(12, True)
        if not rows:
            hint = {"local": "mu_empty_local", "radio": "mu_empty_radio", "links": "mu_empty_links"}[vm["tab"]] if not vm["can_back"] else "mu_empty_list"
            for k, ln in enumerate(wrap(self.tr(hint), font(15), rw - 60)):
                text(d, (rx + rw // 2, ly + lh // 2 - 12 + k * 22), ln, font(15), "#9fb4cd", "mm", False)
        for k in range(vis):
            i = self.mu_scroll + k
            if i >= len(rows):
                break
            r = rows[i]
            ry = ly + 4 + k * rowh
            rid = "mu:row:%d" % i
            t = self._t(rid)
            playing = r.get("id") is not None and r.get("id") == vm["playing_id"]
            if playing:
                d.rounded_rectangle((rx + 4, ry, rx + rw - 14, ry + rowh - 3), radius=10, fill=T.ACCENT_RGB + (70,), outline=T.HOVER_RGB + (170,))
            elif t > 0.02:
                d.rounded_rectangle((rx + 4, ry, rx + rw - 14, ry + rowh - 3), radius=10, fill=(255, 255, 255, int(30 * t)))
            cy = ry + (rowh - 3) / 2
            # значок: треугольник «играет» / папка-стрелка / нота
            if playing and vm["now"]["state"] in ("playing", "loading"):
                d.polygon([(rx + 18, cy - 7), (rx + 18, cy + 7), (rx + 30, cy)], fill=T.HOVER_RGB + (255,))
            elif r["t"] == "group":
                d.polygon([(rx + 20, cy - 7), (rx + 20, cy + 7), (rx + 30, cy)], fill=(150, 175, 205, 255))
            else:
                d.ellipse((rx + 17, cy - 3, rx + 27, cy + 7), fill=(150, 175, 205, 255))
                d.rounded_rectangle((rx + 25, cy - 9, rx + 27, cy + 3), radius=1, fill=(150, 175, 205, 255))
            acts = []
            if r.get("can_del"):
                acts.append(("mu:del:%d" % i, "mu_remove"))
            if r.get("can_ren"):
                acts.append(("mu:ren:%d" % i, "mu_rename"))
            ax = rx + rw - 22
            for aid, lab in acts:
                aw = int(f3.getlength(self.tr(lab))) + 22
                ax -= aw
                ta = self._t(aid)
                d.rounded_rectangle((ax, cy - 12, ax + aw, cy + 12), radius=12, fill=(255, 255, 255, int(26 + 60 * ta)), outline=(255, 255, 255, int(50 + 90 * ta)))
                text(d, (ax + aw / 2, cy), self.tr(lab), f3, (235, 242, 250), "mm", False)
                self.hot.append((ax, int(cy - 12), aw, 24, aid))
                ax -= 8
            tx = rx + 42
            maxw = max(80, ax - tx - 10)
            text(d, (tx, cy - 9), fit(r["title"], f1, maxw), f1, T.TEXT, "lm", False)
            text(d, (tx, cy + 11), fit(r["sub"] or "", f2, maxw), f2, "#9fb4cd", "lm", False)
        # строки кликабельны целиком, кнопки справа — поверх (добавлены позже и потому приоритетнее)
        row_hot = [(rx + 2, ly + 4 + k * rowh, rw - 8, rowh - 2, "mu:row:%d" % (self.mu_scroll + k)) for k in range(vis) if self.mu_scroll + k < len(rows)]
        n_act = sum(1 for e in self.hot if e[4].startswith(("mu:ren:", "mu:del:")))
        self.hot[len(self.hot) - n_act:len(self.hot) - n_act] = row_hot
        if mx > 0:
            sx = rx + rw - 9
            d.rounded_rectangle((sx, ly + 6, sx + 3, ly + lh - 6), radius=2, fill=(255, 255, 255, 40))
            th = max(24, int((lh - 12) * vis / len(rows)))
            tp = ly + 6 + int((lh - 12 - th) * self.mu_scroll / mx)
            d.rounded_rectangle((sx, tp, sx + 3, tp + th), radius=2, fill=T.ACCENT_RGB + (220,))
        # --- плеер
        panel(img, (rx, py, rw, ph), 18, 0.55, (255, 255, 255, 40))
        now = vm["now"]
        text(d, (rx + 20, py + 24), fit(now["title"], font(17, True), rw - 40), font(17, True), T.TEXT, "lm", False)
        if now["live"]:
            st = self.tr("mu_live") if now["state"] != "loading" else self.tr("mu_tuning")
        else:
            st = {"loading": self.tr("mu_loading"), "paused": self.tr("mu_paused"), "error": ""}.get(now["state"], "")
        text(d, (rx + 20, py + 42), st, font(13), "#9fb4cd", "lm", False)
        by_ = py + 58
        bx3 = rx + 20
        playing_now = now["state"] in ("playing", "loading")
        for id, lab, kind, ww in (("mu:shuffle", "mu_b_shuffle", "primary" if vm["shuffle"] else "ghost", 128),
                                  ("mu:prev", "mu_b_prev", "ghost", 92),
                                  ("mu:play", "mu_b_pause" if playing_now else "mu_b_play", "primary", 120),
                                  ("mu:next", "mu_b_next", "ghost", 92),
                                  ("mu:repeat", {"off": "mu_b_rep_off", "all": "mu_b_rep_all", "one": "mu_b_rep_one"}[vm["repeat"]], "primary" if vm["repeat"] != "off" else "ghost", 150)):
            self._btn(img, id, bx3, by_, ww, 42, self.tr(lab), kind, None, 14)
            bx3 += ww + 8
        # ряд 2: перемотка и громкость
        r2 = py + ph - 42
        vw = 120
        vx0 = rx + rw - 20 - vw
        sx0 = rx + 20 + 92
        sw = max(120, vx0 - 165 - sx0)
        seek_on = not now["live"] and now["has"] and now["dur"] > 0
        if self.press != "mu:seek":
            self.data["m_seek"] = int(min(1000, 1000 * now["pos"] / now["dur"])) if seek_on else 0
        pct = int(self.data.get("m_seek", 0) / 10)
        text(d, (rx + 20, r2 + 14), mlib_fmt(now["pos"]) if now["has"] else "", font(13), "#b8cbe2", "lm", False)
        blit(img, slider_sprite(sw, pct, self.hover == "mu:seek" or self.press == "mu:seek"), sx0, r2)
        text(d, (sx0 + sw + 12, r2 + 14), mlib_fmt(now["dur"]) if seek_on else ("" if now["live"] else ""), font(13), "#b8cbe2", "lm", False)
        if seek_on:
            self.sliders["mu:seek"] = (sx0, sw, 0, 1000, 1, "m_seek")
            self.hot.append((sx0 - 6, r2 - 4, sw + 12, 36, "mu:seek"))
        text(d, (vx0 - 10, r2 + 14), self.tr("mu_vol"), font(13), "#b8cbe2", "rm", False)
        blit(img, slider_sprite(vw, int(self.data.get("m_volume", 80)), self.hover == "mu:vol" or self.press == "mu:vol"), vx0, r2)
        self.sliders["mu:vol"] = (vx0, vw, 0, 100, 1, "m_volume")
        self.hot.append((vx0 - 6, r2 - 4, vw + 12, 36, "mu:vol"))

    # ------------------------------------------------------------ Обновления
    def _update(self, img, d, w, h):
        u = self.upd
        x0, wd = CX0 + 30, w - SIDE - CX0 - 60
        y = 84 + 26
        f16, f15 = font(16), font(15)
        done = u.get("done")
        if done:
            lines = []
            for n in done.get("notes") or [self.tr("upd_no_notes")]:
                lines += wrap(n, f15, wd - 60)
            room = max(3, (h - BOT - y - 200) // 22)
            if len(lines) > room:
                lines = lines[:room - 1] + ["\u2026"]
            ph = 128 + len(lines) * 22 + 20
            panel(img, (x0, y, wd, ph), 22, 0.55, (120, 235, 170, 190))
            blit(img, status_icon(True, 44), x0 + 22, y + 20)
            text(d, (x0 + 78, y + 42), self.tr("upd_done"), font(24, True), (150, 244, 186), "lm")
            text(d, (x0 + 24, y + 86), "%s %s" % (self.tr("version"), done.get("version", VERSION)), font(18, True), T.TEXT, "lm", False)
            text(d, (x0 + 24, y + 116), self.tr("upd_whats_new"), font(16, True), T.ACCENT_HOVER, "lm", False)
            yy = y + 142
            for ln in lines:
                text(d, (x0 + 24, yy), ln, f15, "#e4edf8", "lm", False)
                yy += 22
            self._btn(img, "upd:dismiss", x0, y + ph + 16, 150, 44, "OK", "primary", None, 15)
            return
        text(d, (x0, y + 4), self.tr("upd_title"), font(26, True), T.TEXT, "lm")
        text(d, (x0, y + 42), "%s: %s" % (self.tr("upd_current"), VERSION), f16, "#b8cbe2", "lm", False)
        st = u["state"]
        msg, col = {
            "idle": ("", "#b8cbe2"),
            "checking": (self.tr("upd_checking"), "#b8cbe2"),
            "none": (self.tr("upd_latest"), (150, 244, 186)),
            "avail": ((self.tr("upd_avail") % (u["info"] or {}).get("version", "")), (255, 214, 120)),
            "downloading": (self.tr("upd_downloading") % int(u["progress"] * 100), (255, 214, 120)),
            "error": (self.tr("upd_error") % (u["error"] or "?"), (255, 160, 170)),
        }.get(st, ("", "#b8cbe2"))
        y += 76
        for ln in wrap(msg, font(17, True), wd):
            text(d, (x0, y + 10), ln, font(17, True), col, "lm", False)
            y += 26
        y += 10
        busy = st in ("checking", "downloading")
        self._btn(img, "upd:check", x0, y, 230, 46, self.tr("upd_check"), "off" if busy else "ghost", None, 15)
        self._btn(img, "upd:install", x0 + 246, y, 230, 46, self.tr("upd_install"), "primary" if st == "avail" else "off", None, 15)
        y += 62
        if st == "downloading":
            blit(img, bar_sprite(wd, 16, int(u["progress"] * 100)), x0, y)
            y += 34
        info = u.get("info")
        if st in ("avail", "downloading") and info:
            text(d, (x0, y + 10), "%s %s \u2014 %s" % (self.tr("version"), info.get("version", ""), self.tr("upd_whats_new")), font(17, True), T.ACCENT_HOVER, "lm", False)
            y += 36
            room = max(2, (h - BOT - y - 30) // 22)
            lines = []
            for n in info.get("notes") or [self.tr("upd_no_notes")]:
                lines += wrap(n, f15, wd - 20)
            if len(lines) > room:
                lines = lines[:room - 1] + ["\u2026"]
            for ln in lines:
                text(d, (x0 + 6, y + 10), ln, f15, "#e4edf8", "lm", False)
                y += 22

    # ------------------------------------------------------------ Оформление: сезонное / стандартное / праздничное
    def _theme_popup(self, img, d, w, h):
        self.hot.append((0, 0, w, h, "popup:close"))
        pw, rh, gap = 372, 54, 8
        ph = 74 + 3 * rh + 2 * gap + 14 + 46 + 16
        px = SIDE + SB_W + 6
        py = max(TOP, min(h - BOT - ph - 8, TOP + 150))
        blit(img, Image.new("RGBA", (w, h), (0, 6, 16, 90)), 0, 0)
        panel(img, (px, py, pw, ph), 24, 0.98, T.ACCENT_RGB + (200,))
        text(d, (px + 22, py + 28), self.tr("tab_theme"), font(19, True), (255, 255, 255), "lm")
        text(d, (px + 22, py + 52), self.tr("thm_hint"), font(13), T.ACCENT_HOVER, "lm", False)
        self.hot.append((px, py, pw, ph, "popup:panel"))
        mode = self.data.get("theme_mode", "season")
        y = py + 74
        for key, ic in (("season", "badge:season"), ("standard", "badge:standard"), ("holiday", "badge:holiday")):
            on = mode == key
            self._btn(img, "thm:" + key, px + 16, y, pw - 32, rh, self.tr("thm_" + key), "primary" if on else "ghost", ic, 15)
            if on:                                                    # галочка у выбранного пункта
                blit(img, icon("check", 22, (6, 20, 40, 255)), px + pw - 16 - 40, y + (rh - 22) // 2)
            y += rh + gap
        y += 6
        sp = toggle_sprite(bool(self.data.get("theme_readable", True)), self.hover == "thm:readable")
        blit(img, sp, px + 22, y + 8)
        text(d, (px + 22 + 68, y + 23), self.tr("th_readable_short"), font(15), "#eef4fb", "lm", False)
        self.hot.append((px + 16, y, pw - 32, 46, "thm:readable"))

    # ------------------------------------------------------------ Поддержать автора: три способа
    def _donate_popup(self, img, d, w, h):
        self.hot.append((0, 0, w, h, "popup:close"))                      # клик мимо — закрыть
        pw, rh, gap = 372, 58, 10
        ph = 74 + 3 * rh + 2 * gap + 18
        px = SIDE + 12
        py = max(TOP, h - SIDE - 12 - 62 - 12 - ph)
        blit(img, Image.new("RGBA", (w, h), (0, 6, 16, 110)), 0, 0)
        panel(img, (px, py, pw, ph), 24, 0.98, (255, 150, 180, 190))
        text(d, (px + 22, py + 28), self.tr("support1"), font(19, True), (255, 255, 255), "lm")
        text(d, (px + 22, py + 52), self.tr("donate_hint"), font(13), (255, 214, 120), "lm", False)
        self.hot.append((px, py, pw, ph, "popup:panel"))
        y = py + 74
        for id, key, ic, kind in (("don:card", "donate_card", "badge:card", "ghost"),
                                  ("don:donat", "donate_donat", "badge:donate", "ghost"),
                                  ("don:paypal", "donate_paypal", "badge:paypal", "off")):
            self._btn(img, id, px + 16, y, pw - 32, rh, self.tr(key), kind, ic, 15)
            y += rh + gap

    def _stub(self, img, d, w, h):
        cx, cy = (CX0 + w - SIDE) // 2, (84 + h - BOT - 90) // 2
        text(d, (cx, cy - 20), self.tr("t_" + self.page), font(34, True), T.TEXT, "mm")
        text(d, (cx, cy + 28), self.tr("m_" + self.page), font(17), "#b8cbe2", "mm", False)

    # ------------------------------------------------------------ вспомогательное для «Маршрутов» и «Авто»
    def _dd(self, img, d, id, x, y, w, h, label):
        """Выпадающий список: кнопка с названием слева и стрелкой справа."""
        self._btn(img, id, x, y, w, h, "", "ghost")
        f = font(14, True)
        text(d, (x + 14, y + h / 2), fit(label, f, w - 50), f, T.TEXT, "lm", False)
        cy = y + h / 2
        d.polygon([(x + w - 28, cy - 3), (x + w - 17, cy - 3), (x + w - 22.5, cy + 3.5)], fill=(200, 218, 240, 255))

    def _ddl(self, key, name, none_key):
        return "%s: %s" % (self.tr(key), name) if name else self.tr(none_key)

    def _row(self, img, y, specs, x0, maxw, h=42):
        gap = 8
        total = sum(sp[2] for sp in specs) + gap * (len(specs) - 1)
        k = min(1.0, maxw / total)
        x = x0
        for id, key, bw in specs:
            ww = int(bw * k)
            self._btn(img, id, x, y, ww, h, self.tr(key), "ghost", None, 14)
            x += ww + gap
        return x

    # ------------------------------------------------------------ страница «Маршруты»: карта -> маршрут -> остановки
    def _routes(self, img, d, w, h):
        pb = h - BOT
        px0, px1 = CX0 + 26, w - SIDE - 26
        iw = px1 - px0
        lw = int(iw * 0.47)
        rx, rw = px0 + lw + 22, iw - lw - 22
        y0 = 84 + 12
        text(d, (px0, y0 + 9), self.tr("r_list"), font(15, True), T.TEXT, "lm")
        text(d, (rx, y0 + 9), self.tr("r_files"), font(15, True), T.TEXT, "lm")
        y1 = y0 + 26
        ddw = lw - 2 * 46
        self._dd(img, d, "map:dd", px0, y1, ddw, 38, self._ddl("map_lbl", self.map_cur, "r_nomap"))
        self._btn(img, "map:add", px0 + ddw + 8, y1, 38, 38, "+", "ghost", None, 18)
        self._btn(img, "map:del", px0 + ddw + 54, y1, 38, 38, "\u00d7", "ghost", None, 18)
        y2 = y1 + 46
        self._dd(img, d, "route:dd", px0, y2, ddw, 38, self._ddl("route_lbl", self.route_cur, "r_none"))
        self._btn(img, "route:add", px0 + ddw + 8, y2, 38, 38, "+", "ghost", None, 18)
        self._btn(img, "route:del", px0 + ddw + 54, y2, 38, 38, "\u00d7", "ghost", None, 18)
        bottom = pb - 170
        ty = y2 + 48
        self.rects["text"] = (px0, ty, lw, bottom - ty)
        blit(img, rrect(lw, bottom - ty, 12, (0, 0, 0, 0), (120, 160, 200, 110), False, "v"), px0, ty)
        self._table(img, d, rx, y1 + 4, rw, bottom - (y1 + 4))
        self._row(img, pb - 158, [("r:paste", "b_paste", 108), ("r:file", "b_fromfile", 122), ("r:translate", "b_translate", 122),
                                  ("r:hof", "b_hof", 108), ("r:notepad", "b_notepad", 108), ("r:refresh", "b_refresh", 108)], px0, iw)
        xe = self._row(img, pb - 108, [("r:clear", "b_clear", 108), ("r:save", "b_save", 122), ("r:check", "b_check", 122),
                                       ("r:reverse", "b_reverse", 172)], px0, iw - 70)
        found = sum(1 for r in self.rows if r[1] != "none")
        text(d, (xe + 14, pb - 87), "%d/%d" % (found, len(self.rows)), font(16, True), T.ACCENT_HOVER, "lm", False)
        # легенда и подсказки — крупнее и светлее
        fl = font(14)
        x = px0
        for st in ("common", "map", "manual", "none"):
            c = STATUS_COLOR[st]
            d.ellipse((x, pb - 54, x + 11, pb - 43), fill=c + (255,))
            lab = self.tr(STATUS_KEY[st])
            text(d, (x + 17, pb - 48), lab, fl, "#dbe7f5", "lm", False)
            x += 17 + int(fl.getlength(lab)) + 18
        text(d, (x + 8, pb - 48), self.tr("hint1"), fl, "#f0d98a", "lm", False)
        text(d, (px0, pb - 24), fit(self.tr("hint2"), fl, iw), fl, "#f0d98a", "lm", False)

    def _table(self, img, d, x, y, w, h):
        rowh = 30
        hh = 32
        blit(img, rrect(w, hh, 12, (255, 255, 255, 26), None, False), x, y)
        fh = font(14, True)
        text(d, (x + 14, y + hh / 2), "#", fh, "#c3d3e8", "lm", False)
        text(d, (x + 58, y + hh / 2), self.tr("r_col_stop"), fh, "#c3d3e8", "lm", False)
        text(d, (x + int(w * 0.58), y + hh / 2), self.tr("r_col_file"), fh, "#c3d3e8", "lm", False)
        by, bh = y + hh + 6, h - hh - 6
        blit(img, rrect(w, bh, 14, (8, 16, 30, 120), (80, 110, 150, 90), False, "v"), x, by)
        vis = max(1, (bh - 8) // rowh)
        mx = max(0, len(self.rows) - vis)
        self.scroll = max(0, min(self.scroll, mx))
        self.tbl = (x, by, w, bh, vis)
        f = font(14)
        for k in range(vis):
            i = self.scroll + k
            if i >= len(self.rows):
                break
            stop, st, path = self.rows[i]
            ry = by + 4 + k * rowh
            t = self._t("row:%d" % i)
            if i == self.sel:
                d.rounded_rectangle((x + 4, ry, x + w - 12, ry + rowh - 2), radius=8, fill=T.ACCENT_RGB + (70,), outline=T.HOVER_RGB + (170,))
            elif t > 0.02:
                d.rounded_rectangle((x + 4, ry, x + w - 12, ry + rowh - 2), radius=8, fill=(255, 255, 255, int(30 * t)))
            cy = ry + rowh / 2 - 1
            text(d, (x + 14, cy), str(i + 1), f, "#c3d3e8", "lm", False)
            c = STATUS_COLOR[st]
            d.ellipse((x + 40, cy - 4, x + 48, cy + 4), fill=c + (255,))
            text(d, (x + 58, cy), fit(stop, f, int(w * 0.58) - 70), f, T.TEXT, "lm", False)
            fn = path.replace("\\", "/").split("/")[-1] if path else self.tr(STATUS_KEY["none"])
            text(d, (x + int(w * 0.58), cy), fit(fn, f, w - int(w * 0.58) - 24), f, "#c3d3e8" if path else (255, 140, 150), "lm", False)
            self.hot.append((x + 2, ry, w - 8, rowh, "row:%d" % i))
        if mx > 0:                                           # полоса прокрутки
            tx = x + w - 8
            d.rounded_rectangle((tx, by + 6, tx + 3, by + bh - 6), radius=2, fill=(255, 255, 255, 40))
            th = max(24, int((bh - 12) * vis / len(self.rows)))
            top = by + 6 + int((bh - 12 - th) * self.scroll / mx)
            d.rounded_rectangle((tx, top, tx + 3, top + th), radius=2, fill=T.ACCENT_RGB + (220,))

    # ------------------------------------------------------------ страница «Автообъявление»
    def _auto(self, img, d, w, h):
        a = self.auto
        pb = h - BOT
        px0, px1 = CX0 + 28, w - SIDE - 28
        iw = px1 - px0
        lw = int(iw * 0.52)
        rx, rw = px0 + lw + 26, iw - lw - 26
        y = 84 + 20
        text(d, (px0, y + 10), self.tr("a_title"), font(26, True), T.TEXT, "lm")
        y += 44
        f14 = font(14)
        for ln in wrap(self.tr("a_desc"), f14, lw):
            text(d, (px0, y + 9), ln, f14, "#d3e3f5", "lm", False)
            y += 21
        y += 10
        text(d, (px0, y + 9), self.tr("a_on" if a["running"] else "a_off"), font(15, True), T.TEXT, "lm", False)
        y += 28
        lk = a.get("link") or ("waiting" if a.get("telem") else "")
        if a.get("telem") and lk:
            col = {"live": (150, 244, 186), "noduty": (255, 214, 120)}.get(lk, (255, 214, 120))
            for ln in wrap(self.tr("a_link_" + lk), font(14), lw):
                text(d, (px0, y + 9), ln, font(14), col, "lm", False)
                y += 20
        y += 6
        f15 = font(15)
        for ln in wrap(self.tr("a_next") % (a["next"] or "\u2014"), f15, lw):
            text(d, (px0, y + 9), ln, f15, "#d3e3f5", "lm", False)
            y += 22
        y += 6
        rt = (self.tr("a_route_none") if not a["route"] else self.tr("a_route_none").split(":")[0] + ": " + a["route"])
        for ln in wrap(rt, f15, lw):
            text(d, (px0, y + 9), ln, f15, T.ACCENT_HOVER, "lm", False)
            y += 22
        y += 6
        if a.get("link") != "live":
            for ln in wrap(self.tr("a_3d"), f14, lw):
                text(d, (px0, y + 9), ln, f14, "#b8cbe2", "lm", False)
                y += 21
        # переключатель телеметрии — внизу левой колонки
        ty = pb - 56
        on = bool(a["telem"])
        img.alpha_composite(toggle_sprite(on, self.hover == "toggle:telem"), (px0, ty))
        tl = wrap(self.tr("a_telem"), font(15), lw - 74)[:2]
        for i, ln in enumerate(tl):
            text(d, (px0 + 68, ty + 15 + (i - (len(tl) - 1) / 2) * 20), ln, font(15), T.TEXT, "lm", False)
        self.hot.append((px0, ty, lw, 30, "toggle:telem"))
        # правая колонка
        ry = 84 + 20
        folder = a["folder"] or self.tr("a_folder_none")
        bw = 110
        lines = wrap(self.tr("a_folder") % folder, f15, rw - bw - 14)[:2]
        for i, ln in enumerate(lines):
            text(d, (rx, ry + 12 + i * 21), ln, f15, "#d3e3f5", "lm", False)
        self._btn(img, "a:browse", rx + rw - bw, ry, bw, 40, self.tr("a_browse"), "ghost", None, 14)
        ry += 58
        self._btn(img, "a:mp3", rx, ry, min(rw, 300), 46, self.tr("a_mp3"), "primary", None, 15)
        ry += 62
        t = self._t("a:drop")
        zh = 92
        blit(img, rrect(rw, zh, 14, (255, 255, 255, 14 + int(18 * t)), T.ACCENT_RGB + (140 + int(80 * t),), False, "v"), rx, ry)
        for i, ln in enumerate(wrap(self.tr("a_drop"), f14, rw - 60)[:3]):
            text(d, (rx + 48, ry + 22 + i * 21), ln, f14, "#d3e3f5", "lm", False)
        d.rounded_rectangle((rx + 14, ry + 22, rx + 32, ry + 40), radius=3, outline=(200, 222, 245, 230), width=2)
        d.polygon([(rx + 19, ry + 28), (rx + 27, ry + 28), (rx + 23, ry + 35)], fill=(200, 222, 245, 230))
        self.hot.append((rx, ry, rw, zh, "a:drop"))
        self.rects["drop"] = (rx, ry, rw, zh)
        ry += zh + 14
        text(d, (rx, ry + 9), self.tr("a_manual"), f15, "#d3e3f5", "lm", False)
        ry += 30
        hof = self.tr("a_hof") % a["hof"] if a["hof"] else self.tr("a_hof_none")
        lb = 200
        text(d, (rx, ry + 18), fit(hof, f15, rw - lb - 12), f15, T.TEXT if a["hof"] else "#b8cbe2", "lm", False)
        self._btn(img, "a:loadhof", rx + rw - lb, ry, lb, 38, self.tr("a_loadhof"), "ghost", None, 13)
        ry += 48
        trips = a["trips"]
        lab = trips[a["trip"]][0] if 0 <= a["trip"] < len(trips) else self.tr("a_notrip")
        self._dd(img, d, "a:trip", rx, ry, rw, 40, lab)
        ry += 50
        self._btn(img, "a:apply", rx, ry, min(rw, 360), 42, self.tr("a_apply"), "ghost", None, 14)

    # ------------------------------------------------------------ события
    def hit(self, x, y):
        for (hx, hy, hw, hh, id) in reversed(self.hot):
            if hx <= x < hx + hw and hy <= y < hy + hh:
                return id
        return None

    def wheel(self, x, y, delta):
        """Колёсико мыши: прокрутка таблицы остановок / страницы «Настройки»."""
        if self.page == "settings":
            self.set_scroll = max(0, self.set_scroll + (-70 if delta > 0 else 70))
            return True
        if self.page == "music" and self.mu_box and self.mu_provider:
            bx, by, bw, bh = self.mu_box
            if bx <= x <= bx + bw and by <= y <= by + bh:
                self.mu_scroll = max(0, self.mu_scroll + (-3 if delta > 0 else 3))
                return True
        if self.page == "routes" and self.tbl:
            tx, ty, tw, th, vis = self.tbl
            if tx <= x <= tx + tw and ty <= y <= ty + th:
                self.scroll = max(0, min(max(0, len(self.rows) - vis), self.scroll + (-3 if delta > 0 else 3)))
                return True
        return False

    def drag(self, x, y=None):
        """Перетаскивание ползунка / полосы прокрутки."""
        sid = self.press
        if sid in self.sliders:
            x0, sw, vmin, vmax, step, key = self.sliders[sid]
            frac = min(1.0, max(0.0, (x - x0 - 11) / max(1, sw - 22)))
            val = vmin + frac * (vmax - vmin)
            val = round(val / step) * step
            self.data[key] = int(round(val)) if step >= 1 else round(val, 1)
        elif sid == "scrollbar" and y is not None and getattr(self, "_sb", None):
            vy0, vh, th, maxs = self._sb
            self.set_scroll = int(min(1.0, max(0.0, (y - vy0 - th / 2) / max(1, vh - th))) * maxs)

    def activate(self, id):
        if id in ("next", "prev", "reset", "stop"):          # Пульт: двигаем по маршруту и озвучиваем (в App)
            n = len(self.rows)
            if id == "next" and self.i + 1 < n:
                self.i += 1
            elif id == "prev" and self.i > 0:
                self.i -= 1
            elif id == "reset":
                self.i = 0
            if self.handler:
                self.handler(id)
            return
        if id in ("popup:close", "popup:panel"):
            if id == "popup:close":
                self.popup = None
            return
        if id == "support":
            self.popup = None if self.popup else "donate"
            return
        if id == "theme:open":
            self.popup = None if self.popup == "theme" else "theme"
            return
        if id in ("thm:season", "thm:standard", "thm:holiday"):
            self.data["theme_mode"] = id[4:]
            S.save(self.data)
            self.refresh_theme()
            if self.handler:
                self.handler("anim:%d" % min(1, int(self.data.get("bg_anim", 1))))        # перезапуск анимации фона
            return
        if id == "thm:readable":
            self.data["theme_readable"] = not self.data.get("theme_readable", True)
            S.save(self.data)
            self.refresh_theme()
            return
        if id in ("don:card", "don:donat"):
            self.popup = None
            webbrowser.open(DONATE_CARD_URL if id == "don:card" else SUPPORT_URL)
            return
        if id == "don:paypal":
            self.popup = None
            self.status, self.status_kind = self.tr("donate_paypal_na"), None
            return
        if id.startswith(("dev:", "mu:dev:")):
            self.status, self.status_kind = self.tr("dev_msg"), None
            return
        if id.startswith("nav:") and (id[4:] in DEV_TABS or id == "nav:guide"):
            return
        if id.startswith("nav:"):
            self.page = id[4:]
            self.status, self.status_kind = None, None
            self.recording = None
            if self.page == "update" and self.handler:
                self.handler("upd:enter")
        elif id.startswith("row:"):
            self.sel = int(id[4:])
        elif id.startswith("lang:"):
            self.data["lang"] = id[5:]
            S.save(self.data)
        elif id in ("slider:vol", "slider:pause"):
            S.save(self.data)
            if self.handler:
                self.handler(id)
        elif id.startswith("set:") and id.split(":")[1] in S.DEFAULTS and isinstance(S.DEFAULTS[id.split(":")[1]], bool):
            key = id.split(":")[1]
            self.data[key] = not self.data.get(key, True)
            S.save(self.data)
            if self.handler:
                self.handler(id)
        elif id.startswith("tts:"):
            self.data["tts_lang"] = id[4:]
            S.save(self.data)
        elif id.startswith("anim:"):
            self.data["bg_anim"] = int(id[5:])
            S.save(self.data)
            if self.handler:
                self.handler(id)
        elif id.startswith("hk:rec:"):
            self.recording = id[7:]
            if self.handler:
                self.handler(id)
        elif id.startswith("hk:clr:"):
            self.hk_edit[id[7:]] = ""
        elif id == "hk:reset":
            self.hk_edit = dict(S.HOTKEY_DEFAULTS)
            self.recording = None
            if self.handler:
                self.handler(id)
        elif id.startswith("link:"):
            url = LINKS.get(id[5:], "")
            if url:
                webbrowser.open(url)
            else:
                self.status = "%s: %s" % (id[5:], self.tr("no_link"))
        elif id in ("scrollbar",):
            pass
        elif self.handler:
            self.handler(id)
