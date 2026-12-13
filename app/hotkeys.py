"""Глобальные горячие клавиши (работают, даже когда окно игры в фокусе). Windows: RegisterHotKey в отдельном потоке."""
import sys
import threading

MOD = {"alt": 0x1, "ctrl": 0x2, "control": 0x2, "shift": 0x4, "win": 0x8}
NAMED = {"enter": [0x0D], "return": [0x0D], "space": [0x20], "tab": [0x09], "esc": [0x1B], "backspace": [0x08],
         "up": [0x26], "down": [0x28], "left": [0x25], "right": [0x27], "pageup": [0x21], "pagedown": [0x22],
         "home": [0x24], "end": [0x23], "insert": [0x2D], "delete": [0x2E],
         "decimal": [0x6E], "numplus": [0x6B], "numminus": [0x6D], "nummul": [0x6A], "numdiv": [0x6F],
         "semicolon": [0xBA], "equals": [0xBB], "comma": [0xBC], "minus": [0xBD], "period": [0xBE], "slash": [0xBF],
         "grave": [0xC0], "lbracket": [0xDB], "backslash": [0xDC], "rbracket": [0xDD], "quote": [0xDE]}


def modifiers_down(state=0):
    """Какие модификаторы зажаты СЕЙЧАС. На Windows спрашиваем систему напрямую (биты события в Tk ненадёжны:
    например, NumLock выглядит как Alt)."""
    mods = []
    if sys.platform == "win32":
        try:
            import ctypes
            g = ctypes.windll.user32.GetAsyncKeyState
            if g(0x12) & 0x8000:
                mods.append("alt")
            if g(0x11) & 0x8000:
                mods.append("ctrl")
            if g(0x10) & 0x8000:
                mods.append("shift")
            if (g(0x5B) | g(0x5C)) & 0x8000:
                mods.append("win")
            return mods
        except Exception:
            pass
    if state & 0x8:
        mods.append("alt")
    if state & 0x4:
        mods.append("ctrl")
    if state & 0x1:
        mods.append("shift")
    return mods


def parse(combo):
    """'alt+5' -> (модификаторы, [коды клавиш]). Цифры регистрируются и на основной, и на цифровой клавиатуре."""
    mods, keys = 0, []
    for part in [p.strip().lower() for p in (combo or "").split("+") if p.strip()]:
        if part in MOD:
            mods |= MOD[part]
        elif part in NAMED:
            keys = list(NAMED[part])
        elif len(part) == 1 and part.isalpha():
            keys = [ord(part.upper())]
        elif len(part) == 1 and part.isdigit():
            keys = [0x30 + int(part), 0x60 + int(part)]
        elif part.startswith("f") and part[1:].isdigit() and 1 <= int(part[1:]) <= 12:
            keys = [0x70 + int(part[1:]) - 1]
    return mods, keys


def name_from_event(keycode):
    """Код клавиши Windows -> имя для записи в настройки (None — это не подходящая клавиша)."""
    if 65 <= keycode <= 90:
        return chr(keycode).lower()
    if 48 <= keycode <= 57:
        return chr(keycode)
    if 96 <= keycode <= 105:
        return str(keycode - 96)
    if 112 <= keycode <= 123:
        return "f%d" % (keycode - 111)
    for n, codes in NAMED.items():
        if keycode in codes and n not in ("return",):
            return n
    return None


class HotkeyManager:
    def __init__(self, callback):
        self.callback = callback          # callback(action) — вызывается из потока!
        self._thread = None
        self._tid = 0
        self.ok = 0

    def start(self, mapping):
        self.stop()
        if sys.platform != "win32":
            return
        self._thread = threading.Thread(target=self._loop, args=(dict(mapping),), daemon=True)
        self._thread.start()

    def stop(self):
        if self._thread and self._tid:
            try:
                import ctypes
                ctypes.windll.user32.PostThreadMessageW(self._tid, 0x12, 0, 0)    # WM_QUIT
            except Exception:
                pass
            self._thread.join(timeout=1.0)
        self._thread, self._tid = None, 0

    def _loop(self, mapping):
        import ctypes
        from ctypes import wintypes as w
        user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        self._tid = kernel32.GetCurrentThreadId()
        ids, n = {}, 1
        for action, combo in mapping.items():
            mods, keys = parse(combo)
            if not keys:
                continue
            for vk in keys:
                if user32.RegisterHotKey(None, n, mods | 0x4000, vk):             # MOD_NOREPEAT
                    ids[n] = action
                    self.ok += 1
                n += 1
        msg = w.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x312 and msg.wParam in ids:                        # WM_HOTKEY
                try:
                    self.callback(ids[msg.wParam])
                except Exception:
                    pass
        for i in ids:
            user32.UnregisterHotKey(None, i)
