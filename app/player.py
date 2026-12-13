"""Прослушивание файлов (mp3/wav/ogg) через встроенный в Windows MCI — без сторонних библиотек."""
import sys

_alias = "bvp_preview"


def _mci(cmd):
    import ctypes
    buf = ctypes.create_unicode_buffer(256)
    ctypes.windll.winmm.mciSendStringW(cmd, buf, 255, 0)
    return buf.value


def stop():
    if sys.platform == "win32":
        try:
            _mci("stop %s" % _alias)
            _mci("close %s" % _alias)
        except Exception:
            pass


def play(path, volume=None):
    """Возвращает True, если запуск удался. volume — 0..100 (громкость программы)."""
    if sys.platform != "win32":
        return False
    try:
        stop()
        p = path.replace('"', "")
        _mci('open "%s" type mpegvideo alias %s' % (p, _alias))
        if volume is not None:
            _mci("setaudio %s volume to %d" % (_alias, max(0, min(1000, int(volume) * 10))))
        _mci("play %s" % _alias)
        return True
    except Exception:
        return False
