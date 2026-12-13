"""Окно программы: tkinter-холст с картинкой интерфейса + несколько настоящих виджетов
(поле списка остановок), диалоги, выпадающие списки, перетаскивание файлов, прослушивание."""
import math
import os
import queue
import random
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from tkinter import filedialog

from PIL import ImageTk

from . import audio, dnd, hotkeys, music, player, settings as S, sfx, telemetry, translate as tr_mod, tts, updater
from . import hof as hofmod
from .announcer import Announcer
from .i18n import LANGS, tr as _tr
from .paths import resource
from .screen import Screen
from .store import Store
from .version import APP_NAME, VERSION

BG, FIELD, FG, ACC, ACC_FG, LINE = "#08111f", "#0b1628", "#e8f1fb", "#2fb9c8", "#04222a", "#3a5a80"
FONT = "Segoe UI"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("%s v%s" % (APP_NAME, VERSION))
        self.geometry("1300x800")
        self.minsize(1240, 740)
        self.configure(bg=BG)
        try:
            self.iconbitmap(resource("assets", "icon.ico"))
        except Exception:
            pass
        self.store = Store()
        self.s = Screen()
        self.s.handler = self.on_action
        self.s.auto["folder"] = self.s.data.get("plugins_folder", "")
        self.s.auto["telem"] = bool(self.s.data.get("telemetry", True))
        self.cv = tk.Canvas(self, highlightthickness=0, bd=0, bg=BG)
        self.cv.pack(fill="both", expand=True)
        self._bg_item = self.cv.create_image(0, 0, anchor="nw")        # неподвижный фон
        self._ui_item = self.cv.create_image(0, 0, anchor="nw")        # прозрачный слой интерфейса (над анимацией)
        self._job = None
        self._anim_on = False
        self._ui_photo, self._bg_photo = None, None
        self._scene_key, self._scene_job = None, None
        self._anim = dict(patches=[], parts=[], lamps=[], photos=[], build=None)
        self._t0 = time.perf_counter()
        self._save_job = None
        self._np_path, self._np_mtime, self._np_job = None, 0, None
        self._tip_win, self._tip_lbl, self._tip_text = None, None, ""
        self._last_row, self._last_t = None, 0.0

        # настоящее поле для списка остановок (по одной в строке)
        self.txt = tk.Text(self, bg=FIELD, fg=FG, insertbackground=ACC, selectbackground=ACC, selectforeground=ACC_FG,
                           relief="flat", bd=0, highlightthickness=0, wrap="none", undo=True,
                           font=(FONT, 12), padx=12, pady=10)
        self._txt_win = self.cv.create_window(0, 0, window=self.txt, anchor="nw", state="hidden")
        self.txt.bind("<KeyRelease>", self._on_text_edit)
        self.txt.bind("<<Paste>>", lambda e: self.after(20, self._on_text_edit))
        self.txt.bind("<<Cut>>", lambda e: self.after(20, self._on_text_edit))
        self.txt.bind("<Button-3>", self._txt_menu)
        self.txt.bind("<Control-KeyPress>", self._txt_key)
        self.bind("<Control-KeyPress>", self._global_key)

        self.bind("<Configure>", self._cfg)
        self.cv.bind("<Motion>", self._motion)
        self.cv.bind("<ButtonPress-1>", self._down)
        self.cv.bind("<ButtonRelease-1>", self._up)
        self.cv.bind("<Button-3>", self._right)
        self.cv.bind("<MouseWheel>", self._wheel)
        self.cv.bind("<Leave>", self._leave)

        self._set_text_from_store()
        self._refresh_rows()
        self.after(200, self._style_titlebar)
        self.after(400, lambda: dnd.enable(self, self.on_drop))
        self.after(500, self._poll_game)
        self.after(300, self._clock_tick)

        # озвучка, глобальные горячие клавиши, мини-панель, живой фон
        self._ui_q = queue.Queue()                    # безопасная передача команд из потоков в главный поток
        self._last_draw, self._last_edge_msg, self._cap_bind, self._mini = 0.0, 0.0, None, None
        self.s.edge_state = "ready" if tts.edge_available() else "missing"
        self.ann = Announcer()
        self.ann.volume = self.s.data["volume"]
        self.ann.on_edge_fail = self._edge_failed
        # живая связь с игрой: openOMSI пишет telemetry.json, отсюда берём остановки
        self.tele = telemetry.Telemetry(lambda kind, info: self._ui_q.put(lambda: self._game_event(kind, info)),
                                        lambda st: self._ui_q.put(lambda: self._tele_status(st)))
        self.tele.set_enabled(self.s.auto["telem"])
        self.tele.start()
        self.after(1500, self._upd_startup)
        # музыка: свои файлы/папки, радио, ссылки; приглушается, пока говорит информатор
        self.mc = music.Controller(self)
        self.s.mu_provider = self.mc.view_model
        self.mc.eng.set_volume(self.s.data.get("m_volume", 80) / 100.0)
        self.mc.start()
        self.after(150, self._music_tick)
        self.bind("<Control-KeyPress>", self._global_paste)
        self.hk = hotkeys.HotkeyManager(lambda a: self._ui_q.put(lambda: self._hk_action(a)))
        self.hk.start(self.s.data["hotkeys"])
        self.attributes("-topmost", bool(self.s.data.get("topmost", False)))
        self.after(60, self._pump)
        self.after(60000, self._hk_auto)
        self.after(600, self._mini_poll)
        self.after(120, self._bg_loop)

    def _edge_failed(self):
        """Вызывается из потока озвучки, когда нейроголос недоступен (покажем сообщение не чаще раза в полминуты)."""
        if time.time() - self._last_edge_msg > 30:
            self._last_edge_msg = time.time()
            self._ui_q.put(self._edge_failed_ui)

    def _edge_failed_ui(self):
        if tts.edge_available():
            self.s.edge_state = "error"
        self.notify(False, self.tr("msg_edge_fail") % tts.reason())

    def _pump(self):
        try:
            while True:
                self._ui_q.get_nowait()()
        except queue.Empty:
            pass
        self.after(60, self._pump)

    # ------------------------------------------------------------ живой фон (лёгкий)
    def _clear_anim(self):
        """Убрать анимированные элементы и остановить фоновую подготовку кадров."""
        a = self._anim
        if a["build"] is not None:
            a["build"]["cancel"].set()
        for tag in ("patch", "moon", "lamp", "part"):
            self.cv.delete(tag)
        self._anim = dict(patches=[], parts=[], lamps=[], photos=[], build=None)

    def _ensure_scene(self, w, h):
        """Подготовить фон под размер окна и создать анимированные элементы (при смене темы/размера/уровня анимации)."""
        sc = self.s.scene
        level = min(1, int(self.s.data.get("bg_anim", 1)))
        key = (id(sc), w, h, level)
        if key == self._scene_key:
            return
        first = self._scene_key is None or self._scene_key[0] != id(sc)
        if not first and self._scene_key[1:3] != (w, h) and self._scene_job is None:
            # размер окна меняется — подождём, пока его перестанут тянуть
            self._scene_job = self.after(300, self._scene_resize)
            return
        self._scene_key = key
        self._clear_anim()
        sc.prepare(w, h)
        self._bg_photo = ImageTk.PhotoImage(sc.base)
        self.cv.itemconfig(self._bg_item, image=self._bg_photo)
        if level >= 1:
            a = self._anim
            cache = {}
            shared = {}
            for lamp in sc.lamps:
                if id(lamp["levels"]) not in shared:
                    shared[id(lamp["levels"])] = [ImageTk.PhotoImage(im) for im in lamp["levels"]]
                photos = shared[id(lamp["levels"])]
                a["photos"].append(photos)
                it = self.cv.create_image(lamp["x"], lamp["y"], image=photos[2], anchor="center", tags=("lamp",))
                a["lamps"].append(dict(item=it, photos=photos, cur=2, ph=lamp["ph"], sp=lamp.get("sp", 1.6)))
            for p in sc.parts:
                ph = cache.get(id(p["sp"]))
                if ph is None:
                    ph = cache[id(p["sp"])] = ImageTk.PhotoImage(p["sp"])
                    a["photos"].append(ph)
                x, y = sc.particle_xy(p, 0, h)
                a["parts"].append(dict(item=self.cv.create_image(x, y, image=ph, anchor="center", tags=("part",)), p=p))
        if level >= 2 and sc.regions:
            self._start_patches(key, sc)
        self._restack()

    def _scene_resize(self):
        self._scene_job = None
        self.draw()

    def _restack(self):
        for tag in ("patch", "moon", "lamp", "part"):
            self.cv.tag_raise(tag)
        self.cv.tag_raise(self._ui_item)

    def _start_patches(self, key, sc):
        """Кадры покачивания считаются один раз в фоновом потоке, потом по одному переводятся в картинки Tk (без подвисаний)."""
        import threading
        cancel = threading.Event()
        info = dict(cancel=cancel, key=key)
        self._anim["build"] = info

        def work():
            patches = sc.build_patches(cancel)
            if patches and not cancel.is_set():
                self._ui_q.put(lambda: self._install_patches(info, sc, patches))

        threading.Thread(target=work, daemon=True).start()

    def _install_patches(self, info, sc, patches):
        if info["cancel"].is_set() or self._scene_key != info["key"]:
            return
        tasks = [(i, j) for i, p in enumerate(patches) for j in range(len(p["frames"]))]
        photos = [[None] * len(p["frames"]) for p in patches]

        def step():
            if info["cancel"].is_set():
                return
            for _ in range(3):
                if not tasks:
                    break
                i, j = tasks.pop(0)
                photos[i][j] = ImageTk.PhotoImage(patches[i]["frames"][j])
            if tasks:
                self.after(2, step)
                return
            a = self._anim
            for i, p in enumerate(patches):
                x0, y0 = p["box"][0], p["box"][1]
                it = self.cv.create_image(x0, y0, image=photos[i][0], anchor="nw", tags=("patch",))
                a["patches"].append(dict(item=it, photos=photos[i], fps=p["fps"], cur=0))
            a["photos"].append(photos)
            if sc.moon:                                   # луна поверх неба — не «плавает»
                b, mp = sc.moon
                mph = ImageTk.PhotoImage(mp)
                a["photos"].append(mph)
                self.cv.create_image(b[0], b[1], image=mph, anchor="nw", tags=("moon",))
            self._restack()

        step()

    def _bg_loop(self):
        """Лёгкая анимация (~15 раз в секунду): двигаем готовые маленькие картинки. Тяжёлого пересчёта кадров нет."""
        level = min(1, int(self.s.data.get("bg_anim", 1)))
        if level > 0 and self.state() in ("normal", "zoomed") and self._scene_key is not None:
            if time.perf_counter() - self._last_draw < 0.25 or self._anim_on:
                self.after(80, self._bg_loop)            # пока вы водите мышью/листаете — фон не двигаем, чтобы не лагало
                return
            t = time.perf_counter() - self._t0
            a, sc = self._anim, self.s.scene
            h = self._scene_key[2]
            for pr in a["parts"]:
                x, y = sc.particle_xy(pr["p"], t, h)
                self.cv.coords(pr["item"], x, y)
            for lp in a["lamps"]:
                idx = max(0, min(4, int(2.5 + 2.4 * math.sin(t * lp["sp"] + lp["ph"]))))
                if idx != lp["cur"]:
                    lp["cur"] = idx
                    self.cv.itemconfig(lp["item"], image=lp["photos"][idx])
            for pt in a["patches"]:
                idx = int(t * pt["fps"]) % len(pt["photos"])
                if idx != pt["cur"]:
                    pt["cur"] = idx
                    self.cv.itemconfig(pt["item"], image=pt["photos"][idx])
            self.after(100, self._bg_loop)
        else:
            self.after(400, self._bg_loop)

    def _clock_tick(self):
        """Часы идут: перерисовка раз в секунду, точно на смене секунды."""
        if not self._anim_on:
            self.draw()
        self.after(max(30, 1000 - int((time.time() % 1) * 1000) + 8), self._clock_tick)

    def _style_titlebar(self):
        """Тёмный заголовок окна под цвет фона (Windows 10/11). На других системах ничего не делает."""
        if sys.platform != "win32":
            return
        try:
            import ctypes
            from ctypes import wintypes as w
            self.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()
            dwm = ctypes.windll.dwmapi

            def put(attr, value):
                v = ctypes.c_int(value)
                dwm.DwmSetWindowAttribute(w.HWND(hwnd), attr, ctypes.byref(v), ctypes.sizeof(v))

            bgr = lambda r, g, b: r | (g << 8) | (b << 16)
            put(20, 1)                       # тёмная тема заголовка (Windows 10 2004+ / 11)
            put(19, 1)                       # то же для более старых сборок Windows 10
            put(35, bgr(8, 17, 31))          # цвет заголовка (Windows 11)
            put(36, bgr(232, 241, 251))      # цвет текста заголовка
            put(34, bgr(8, 17, 31))          # цвет рамки окна
        except Exception:
            pass

    # ------------------------------------------------------------ данные <-> экран
    def tr(self, key):
        return self.s.tr(key)

    @property
    def data(self):
        return self.s.data

    def _status(self, msg):
        """Обычное сообщение без звука."""
        self.s.status, self.s.status_kind = msg, None
        self.draw()

    def notify(self, ok, msg):
        """Результат действия: звук + зелёная галочка (успех) или красный крестик (ошибка) и текст."""
        self.s.status, self.s.status_kind = msg, ("ok" if ok else "err")
        if self.s.data.get("notify_sounds", True):
            sfx.notify(ok)
        self.draw()
        if getattr(self, "_notify_job", None):
            self.after_cancel(self._notify_job)
        self._notify_job = self.after(9000, self._clear_notify)

    def _clear_notify(self):
        self._notify_job = None
        self.s.status, self.s.status_kind = None, None
        self.draw()

    def _refresh_rows(self):
        r = self.store.route()
        res = audio.resolve(r["stops"], self.store.current_map, r.get("manual", {}))
        self.s.rows = [(stop, st, path) for stop, (st, path) in zip(r["stops"], res)]
        self.s.map_cur = self.store.current_map
        self.s.route_cur = self.store.current
        self.s.sel = min(self.s.sel, len(self.s.rows) - 1)
        self.s.i = max(0, min(self.s.i, len(self.s.rows) - 1))

    def _set_text_from_store(self):
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", "\n".join(self.store.stops))

    def _save_later(self):
        if self._save_job:
            self.after_cancel(self._save_job)
        self._save_job = self.after(700, self.store.save)

    def _on_text_edit(self, e=None):
        self.store.set_stops(self.txt.get("1.0", "end").splitlines())
        self._save_later()
        self._refresh_rows()
        self.draw()

    def _txt_key(self, e):
        """Ctrl+A/C/V/X/Z работают на любой раскладке (в Tk по умолчанию на русской они не срабатывают)."""
        k = e.keycode
        if k == 65:
            return self._txt_selall()
        for code, ev in ((67, "<<Copy>>"), (86, "<<Paste>>"), (88, "<<Cut>>")):
            if k == code:
                self.txt.event_generate(ev)
                return "break"
        if k == 90:
            try:
                self.txt.edit_undo()
                self._on_text_edit()
            except tk.TclError:
                pass
            return "break"

    def _entry_key(self, e):
        k = e.keycode
        if k == 65:
            e.widget.select_range(0, "end")
            return "break"
        for code, ev in ((67, "<<Copy>>"), (86, "<<Paste>>"), (88, "<<Cut>>")):
            if k == code:
                e.widget.event_generate(ev)
                return "break"

    def _global_key(self, e):
        """Ctrl+C / Ctrl+V вне поля ввода: копировать выбранную остановку / вставить список из буфера."""
        if self.s.recording:
            return self._cap_key(e)
        if isinstance(e.widget, (tk.Text, tk.Entry)) or self.s.page != "routes":
            return
        if e.keycode == 67 and 0 <= self.s.sel < len(self.s.rows):
            self.clipboard_clear()
            self.clipboard_append(self.s.rows[self.s.sel][0])
        elif e.keycode == 86:
            self.a_paste()

    def _txt_selall(self, e=None):
        self.txt.tag_add("sel", "1.0", "end-1c")
        return "break"

    def _txt_delete(self):
        try:
            self.txt.delete("sel.first", "sel.last")
        except tk.TclError:
            return
        self._on_text_edit()

    def _txt_menu(self, e):
        """Правая кнопка в поле списка: отменить, вырезать, копировать, вставить, удалить, выделить всё."""
        self.txt.focus_set()
        m = tk.Menu(self, tearoff=0, bg=FIELD, fg=FG, activebackground=ACC, activeforeground=ACC_FG, bd=0)
        m.add_command(label=self.tr("m_undo"), command=lambda: (self.txt.edit_undo(), self._on_text_edit()) if self.txt.edit("canundo") else None)
        m.add_separator()
        m.add_command(label=self.tr("m_cut"), command=lambda: self.txt.event_generate("<<Cut>>"))
        m.add_command(label=self.tr("m_copy"), command=lambda: self.txt.event_generate("<<Copy>>"))
        m.add_command(label=self.tr("m_paste"), command=lambda: self.txt.event_generate("<<Paste>>"))
        m.add_command(label=self.tr("m_delete"), command=self._txt_delete)
        m.add_separator()
        m.add_command(label=self.tr("m_selectall"), command=self._txt_selall)
        m.tk_popup(e.x_root, e.y_root)

    def _apply_stops(self, lines):
        self.store.set_stops(lines)
        self._set_text_from_store()
        self._refresh_rows()
        self._save_later()
        self.draw()

    @staticmethod
    def _read_text(path):
        raw = open(path, "rb").read()
        for enc in ("utf-8-sig", "cp1251", "cp1252"):
            try:
                return raw.decode(enc)
            except Exception:
                continue
        return raw.decode("latin-1", "ignore")

    # ------------------------------------------------------------ отрисовка
    def _cfg(self, e):
        if e.widget is self:
            if self._job:
                self.after_cancel(self._job)
            self._job = self.after(60, self.draw)

    def draw(self):
        w, h = self.cv.winfo_width(), self.cv.winfo_height()
        if w < 200 or h < 200:
            return
        self._last_draw = time.perf_counter()
        self._ensure_scene(w, h)
        ui, changed = self.s.ui_layer(w, h)
        if changed or self._ui_photo is None:
            if self._ui_photo is not None and self._ui_photo.width() == w and self._ui_photo.height() == h:
                self._ui_photo.paste(ui)                   # быстрее, чем создавать картинку заново
            else:
                self._ui_photo = ImageTk.PhotoImage(ui)
                self.cv.itemconfig(self._ui_item, image=self._ui_photo)
        self._place_widgets()
        self._update_tip()

    def _update_tip(self):
        msg = self.s.tip_message()
        if msg == self._tip_text:
            return
        self._tip_text = msg
        if msg:
            self._show_tip(msg)
        else:
            self._hide_tip()

    def _show_tip(self, msg):
        """Подсказка — отдельное безрамочное окно: настоящие виджеты (поле списка) её не закрывают."""
        if self._tip_win is None:
            w = tk.Toplevel(self)
            w.overrideredirect(True)
            w.attributes("-topmost", True)
            w.configure(bg="#4f7fae")
            lb = tk.Label(w, bg="#0a1426", fg="#eaf3fc", font=(FONT, 11), padx=12, pady=8, justify="left", wraplength=340)
            lb.pack(padx=1, pady=1)
            self._tip_win, self._tip_lbl = w, lb
        self._tip_lbl.configure(text=msg)
        self._tip_win.update_idletasks()
        mx, my = self.s.mouse
        x = self.cv.winfo_rootx() + mx + 16
        y = self.cv.winfo_rooty() + my + 26
        tw, th = self._tip_win.winfo_reqwidth(), self._tip_win.winfo_reqheight()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        if x + tw > sw - 8:
            x = sw - tw - 8
        if y + th > sh - 8:
            y = self.cv.winfo_rooty() + my - th - 12
        self._tip_win.geometry("+%d+%d" % (x, y))
        self._tip_win.deiconify()

    def _hide_tip(self):
        if self._tip_win is not None:
            self._tip_win.withdraw()

    def _place_widgets(self):
        r = self.s.rects.get("text")
        if self.s.page == "routes" and r:
            x, y, w, h = r
            self.cv.coords(self._txt_win, x + 1, y + 1)
            self.cv.itemconfig(self._txt_win, width=max(10, w - 2), height=max(10, h - 2), state="normal")
        else:
            self.cv.itemconfig(self._txt_win, state="hidden")

    # плавная анимация: пока что-то меняется, перерисовываем ~60 раз в секунду
    def _kick(self):
        if not self._anim_on:
            self._anim_on = True
            self.s.step()
            self.after(1, self._tick)

    def _tick(self):
        busy = self.s.step()
        self.draw()
        if busy:
            self.after(14, self._tick)
        else:
            self._anim_on = False

    # ------------------------------------------------------------ мышь
    def _motion(self, e):
        s = self.s
        if s.press in s.sliders or s.press == "scrollbar":
            s.drag(e.x, e.y)
            self.draw()
            return
        id = s.hit(e.x, e.y)
        if id != s.hover:
            s.set_hover(id, e.x, e.y)
            self.cv.configure(cursor="hand2" if id else "")
            self._kick()
            if id:
                self.after(480, lambda i=id: self.draw() if self.s.hover == i else None)   # показать подсказку

    def _down(self, e):
        s = self.s
        self.cv.focus_set()
        s.hover_since = time.perf_counter()          # при нажатии подсказка прячется
        s.press = s.hit(e.x, e.y)
        if s.press in s.sliders or s.press == "scrollbar":
            s.drag(e.x, e.y)
        self.draw()
        self._kick()

    def _up(self, e):
        s = self.s
        id, pressed = s.hit(e.x, e.y), s.press
        s.press = None
        if pressed and pressed == id or (pressed and (pressed in s.sliders or pressed == "scrollbar")):
            if (self.s.data.get("notify_sounds", True) and pressed not in s.sliders and pressed not in ("scrollbar", "popup:panel")
                    and not pressed.startswith("dev:")):
                sfx.click()
            s.activate(pressed)
            if pressed.startswith("row:"):
                now = time.time()
                if self._last_row == pressed and now - self._last_t < 0.4:
                    self.row_play(int(pressed[4:]))
                self._last_row, self._last_t = pressed, now
        s.set_hover(s.hit(e.x, e.y), e.x, e.y)
        self.draw()
        self._kick()

    def _leave(self, e):
        if self.s.hover is not None:
            self.s.set_hover(None, 0, 0)
            self._kick()

    def _wheel(self, e):
        if self.s.wheel(e.x, e.y, e.delta):
            self.draw()

    def _right(self, e):
        id = self.s.hit(e.x, e.y)
        if id and id.startswith("mu:row:"):
            self._music_menu(int(id[7:]), e.x_root, e.y_root)
            return
        if id and id.startswith("row:"):
            self.s.sel = int(id[4:])
            self.draw()
            self._row_menu(int(id[4:]), e.x_root, e.y_root)

    # ------------------------------------------------------------ всплывающие окна
    def _anchor(self, id):
        for (x, y, w, h, hid) in self.s.hot:
            if hid == id:
                return self.cv.winfo_rootx() + x, self.cv.winfo_rooty() + y + h + 4, w
        return self.winfo_rootx() + 200, self.winfo_rooty() + 200, 200

    def popup_list(self, items, anchor_id, callback):
        if not items:
            return
        x, y, w = self._anchor(anchor_id)
        top = tk.Toplevel(self)
        top.overrideredirect(True)
        top.configure(bg=LINE)
        lb = tk.Listbox(top, bg=FIELD, fg=FG, selectbackground=ACC, selectforeground=ACC_FG, activestyle="none",
                        relief="flat", bd=0, highlightthickness=0, font=(FONT, 11), height=min(len(items), 10),
                        width=max(14, int(w / 8)))
        for it in items:
            lb.insert("end", it)
        lb.pack(padx=1, pady=1)
        top.geometry("+%d+%d" % (x, y))
        top.attributes("-topmost", True)

        def pick(ev=None):
            i = lb.nearest(ev.y) if ev is not None else (lb.curselection() or [0])[0]
            top.destroy()
            callback(i)

        def hover(ev):
            lb.selection_clear(0, "end")
            lb.selection_set(lb.nearest(ev.y))

        lb.bind("<ButtonRelease-1>", pick)
        lb.bind("<Return>", lambda ev: pick())
        lb.bind("<Motion>", hover)
        top.bind("<Escape>", lambda ev: top.destroy())
        lb.bind("<FocusOut>", lambda ev: top.destroy() if top.winfo_exists() else None)
        top.after(40, lb.focus_force)

    def ask_text(self, prompt, initial=""):
        dlg = tk.Toplevel(self)
        dlg.title(APP_NAME)
        dlg.configure(bg="#0f1b30")
        dlg.transient(self)
        dlg.resizable(False, False)
        tk.Label(dlg, text=prompt, bg="#0f1b30", fg=FG, font=(FONT, 11)).pack(padx=22, pady=(18, 6), anchor="w")
        var = tk.StringVar(value=initial)
        ent = tk.Entry(dlg, textvariable=var, width=34, bg=FIELD, fg=FG, insertbackground=ACC, relief="flat", font=(FONT, 12))
        ent.pack(padx=22, ipady=6)
        res = [None]

        def ok(ev=None):
            res[0] = var.get().strip()
            dlg.destroy()

        row = tk.Frame(dlg, bg="#0f1b30")
        row.pack(pady=16, padx=22, anchor="e")
        for text, cmd, bg, fg in ((self.tr("cancel"), dlg.destroy, "#1b2d4a", FG), (self.tr("ok"), ok, ACC, ACC_FG)):
            tk.Button(row, text=text, command=cmd, bg=bg, fg=fg, relief="flat", bd=0, padx=18, pady=5,
                      font=(FONT, 11, "bold"), activebackground=bg, cursor="hand2").pack(side="left", padx=4)
        ent.bind("<Return>", ok)
        ent.bind("<Control-KeyPress>", self._entry_key)
        dlg.bind("<Escape>", lambda ev: dlg.destroy())
        dlg.update_idletasks()
        dlg.geometry("+%d+%d" % (self.winfo_rootx() + (self.winfo_width() - dlg.winfo_width()) // 2,
                                 self.winfo_rooty() + (self.winfo_height() - dlg.winfo_height()) // 3))
        dlg.grab_set()
        ent.focus_set()
        ent.select_range(0, "end")
        self.wait_window(dlg)
        return res[0]

    def confirm(self, prompt):
        dlg = tk.Toplevel(self)
        dlg.title(APP_NAME)
        dlg.configure(bg="#0f1b30")
        dlg.transient(self)
        dlg.resizable(False, False)
        tk.Label(dlg, text=prompt, bg="#0f1b30", fg=FG, font=(FONT, 12), wraplength=360, justify="left").pack(padx=24, pady=(22, 8), anchor="w")
        res = [False]

        def yes(ev=None):
            res[0] = True
            dlg.destroy()

        row = tk.Frame(dlg, bg="#0f1b30")
        row.pack(pady=16, padx=24, anchor="e")
        for text, cmd, bg, fg in ((self.tr("no"), dlg.destroy, "#1b2d4a", FG), (self.tr("yes"), yes, "#d9475b", "#ffffff")):
            tk.Button(row, text=text, command=cmd, bg=bg, fg=fg, relief="flat", bd=0, padx=22, pady=6,
                      font=(FONT, 11, "bold"), activebackground=bg, cursor="hand2").pack(side="left", padx=4)
        dlg.bind("<Return>", yes)
        dlg.bind("<Escape>", lambda ev: dlg.destroy())
        dlg.update_idletasks()
        dlg.geometry("+%d+%d" % (self.winfo_rootx() + (self.winfo_width() - dlg.winfo_width()) // 2,
                                 self.winfo_rooty() + (self.winfo_height() - dlg.winfo_height()) // 3))
        dlg.grab_set()
        self.wait_window(dlg)
        return res[0]

    # ------------------------------------------------------------ действия (кнопки)
    def destroy(self):
        try:
            self.mc.close()               # остановить музыку и ffmpeg
        except Exception:
            pass
        super().destroy()

    # --- музыка
    def _music_tick(self):
        try:
            if self.mc.tick() and self.s.page == "music":
                self.draw()
        except Exception:
            pass
        self.after(150, self._music_tick)

    def pick_files(self):
        return list(filedialog.askopenfilenames(parent=self, title=self.tr("mu_add_files"),
                                                filetypes=[(self.tr("mu_audio"), "*.mp3 *.flac *.wav *.ogg *.opus *.m4a *.aac *.wma *.mka *.ape *.aiff"), ("All", "*.*")]) or [])

    def pick_folder(self):
        return filedialog.askdirectory(parent=self, title=self.tr("mu_add_folder")) or ""

    def confirm(self, msg):
        from tkinter import messagebox
        return messagebox.askyesno(APP_NAME, msg, parent=self)

    def ask_fields(self, title, fields):
        """Небольшое окно с полями ввода (в стиле программы). Возвращает список строк или None."""
        res = {"v": None}
        top = tk.Toplevel(self)
        top.title(title)
        top.configure(bg="#0e1830")
        top.transient(self)
        top.resizable(False, False)
        ents = []
        try:
            clip = self.clipboard_get().strip()
        except Exception:
            clip = ""
        tk.Label(top, text=title, bg="#0e1830", fg="#ffffff", font=("Segoe UI", 13, "bold")).grid(row=0, column=0, padx=20, pady=(16, 6), sticky="w")
        def menu_for(ent):
            m = tk.Menu(top, tearoff=0)
            m.add_command(label="Вставить", command=lambda: ent.event_generate("<<Paste>>"))
            m.add_command(label="Копировать", command=lambda: ent.event_generate("<<Copy>>"))
            m.add_command(label="Вырезать", command=lambda: ent.event_generate("<<Cut>>"))
            m.add_command(label="Выделить всё", command=lambda: (ent.select_range(0, "end"), ent.icursor("end")))
            return m
        for i, (lab, init) in enumerate(fields):
            tk.Label(top, text=lab, bg="#0e1830", fg="#b8cbe2", font=("Segoe UI", 10)).grid(row=1 + 2 * i, column=0, padx=20, pady=(8, 0), sticky="w")
            e = tk.Entry(top, width=64, bg="#16264a", fg="#ffffff", insertbackground="#ffffff", relief="flat", font=("Segoe UI", 11))
            e.grid(row=2 + 2 * i, column=0, padx=20, pady=(2, 0), ipady=5)
            if not init and i == len(fields) - 1 and clip.lower().startswith("http"):
                init = clip                                      # ссылка из буфера обмена подставляется сама
            e.insert(0, init)
            self._clip_keys(e)
            mm = menu_for(e)
            e.bind("<Button-3>", lambda ev, m=mm, ent=e: (ent.focus_set(), m.tk_popup(ev.x_root, ev.y_root)))
            ents.append(e)

        def ok(_=None):
            res["v"] = [e.get() for e in ents]
            top.destroy()
        row = 1 + 2 * len(fields)
        bt = tk.Frame(top, bg="#0e1830")
        bt.grid(row=row, column=0, pady=16, padx=20, sticky="e")
        tk.Button(bt, text="OK", width=12, command=ok, bg="#3a86e8", fg="#041225", relief="flat", font=("Segoe UI", 10, "bold")).pack(side="left", padx=6)
        tk.Button(bt, text="Отмена", width=12, command=top.destroy, bg="#243455", fg="#ffffff", relief="flat",
                  font=("Segoe UI", 10)).pack(side="left")
        top.bind("<Return>", ok)
        top.bind("<Escape>", lambda e: top.destroy())
        top.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - top.winfo_width()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - top.winfo_height()) // 3
        top.geometry("+%d+%d" % (max(0, x), max(0, y)))
        top.grab_set()
        ents[-1 if clip.lower().startswith("http") else 0].focus_set()
        self.wait_window(top)
        return res["v"]

    @staticmethod
    def _clip_keys(e):
        """Ctrl+V / C / X / A работают при ЛЮБОЙ раскладке (в русской Tk сам их не понимает): ловим по коду клавиши."""
        def onkey(ev):
            if ev.state & 0x4:
                k = ev.keycode
                if k == 86:
                    e.event_generate("<<Paste>>")
                elif k == 67:
                    e.event_generate("<<Copy>>")
                elif k == 88:
                    e.event_generate("<<Cut>>")
                elif k == 65:
                    e.select_range(0, "end")
                    e.icursor("end")
                else:
                    return None
                return "break"
            return None
        e.bind("<KeyPress>", onkey)

    def _global_paste(self, ev):
        """Ctrl+V на странице «Музыка»: ссылка из буфера обмена сразу открывает «Добавить»."""
        if ev.keycode != 86 or self.s.page != "music" or isinstance(self.focus_get(), tk.Entry):
            return None
        try:
            clip = self.clipboard_get().strip()
        except Exception:
            return None
        if clip.lower().startswith("http"):
            if self.mc.tab == "radio":
                self.mc.action("mu:add_station")
            else:
                self.mc.tab, self.mc.view = "links", None
                self.mc.action("mu:add_link")
            self.draw()
            return "break"
        return None

    def _music_menu(self, idx, x, y):
        items = self.mc.row_menu(idx)
        if not items:
            return
        m = tk.Menu(self, tearoff=0)
        for lab, aid in items:
            m.add_command(label=lab, command=lambda a=aid: (self.mc.action(a), self.draw()))
        m.tk_popup(x, y)

    # --- обновления из GitHub
    def _upd_startup(self):
        d = self.s.data
        done = d.get("update_done")
        if done:
            d["update_done"] = None
            S.save(d)
            if updater.is_newer(done.get("version", "0")):          # версия не поменялась — установка не удалась
                self.notify(False, self.tr("upd_error") % "?")
            else:
                self.s.upd["done"] = done
                self.s.page = "update"
                self.notify(True, self.tr("upd_done"))
        self._upd_check(True)
        self.after(6 * 3600 * 1000, self._upd_periodic)

    def _upd_periodic(self):
        self._upd_check(True)
        self.after(6 * 3600 * 1000, self._upd_periodic)

    def _upd_enter(self):
        if self.s.upd["state"] in ("idle", "none", "error"):
            self._upd_check(False)

    def _upd_check(self, silent=False):
        u = self.s.upd
        if u["state"] in ("checking", "downloading"):
            return
        if not silent:
            u["state"] = "checking"
            self.draw()

        def work():
            info = updater.check()
            self._ui_q.put(lambda: self._upd_checked(info, silent))
        threading.Thread(target=work, daemon=True).start()

    def _upd_checked(self, info, silent):
        u = self.s.upd
        if u["state"] == "downloading":
            return
        if not info.get("ok"):
            u["state"], u["error"] = ("idle", "") if silent else ("error", info.get("error", "")[:90])
        elif info.get("available"):
            first = not u["info"] or u["info"].get("version") != info["version"]
            u["state"], u["info"] = "avail", info
            if silent:
                # Обновления применяются только сразу после запуска. Так игрок не
                # будет прерван во время рейса, а следующая версия установится и
                # откроется сама — без кнопки и ручной загрузки.
                self._upd_install()
                return
            if first:
                self.notify(True, self.tr("upd_notify") % info["version"])        # звук + сообщение; красная точка горит на кнопке
        else:
            u["state"], u["info"] = "none", None
        self.draw()

    def _upd_install(self):
        u = self.s.upd
        if u["state"] != "avail" or not u["info"]:
            return
        info = u["info"]
        u["state"], u["progress"] = "downloading", 0.0
        self.draw()

        def work():
            try:
                _, bat = updater.install(info, lambda p: self._ui_q.put(lambda: self._upd_progress(p)))
                self._ui_q.put(lambda: self._upd_finish(info, bat))
            except Exception as e:
                msg = "%s" % (e,)
                self._ui_q.put(lambda: self._upd_fail(msg))
        threading.Thread(target=work, daemon=True).start()

    def _upd_progress(self, p):
        u = self.s.upd
        if int(p * 100) != int(u["progress"] * 100):
            u["progress"] = p
            self.draw()

    def _upd_fail(self, msg):
        u = self.s.upd
        u["state"], u["error"] = "error", msg[:90]
        self.notify(False, self.tr("upd_error") % msg[:90])

    def _upd_finish(self, info, bat):
        """Файлы обновления на месте: запоминаем описание (покажем после перезапуска) и перезапускаем программу."""
        self.s.data["update_done"] = {"version": info.get("version", ""), "notes": info.get("notes", [])}
        S.save(self.s.data)
        updater.restart(bat)
        self.destroy()

    def _upd_dismiss(self):
        self.s.upd["done"] = None
        self.draw()

    def on_action(self, id):
        if id.startswith("mu:"):
            if id.startswith(("mu:tab:", "mu:back")):
                self.s.status, self.s.status_kind = None, None
            self.mc.action(id)
            if id == "mu:vol":
                S.save(self.s.data)
            self.draw()
            return
        h = {
            "map:dd": self.a_map_dd, "map:add": self.a_map_add, "map:del": self.a_map_del,
            "route:dd": self.a_route_dd, "route:add": self.a_route_add, "route:del": self.a_route_del,
            "next": lambda: self.a_pult("next"), "prev": lambda: self.a_pult("prev"),
            "reset": lambda: self.a_pult("reset"), "stop": lambda: self.a_pult("stop"),
            "r:paste": self.a_paste, "r:file": self.a_file, "r:translate": self.a_translate, "r:hof": self.a_hof,
            "r:notepad": self.a_notepad, "r:refresh": self.a_refresh, "r:clear": self.a_clear,
            "r:save": self.a_save, "r:check": self.a_check, "r:reverse": self.a_reverse,
            "a:browse": self.a_browse, "a:mp3": self.a_mp3, "a:drop": self.a_mp3, "a:loadhof": self.a_loadhof,
            "a:trip": self.a_trip, "a:apply": self.a_apply, "toggle:telem": self.a_telem,
            "slider:vol": self.a_volume, "set:topmost": self.a_topmost,
            "set:own_next": lambda: self.a_own_file("file_next"), "set:own_term": lambda: self.a_own_file("file_terminus"),
            "set:test_next": lambda: self.a_test_phrase("next"), "set:test_term": lambda: self.a_test_phrase("term"),
            "voice:dd": self.a_voice_dd, "voice:test": self.a_voice_test, "voice:install": self.a_voice_install,
            "upd:enter": self._upd_enter, "upd:check": lambda: self._upd_check(False), "upd:install": self._upd_install,
            "upd:dismiss": self._upd_dismiss,
            "hk:apply": self.a_hk_apply, "hk:rehook": self.a_hk_rehook, "hk:reset": self.a_hk_reset,
        }.get(id)
        if h:
            h()
        elif id.startswith("hk:rec:"):
            self._capture(id[7:])
        elif id.startswith("anim:"):
            self.draw()

    # --- Пульт: двигаемся по маршруту и озвучиваем остановку
    def a_pult(self, id):
        if id == "stop":
            self.ann.stop()
            player.stop()
            return
        self._announce(self.s.i, {"next": "next", "prev": "prev", "reset": "random"}.get(id, "next"))

    def _voice(self):
        """(язык озвучки, голос) из настроек."""
        d = self.s.data
        lang = d.get("tts_lang", "ru")
        return lang, (d["tts_voice"].get(lang) or tts.VOICES[lang][0][0])

    def _phrase_item(self, which):
        """Фраза «Следующая остановка» / «Конечная остановка»: свой файл, а если его нет — голос."""
        d = self.s.data
        path = d.get({"next": "file_next", "term": "file_terminus", "stop": "file_stop"}[which], "")
        if path and os.path.isfile(path):
            return ("file", path)
        lang, voice = self._voice()
        return ("text", _tr({"next": "phrase_next", "term": "phrase_term", "stop": "phrase_stop"}[which], lang), lang, voice)

    def _announce(self, i, kind="next", interrupt=True):
        """Очередь: сигнал-джингл -> «Следующая/Конечная остановка» -> название (файл озвучки, а нет файла — голос)."""
        rows, d = self.s.rows, self.s.data
        if not (0 <= i < len(rows)):
            return
        name, _, path = rows[i]
        pause = float(d.get("pause", 0.0))
        items = []

        def add(it):
            if items and pause > 0:
                items.append(("sleep", pause))
            items.append(it)

        last = i == len(rows) - 1
        if kind == "prev":
            if d.get("play_prev", True):
                add(("file", sfx.prev_file()))
        else:
            if d.get("play_signal", True):
                add(("file", sfx.signal_file()))
            if last and d.get("play_terminus", True):
                add(self._phrase_item("term"))
            elif kind == "next" and not last and d.get("play_next", True):
                add(self._phrase_item("next"))
        if path:
            add(("file", path))
        elif d.get("speak_missing", True):
            lang, voice = self._voice()
            add(("text", name, lang, voice))
        self.ann.volume = d.get("volume", 80)
        self.ann.say(items, interrupt)
        self._prefetch_stops(i)

    def _prefetch_stops(self, i):
        """Заранее готовим голос для ближайших остановок и фраз — следующее объявление начнётся без задержки."""
        try:
            rows, lang_voice = self.s.rows, self._voice()
            lang, voice = lang_voice
            texts = [_tr("phrase_next", lang), _tr("phrase_term", lang), _tr("phrase_stop", lang)]
            for j in range(i, min(len(rows), i + 4)):
                if not rows[j][2]:
                    texts.append(rows[j][0])
            tts.prefetch(texts, voice)
        except Exception:
            pass

    # --- настройки: звук, файлы фраз, голос
    def a_volume(self):
        self.ann.volume = self.s.data.get("volume", 80)

    def a_topmost(self):
        self.attributes("-topmost", bool(self.s.data.get("topmost", False)))

    def a_own_file(self, key):
        p = filedialog.askopenfilename(parent=self, filetypes=[("Audio", "*.mp3 *.wav *.ogg"), ("All", "*.*")])
        if p:
            self.s.data[key] = p
            S.save(self.s.data)
            self.notify(True, self.tr("msg_file_set") % os.path.basename(p))

    def a_test_phrase(self, which):
        self.ann.volume = self.s.data.get("volume", 80)
        self.ann.say([self._phrase_item(which)])

    def a_voice_dd(self):
        lang = self.s.data.get("tts_lang", "ru")
        voices = tts.VOICES[lang]

        def pick(i):
            self.s.data["tts_voice"][lang] = voices[i][0]
            S.save(self.s.data)
            tts.prefetch([tts.SAMPLE[lang]], voices[i][0])
            self.draw()

        self.popup_list([lab for _, lab in voices], "voice:dd", pick)

    def a_voice_install(self):
        """Кнопка «Голос Windows»: один раз ставит нейроголос сама (нужен интернет). Игроку ничего скачивать не нужно."""
        s = self.s
        if tts.edge_available() and s.edge_state != "error":
            s.edge_state = "ready"
            return self.notify(True, self.tr("msg_voice_ready"))
        if s.edge_state == "installing":
            return
        s.edge_state = "installing"
        self.draw()
        tts.install_edge(lambda ok, det="": self._ui_q.put(lambda: self._voice_installed(ok, det)))

    def _voice_installed(self, ok, detail=""):
        self.s.edge_state = "ready" if ok else "error"
        self.notify(ok, self.tr("msg_voice_ready") if ok else "%s: %s" % (self.tr("msg_voice_fail"), detail or "?"))

    def a_voice_test(self):
        lang, voice = self._voice()
        self.ann.volume = self.s.data.get("volume", 80)
        if tts.edge_available() and not tts.is_cached(tts.SAMPLE[lang], voice):
            self._status(self.tr("msg_voice_loading"))        # первая загрузка голоса — пара секунд, сразу говорим об этом
        self.ann.say([("text", tts.SAMPLE[lang], lang, voice)])

    # --- горячие клавиши: запись сочетания, применение, пересоздание хука
    def _capture(self, action):
        """Ждём нажатия сочетания для записи (Esc — отмена)."""
        self.s.recording = action
        self.focus_set()
        if self._cap_bind is None:
            self._cap_bind = self.bind("<KeyPress>", self._cap_key, add="+")
        self.draw()

    def _cap_key(self, e):
        if not self.s.recording:
            return
        if e.keysym in ("Alt_L", "Alt_R", "Control_L", "Control_R", "Shift_L", "Shift_R", "Win_L", "Win_R",
                        "Super_L", "Super_R", "Meta_L", "Meta_R", "Caps_Lock", "Num_Lock"):
            return "break"
        a = self.s.recording
        if e.keysym == "Escape":
            self.s.recording = None
        else:
            name = hotkeys.name_from_event(e.keycode)
            if name:
                mods = hotkeys.modifiers_down(e.state)
                self.s.hk_edit[a] = "+".join(mods + [name])
                self.s.recording = None
        if not self.s.recording and self._cap_bind is not None:
            self.unbind("<KeyPress>", self._cap_bind)
            self._cap_bind = None
        self.draw()
        return "break"

    def a_hk_apply(self):
        self.s.data["hotkeys"] = dict(self.s.hk_edit)
        S.save(self.s.data)
        self.hk.ok = 0
        self.hk.start(self.s.data["hotkeys"])
        self.after(250, lambda: self.notify(True, self.tr("msg_hk_saved") % self.hk.ok))

    def a_hk_rehook(self):
        self.hk.ok = 0
        self.hk.start(self.s.data["hotkeys"])
        self.after(250, lambda: self.notify(True, self.tr("msg_hk_rehooked") % self.hk.ok))

    def a_hk_reset(self):
        self.notify(True, self.tr("msg_hk_reset"))

    def _hk_auto(self):
        """Хук горячих клавиш пересоздаётся сам раз в 60 секунд (как в старой программе)."""
        self.hk.start(self.s.data["hotkeys"])
        self.after(60000, self._hk_auto)

    def _hk_action(self, action):
        s, d = self.s, self.s.data
        interrupt = bool(d.get("interrupt", True))
        n = len(s.rows)
        if action == "next":
            if s.i + 1 < n:
                s.i += 1
            self._announce(s.i, "next", interrupt)
        elif action == "prev":
            if s.i > 0:
                s.i -= 1
            self._announce(s.i, "prev", interrupt)
        elif action == "stop":
            self.ann.stop()
        elif action == "random" and n:
            s.i = random.randrange(n)
            self._announce(s.i, "random", interrupt)
        elif action == "next_line":
            names = self.store.names()
            if names:
                nxt = names[(names.index(self.store.current) + 1) % len(names)] if self.store.current in names else names[0]
                self.store.select(nxt)
                self._after_switch()
                self._status("%s: %s" % (self.tr("route_lbl"), nxt))
        elif action.startswith("music_"):
            self._status(self.tr("msg_music_soon"))
        self.draw()

    # --- мини-панель поверх игры, когда окно свёрнуто
    def _mini_poll(self):
        want = self.state() == "iconic" and self.s.data.get("mini_panel", True)
        if want and self._mini is None:
            self._mini_make()
        elif not want and self._mini is not None:
            self._mini.destroy()
            self._mini = None
        if self._mini is not None:
            rows, i = self.s.rows, self.s.i
            self._mini_lbl.configure(text=rows[i][0] if rows and 0 <= i < len(rows) else "\u2014")
        self.after(500, self._mini_poll)

    def _mini_make(self):
        w = tk.Toplevel(self)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.configure(bg=LINE)
        box = tk.Frame(w, bg="#0b1628")
        box.pack(padx=1, pady=1)
        self._mini_lbl = tk.Label(box, text="", bg="#0b1628", fg=FG, font=(FONT, 12, "bold"), width=26, anchor="w", padx=10)
        self._mini_lbl.grid(row=0, column=0, columnspan=3, pady=(8, 4))
        for c, (t, act) in enumerate((("\u25c0", "prev"), ("\u25b6", "next"), ("\u25a0", "stop"))):
            tk.Button(box, text=t, command=lambda a=act: self._mini_btn(a), bg="#1b2d4a", fg=FG, relief="flat", bd=0,
                      font=(FONT, 12, "bold"), width=6, cursor="hand2", activebackground=ACC).grid(row=1, column=c, padx=4, pady=(0, 8))
        w.update_idletasks()
        w.geometry("+%d+%d" % (self.winfo_screenwidth() - w.winfo_reqwidth() - 24, 60))
        self._mini = w

    def _mini_btn(self, act):
        self.s.activate(act)
        self.draw()

    # --- карты
    def _after_switch(self):
        self.s.i, self.s.scroll, self.s.sel = 0, 0, -1
        self._set_text_from_store()
        self._refresh_rows()

    def a_map_dd(self):
        names = self.store.map_names()

        def pick(i):
            self.store.select_map(names[i])
            self._after_switch()
            self.draw()

        self.popup_list(names, "map:dd", pick)

    def a_map_add(self):
        name = self.ask_text(self.tr("ask_map_name"), "")
        if name:
            name = self.store.add_map(name)
            self._after_switch()
            self.notify(True, self.tr("msg_map_added") % name)

    def a_map_del(self):
        cur = self.store.current_map
        if not cur:
            return self.notify(False, self.tr("r_nomap"))
        if self.confirm(self.tr("ask_delete_map") % cur):
            self.store.delete_map()
            self._after_switch()
            self.notify(True, self.tr("msg_map_deleted") % cur)

    # --- маршруты (внутри текущей карты)
    def a_route_dd(self):
        if not self.store.current_map:
            return self.notify(False, self.tr("msg_need_map"))
        names = self.store.names()

        def pick(i):
            self.store.select(names[i])
            self._after_switch()
            self.draw()

        self.popup_list(names, "route:dd", pick)

    def a_route_add(self):
        if not self.store.current_map:
            return self.notify(False, self.tr("msg_need_map"))
        name = self.ask_text(self.tr("ask_name"), "")
        if name:
            name = self.store.add(name)
            self._after_switch()
            self.notify(True, self.tr("msg_route_added") % name)

    def a_route_del(self):
        cur = self.store.current
        if not cur:
            return self.notify(False, self.tr("r_none"))
        if self.confirm(self.tr("ask_delete") % cur):
            self.store.delete()
            self._after_switch()
            self.notify(True, self.tr("msg_route_deleted") % cur)

    # --- кнопки под списком
    def a_paste(self):
        try:
            t = self.clipboard_get()
        except tk.TclError:
            t = ""
        lines = [x for x in t.splitlines() if x.strip()]
        if lines:
            self._apply_stops(lines)
            self.notify(True, self.tr("msg_pasted") % len(lines))
        else:
            self.notify(False, self.tr("msg_empty"))

    def a_file(self):
        p = filedialog.askopenfilename(parent=self, filetypes=[("Text", "*.txt"), ("All", "*.*")])
        if p:
            lines = [x for x in self._read_text(p).splitlines() if x.strip()]
            if lines:
                self._apply_stops(lines)
                self.notify(True, self.tr("msg_loaded") % len(lines))
            else:
                self.notify(False, self.tr("msg_empty"))

    def a_translate(self):
        if not self.store.stops:
            return self.notify(False, self.tr("msg_empty"))
        codes = [c for c, _ in LANGS]

        def pick(i):
            lines = list(self.store.stops)
            self._status(self.tr("msg_translating"))

            def work():
                try:
                    out = tr_mod.translate_lines(lines, codes[i])
                except Exception:
                    out = None
                self.after(0, lambda: done(out))

            def done(out):
                if out:
                    self._apply_stops(out)
                    self.notify(True, self.tr("msg_translated"))
                else:
                    self.notify(False, self.tr("msg_translate_err"))

            threading.Thread(target=work, daemon=True).start()

        self.popup_list([n for _, n in LANGS], "r:translate", pick)

    def a_hof(self):
        p = filedialog.askopenfilename(parent=self, filetypes=[("HOF", "*.hof"), ("All", "*.*")])
        if p:
            self._load_hof(p, apply_now=True, anchor="r:hof")

    def _load_hof(self, path, apply_now, anchor):
        try:
            name, trips = hofmod.parse(path)
        except Exception:
            trips = []
        if not trips:
            found = hofmod.tags(path)
            extra = ("  [" + ", ".join(found) + "]") if found else ""
            return self.notify(False, self.tr("msg_nostops_hof") + extra)
        a = self.s.auto
        a["hof"], a["trips"], a["trip"] = name or os.path.basename(path), trips, 0
        self.notify(True, self.tr("msg_hof_ok") % len(trips))
        if apply_now:
            if len(trips) == 1:
                self._apply_trip(0)
            else:
                def pick(i):
                    a["trip"] = i
                    self._apply_trip(i)
                self.popup_list([t[0] for t in trips], anchor, pick)

    def _apply_trip(self, i):
        trips = self.s.auto["trips"]
        if 0 <= i < len(trips):
            self._apply_stops(trips[i][1])
            self.notify(True, self.tr("msg_applied"))

    def a_notepad(self):
        fd, path = tempfile.mkstemp(prefix="stops_", suffix=".txt")
        with os.fdopen(fd, "w", encoding="utf-8-sig") as f:
            f.write("\n".join(self.store.stops))
        self._np_path, self._np_mtime = path, os.path.getmtime(path)
        try:
            if sys.platform == "win32":
                subprocess.Popen(["notepad.exe", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception:
            try:
                os.startfile(path)
            except Exception:
                return
        if not self._np_job:
            self._np_job = self.after(1000, self._watch_np)

    def _watch_np(self):
        self._np_job = None
        p = self._np_path
        if not p or not os.path.exists(p):
            return
        try:
            m = os.path.getmtime(p)
            if m != self._np_mtime:
                self._np_mtime = m
                self._apply_stops(self._read_text(p).splitlines())
        except Exception:
            pass
        self._np_job = self.after(1000, self._watch_np)

    def a_refresh(self):
        self._refresh_rows()
        self.draw()

    def a_clear(self):
        self._apply_stops([])
        self.notify(True, self.tr("msg_cleared"))

    def a_save(self):
        self.store.set_stops(self.txt.get("1.0", "end").splitlines())
        self.store.save()
        self.notify(True, self.tr("msg_saved"))

    def a_check(self):
        rows = self.s.rows
        if not rows:
            return self.notify(False, self.tr("msg_empty"))
        found = sum(1 for r in rows if r[1] != "none")
        msg = self.tr("msg_check") % (found, len(rows))
        miss = [r[0] for r in rows if r[1] == "none"]
        if miss:
            msg += "   " + self.tr("msg_missing") % ", ".join(miss[:3] + (["…"] if len(miss) > 3 else []))
        self.notify(not miss, msg)

    def a_reverse(self):
        self._apply_stops(list(reversed(self.store.stops)))
        self.notify(True, self.tr("msg_reversed"))

    # --- таблица
    def row_play(self, i):
        rows = self.s.rows
        if 0 <= i < len(rows):
            name, _, path = rows[i]
            self.ann.volume = self.s.data.get("volume", 80)
            if path:
                self.ann.say([("file", path)])
            else:
                lang, voice = self._voice()
                self.ann.say([("text", name, lang, voice)])
                self._status(self.tr("msg_voice") % name)

    def _row_menu(self, i, x, y):
        rows = self.s.rows
        if not (0 <= i < len(rows)):
            return
        stop = rows[i][0]
        m = tk.Menu(self, tearoff=0)
        m.add_command(label=self.tr("m_play"), command=lambda: self.row_play(i))
        m.add_command(label=self.tr("m_pick"), command=lambda: self._pick_manual(stop))
        m.add_command(label=self.tr("m_reset"), command=lambda: (self.store.set_manual(stop, ""), self._save_later(), self._refresh_rows(), self.draw()))
        m.add_separator()
        m.add_command(label=self.tr("m_folder"), command=self._open_route_folder)
        m.tk_popup(x, y)

    def _pick_manual(self, stop):
        p = filedialog.askopenfilename(parent=self, filetypes=[("Audio", "*.mp3 *.wav *.ogg"), ("All", "*.*")])
        if p:
            self.store.set_manual(stop, p)
            self._save_later()
            self._refresh_rows()
            self.draw()

    def _open_route_folder(self):
        d = audio.map_dir(self.store.current_map)
        os.makedirs(d, exist_ok=True)
        try:
            os.startfile(d)
        except Exception:
            pass

    # --- автоинформатор
    def a_browse(self):
        d = filedialog.askdirectory(parent=self)
        if d:
            self.s.auto["folder"] = d
            self.s.data["plugins_folder"] = d
            S.save(self.s.data)
            self.draw()

    def a_mp3(self):
        ps = filedialog.askopenfilenames(parent=self, filetypes=[("MP3 / WAV / OGG / ZIP", "*.mp3 *.wav *.ogg *.zip"), ("All", "*.*")])
        if ps:
            self._import(list(ps))

    def _import(self, paths):
        if not self.store.current_map:
            return self.notify(False, self.tr("msg_need_map"))
        n = audio.import_files(paths, self.store.current_map)
        self._refresh_rows()
        if n:
            self.notify(True, self.tr("msg_imported") % n)
        else:
            self.notify(False, self.tr("msg_import_none"))

    def on_drop(self, files, x, y):
        if self.s.page in ("routes", "auto") and files:
            self._import(files)

    def a_loadhof(self):
        p = filedialog.askopenfilename(parent=self, filetypes=[("HOF", "*.hof"), ("All", "*.*")])
        if p:
            self._load_hof(p, apply_now=False, anchor="a:loadhof")

    def a_trip(self):
        trips = self.s.auto["trips"]

        def pick(i):
            self.s.auto["trip"] = i
            self.draw()

        self.popup_list([t[0] for t in trips], "a:trip", pick)

    def a_apply(self):
        self._apply_trip(self.s.auto["trip"])

    def a_telem(self):
        a = self.s.auto
        a["telem"] = not a["telem"]
        self.s.data["telemetry"] = a["telem"]
        S.save(self.s.data)
        self.tele.set_enabled(a["telem"])
        if not a["telem"]:
            a["next"], a["route"], a["link"] = "\u2014", "", ""
        self.draw()

    # --- события из игры (openOMSI telemetry.json)
    def _tele_status(self, st):
        a = self.s.auto
        old = (a.get("next"), a.get("route"), a.get("link"))
        a["link"] = st.get("state", "")
        if st.get("state") == "live":
            a["next"] = st.get("next") or "\u2014"
            a["route"] = " ".join(x for x in (st.get("line"), "\u2192 " + st["terminus"] if st.get("terminus") else "") if x)
        elif st.get("state") in ("waiting", "noduty"):
            a["next"], a["route"] = "\u2014", ""
        if old != (a.get("next"), a.get("route"), a.get("link")) and self.s.page == "auto":
            self.draw()

    def _stop_path(self, name):
        """Файл озвучки для остановки из игры: ищем по названию в папке карты/общей; ручной выбор — из маршрута."""
        try:
            r = self.store.route()
            res = audio.resolve([name], self.store.current_map, r.get("manual", {}))
            return res[0][1]
        except Exception:
            return ""

    def _game_event(self, kind, info):
        """Автообъявление: «arrive» — остановились (название остановки), «next» — отъехали («Следующая остановка» + название)."""
        if not self.s.auto.get("telem"):
            return
        d, name, last = self.s.data, info["next_name"], info["last"]
        path = self._stop_path(name)
        pause = float(d.get("pause", 0.0))
        items = []

        def add(it):
            if items and pause > 0:
                items.append(("sleep", pause))
            items.append(it)

        lang, voice = self._voice()
        if kind == "arrive":
            add(self._phrase_item("term") if last and d.get("play_terminus", True) else self._phrase_item("stop"))   # «Остановка» / «Конечная остановка» + название
            if path:
                add(("file", path))
            elif d.get("speak_missing", True):
                add(("text", name, lang, voice))
        else:
            if d.get("play_signal", True):
                add(("file", sfx.signal_file()))
            if d.get("play_next", True):
                add(self._phrase_item("next"))
            if path:
                add(("file", path))
            elif d.get("speak_missing", True):
                add(("text", name, lang, voice))
        if not items:
            return
        self.ann.volume = d.get("volume", 80)
        self.ann.say(items, False)            # из игры: дослушать текущую фразу, потом следующую
        self._status(("%s: %s" % (self.tr("tele_arrive" if kind == "arrive" else "tele_next"), name)))
        if not path and d.get("speak_missing", True):
            tts.prefetch([_tr("phrase_next", lang), _tr("phrase_term", lang)] + list(info["stops"][max(0, (info["index"] or 0) - 1):][:5]), voice)

    # --- проверка, запущена ли игра (раз в несколько секунд, в фоне)
    def _poll_game(self):
        def work():
            running = False
            try:
                if sys.platform == "win32":
                    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                                         timeout=6, creationflags=0x08000000).stdout.lower()
                    running = "omsi" in out
            except Exception:
                pass
            self.after(0, lambda: self._game_state(running))

        threading.Thread(target=work, daemon=True).start()
        self.after(4000, self._poll_game)

    def _game_state(self, running):
        if running != self.s.auto["running"]:
            self.s.auto["running"] = running
            if self.s.page == "auto":
                self.draw()
