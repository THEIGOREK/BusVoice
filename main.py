import os, sys, traceback


def _crash(text):
    """Любая ошибка запуска — в окно и в файл crash.log рядом с программой."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "crash.log"), "w", encoding="utf-8") as f:
            f.write(text)
    except Exception:
        pass
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, text[-1500:], "BUSVOICE PROJECT — ошибка", 0x10)
    except Exception:
        print(text)


def _selftest():
    """BusVoiceProject.exe --selftest: проверяет, что все части собрались в exe; результат — selftest.txt рядом с программой."""
    out = []
    for mod in ("tkinter", "PIL.Image", "edge_tts", "miniaudio", "yt_dlp", "audioop", "ssl"):
        try:
            __import__(mod)
            out.append("ok   " + mod)
        except Exception as e:
            out.append("FAIL %s: %s" % (mod, e))
    try:
        import miniaudio
        miniaudio.PlaybackDevice(output_format=miniaudio.SampleFormat.SIGNED16, nchannels=2, sample_rate=44100, backends=[miniaudio.Backend.NULL]).close()
        out.append("ok   miniaudio device")
    except Exception as e:
        out.append("FAIL miniaudio device: %s" % e)
    try:
        import yt_dlp
        yt_dlp.YoutubeDL({"quiet": True}).close()
        out.append("ok   yt_dlp " + yt_dlp.version.__version__)
    except Exception as e:
        out.append("FAIL yt_dlp object: %s" % e)
    base = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    with open(os.path.join(base, "selftest.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
        sys.exit(0)
    try:
        from app.ui import App
        App().mainloop()
    except Exception:
        _crash(traceback.format_exc())
        sys.exit(1)
