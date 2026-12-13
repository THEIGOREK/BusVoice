"""Перетаскивание файлов в окно (Windows, WM_DROPFILES через ctypes). Если не получилось — тихо отключается."""
import sys


def enable(window, callback):
    """callback(list_of_paths, x, y) — координаты в пикселях окна. Возвращает True при успехе."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes as w
        user32, shell32 = ctypes.windll.user32, ctypes.windll.shell32
        WM_DROPFILES, GWL_WNDPROC = 0x233, -4
        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
        user32.SetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int, ctypes.c_void_p]
        user32.SetWindowLongPtrW.restype = ctypes.c_void_p
        user32.CallWindowProcW.argtypes = [ctypes.c_void_p, w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        user32.CallWindowProcW.restype = LRESULT
        shell32.DragQueryFileW.argtypes = [w.HANDLE, w.UINT, w.LPWSTR, w.UINT]
        shell32.DragQueryFileW.restype = w.UINT
        shell32.DragQueryPoint.argtypes = [w.HANDLE, ctypes.POINTER(w.POINT)]
        shell32.DragFinish.argtypes = [w.HANDLE]
        hwnd = user32.GetParent(window.winfo_id()) or window.winfo_id()
        shell32.DragAcceptFiles(hwnd, True)
        old = [None]

        def proc(h, msg, wp, lp):
            if msg == WM_DROPFILES:
                try:
                    n = shell32.DragQueryFileW(wp, 0xFFFFFFFF, None, 0)
                    files = []
                    for i in range(n):
                        buf = ctypes.create_unicode_buffer(1024)
                        shell32.DragQueryFileW(wp, i, buf, 1024)
                        files.append(buf.value)
                    pt = w.POINT()
                    shell32.DragQueryPoint(wp, ctypes.byref(pt))
                    window.after(1, lambda: callback(files, pt.x, pt.y))
                finally:
                    shell32.DragFinish(wp)
                return 0
            return user32.CallWindowProcW(old[0], h, msg, wp, lp)

        cb = WNDPROC(proc)
        window._dnd_cb = cb                       # держим ссылку, иначе сборщик мусора уничтожит обработчик
        old[0] = user32.SetWindowLongPtrW(hwnd, GWL_WNDPROC, ctypes.cast(cb, ctypes.c_void_p))
        return True
    except Exception:
        return False
