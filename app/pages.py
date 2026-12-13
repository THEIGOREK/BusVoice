import webbrowser
import customtkinter as ctk
from . import theme as T, settings as S
from .version import APP_NAME, VERSION, AUTHOR, GITHUB_URL, LINKS
from .widgets import button, card, label

# Демо-маршрут: позже заменим загрузкой настоящих маршрутов
DEMO_ROUTE = ["Вокзал", "Площадь Победы", "Центральный рынок", "Университет", "Парк Горького", "Конечная"]


def _init_card(self, master):
    """Страница = карточка с рамкой, размер задаёт окно (см. ui.App._layout)."""
    ctk.CTkFrame.__init__(self, master, fg_color=T.PANEL, corner_radius=20,
                          border_width=1, border_color=T.BORDER)
    self.pack_propagate(False)


class HomePage(ctk.CTkFrame):
    """«Пульт»: текущая и следующая остановка, прогресс, управление."""

    def __init__(self, master, app):
        _init_card(self, master)
        self.app, self.i = app, 0
        c = self
        label(c, "СЕЙЧАС", 12, T.MUTED, True).pack(pady=(34, 0))
        self.now = label(c, "", 34, T.TEXT, True)
        self.now.pack(pady=(4, 18))
        label(c, "СЛЕДУЮЩАЯ", 12, T.MUTED, True).pack()
        self.nxt = label(c, "", 22, T.ACCENT, True)
        self.nxt.pack(pady=(4, 10))
        self.counter = label(c, "", 13, T.MUTED)
        self.counter.pack()
        self.bar = ctk.CTkProgressBar(c, width=520, height=10, corner_radius=6,
                                      fg_color=T.PANEL_2, progress_color=T.ACCENT)
        self.bar.pack(pady=22)
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.pack(pady=(4, 34))
        button(row, "◀  Назад", self.prev).grid(row=0, column=0, padx=8, pady=8)
        button(row, "Следующая  ▶", self.next, kind="primary", width=180).grid(row=0, column=1, padx=8, pady=8)
        button(row, "↺  Сначала", self.reset).grid(row=1, column=0, padx=8, pady=8)
        button(row, "■  Стоп", self.reset, kind="danger", width=180).grid(row=1, column=1, padx=8, pady=8)
        self.refresh()

    def refresh(self):
        n = len(DEMO_ROUTE)
        self.now.configure(text=DEMO_ROUTE[self.i])
        self.nxt.configure(text=DEMO_ROUTE[self.i + 1] if self.i + 1 < n else "—")
        self.counter.configure(text=f"{self.i + 1} / {n}")
        self.bar.set((self.i + 1) / n)

    def next(self):
        if self.i + 1 < len(DEMO_ROUTE):
            self.i += 1
            self.refresh()

    def prev(self):
        if self.i > 0:
            self.i -= 1
            self.refresh()

    def reset(self):
        self.i = 0
        self.refresh()


class StubPage(ctk.CTkFrame):
    def __init__(self, master, app, title, text):
        _init_card(self, master)
        c = self
        label(c, title, 26, T.TEXT, True).pack(pady=(60, 8))
        label(c, text, 14, T.MUTED, wraplength=520, justify="center").pack()


class SettingsPage(ctk.CTkFrame):
    def __init__(self, master, app):
        _init_card(self, master)
        self.data = S.load()
        c = self
        label(c, "Настройки", 26, T.TEXT, True).pack(anchor="w", padx=34, pady=(28, 14))
        label(c, "Громкость", 14, T.MUTED).pack(anchor="w", padx=34)
        self.vol_lbl = label(c, "", 14, T.TEXT, True)
        self.vol_lbl.pack(anchor="w", padx=34)
        self.vol = ctk.CTkSlider(c, from_=0, to=100, number_of_steps=100, command=self._vol,
                                 progress_color=T.ACCENT, button_color=T.ACCENT,
                                 button_hover_color=T.ACCENT_HOVER, fg_color=T.PANEL_2)
        self.vol.set(self.data["volume"])
        self.vol.pack(fill="x", padx=34, pady=(4, 18))
        self._vol(self.data["volume"])
        self.auto = ctk.CTkSwitch(c, text="Автоматически переходить к следующей остановке",
                                  progress_color=T.ACCENT, font=(T.FONT, 14), command=self._save)
        self.auto.pack(anchor="w", padx=34, pady=8)
        if self.data["autostart_next"]:
            self.auto.select()
        self.prog = ctk.CTkSwitch(c, text="Показывать полосу прогресса",
                                  progress_color=T.ACCENT, font=(T.FONT, 14), command=self._save)
        self.prog.pack(anchor="w", padx=34, pady=8)
        if self.data["show_progress"]:
            self.prog.select()

    def _vol(self, v):
        self.vol_lbl.configure(text=f"{int(float(v))}%")
        self.data["volume"] = int(float(v))
        S.save(self.data)

    def _save(self):
        self.data["autostart_next"] = bool(self.auto.get())
        self.data["show_progress"] = bool(self.prog.get())
        S.save(self.data)


class AboutPage(ctk.CTkFrame):
    def __init__(self, master, app):
        _init_card(self, master)
        c = self
        label(c, APP_NAME, 30, T.TEXT, True).pack(pady=(46, 4))
        label(c, f"Версия {VERSION}  ·  Автор {AUTHOR}", 14, T.MUTED).pack()
        label(c, "Связь со мной", 13, T.ACCENT, True).pack(pady=(36, 10))
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.pack()
        for name, url in LINKS.items():
            b = button(row, name, (lambda u=url: webbrowser.open(u)), width=130)
            if not url:
                b.configure(state="disabled")
            b.pack(side="left", padx=6)
        button(c, "GitHub проекта", lambda: webbrowser.open(GITHUB_URL), kind="primary", width=200).pack(pady=26)
