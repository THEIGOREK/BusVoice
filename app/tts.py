"""Голос для остановок без MP3: нейроголоса Microsoft (пакет edge-tts, кэш на диске) или голос Windows (запасной)."""
import hashlib
import os
import subprocess
import sys

from . import store

CACHE_DIR = os.path.join(store.DIR, "tts_cache")

# Нейроголоса (язык интерфейса -> [(код голоса, подпись)])
VOICES = {
    "ru": [("ru-RU-DmitryNeural", "Дмитрий — мужской"), ("ru-RU-SvetlanaNeural", "Светлана — женский"),
           ("ru-RU-DariyaNeural", "Дарья — женский")],
    "uk": [("uk-UA-OstapNeural", "Остап — чоловічий"), ("uk-UA-PolinaNeural", "Поліна — жіночий")],
    "en": [("en-US-GuyNeural", "Guy — male"), ("en-US-JennyNeural", "Jenny — female"),
           ("en-GB-RyanNeural", "Ryan (UK) — male"), ("en-GB-SoniaNeural", "Sonia (UK) — female")],
}
SAMPLE = {"ru": "Следующая остановка — Центральный рынок", "uk": "Наступна зупинка — Центральний ринок",
          "en": "Next stop — Central Market"}


LAST_ERROR = ""          # последняя причина, почему нейроголос не заработал (для понятного сообщения)
_MALE = {"ru-RU-DmitryNeural", "uk-UA-OstapNeural", "en-US-GuyNeural", "en-GB-RyanNeural"}


def gender_of(code):
    """Мужской/женский голос — чтобы запасной голос Windows совпадал по полу с выбранным нейроголосом."""
    return "Male" if code in _MALE else "Female"


LOG = os.path.join(store.DIR, "tts_error.log")


def _log(msg):
    try:
        os.makedirs(store.DIR, exist_ok=True)
        import time
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s  %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
    except Exception:
        pass


def reason():
    """Короткая причина последней неудачи нейроголоса."""
    e = LAST_ERROR or ""
    if not e:
        return "нет ответа"
    low = e.lower()
    if "403" in low or "handshake" in low or "invalid response status" in low:
        return "сервер отклонил запрос — обновите edge-tts кнопкой «Голос Windows»"
    if "no module" in low or "edge_tts" in low and "import" in low:
        return "не установлен пакет edge-tts"
    if "timeout" in low or "timed out" in low:
        return "нет ответа от сервера (таймаут)"
    if "getaddrinfo" in low or "connect" in low or "ssl" in low or "network" in low:
        return "нет соединения с сервером Microsoft"
    return e[:110]


def voice_label(lang, code):
    for c, lab in VOICES.get(lang, []):
        if c == code:
            return lab
    return VOICES.get(lang, [("", "")])[0][1]


def edge_available():
    try:
        import edge_tts  # noqa: F401
        return True
    except Exception:
        return False


def install_edge(done):
    """Кнопка «Голос Windows»: ставит/обновляет edge-tts (pip) и проверяет, отвечает ли сервер Microsoft.
    done(ok, подробность)."""
    import threading

    def work():
        ok, detail = False, ""
        try:
            if not getattr(sys, "frozen", False):
                r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "--upgrade", "--disable-pip-version-check", "edge-tts"],
                                   capture_output=True, timeout=600, text=True, errors="replace",
                                   creationflags=0x08000000 if sys.platform == "win32" else 0)
                if r.returncode != 0:
                    detail = "pip: " + ((r.stderr or r.stdout or "").strip().splitlines() or ["ошибка"])[-1][:110]
                    _log("pip failed: " + (r.stderr or r.stdout or "")[-600:])
                try:
                    import importlib
                    import site
                    site.addsitedir(site.getusersitepackages())
                    importlib.invalidate_caches()
                except Exception:
                    pass
            if not edge_available():
                detail = detail or "пакет edge-tts не установился"
            else:
                # пакет есть — проверяем сам сервер Microsoft
                p = synth_edge("Проверка связи", "ru-RU-DmitryNeural", timeout=10)
                ok = p is not None
                if not ok:
                    detail = reason()
        except Exception as e:
            detail = "%s: %s" % (type(e).__name__, e)
            _log("install: " + detail)
        done(ok, detail)

    threading.Thread(target=work, daemon=True).start()


_lock_cache = {}


def cached_path(text, voice):
    return os.path.join(CACHE_DIR, hashlib.sha1((voice + "|" + text).encode("utf-8")).hexdigest() + ".mp3")


def is_cached(text, voice):
    p = cached_path(text, voice)
    return os.path.isfile(p) and os.path.getsize(p) > 500


def synth_edge(text, voice, timeout=15):
    """Синтез нейроголосом в mp3. Результат кэшируется на диске (повторно — мгновенно, без интернета).
    Возвращает путь к файлу или None; причина неудачи — в tts.LAST_ERROR."""
    global LAST_ERROR
    try:
        import asyncio
        import edge_tts
    except Exception as e:
        LAST_ERROR = "No module edge_tts: %s" % e
        return None
    path = cached_path(text, voice)
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        if os.path.isfile(path) and os.path.getsize(path) > 500:
            return path
        tmp = path + ".part"

        async def run():
            try:
                com = edge_tts.Communicate(text, voice, connect_timeout=8, receive_timeout=timeout)
            except TypeError:                                  # старая версия edge-tts без таймаутов
                com = edge_tts.Communicate(text, voice)
            await asyncio.wait_for(com.save(tmp), timeout + 8)

        asyncio.run(run())
        if os.path.isfile(tmp) and os.path.getsize(tmp) > 500:
            os.replace(tmp, path)
            LAST_ERROR = ""
            return path
        LAST_ERROR = "empty audio"
    except Exception as e:
        LAST_ERROR = "%s: %s" % (type(e).__name__, e)
        _log("synth %s: %s" % (voice, LAST_ERROR))
    try:
        if os.path.isfile(path + ".part"):
            os.remove(path + ".part")
    except Exception:
        pass
    return None


def prefetch(texts, voice):
    """Заранее синтезирует фразы в фоне (в кэш), чтобы при озвучке не было задержки."""
    import threading
    todo = [t for t in dict.fromkeys(texts) if t and not is_cached(t, voice)]
    if not todo or not edge_available():
        return

    def work():
        for t in todo:
            if synth_edge(t, voice) is None:
                break                                     # нет сети/сервер недоступен — не долбим дальше

    threading.Thread(target=work, daemon=True).start()


def speak_proc(text, lang="ru", volume=80, gender="Male"):
    """Запасной вариант: голос Windows (System.Speech). Возвращает процесс (можно ждать/убить) или None."""
    if sys.platform != "win32" or not (text or "").strip():
        return None
    env = dict(os.environ, BVP_SPEAK=text, BVP_VOL=str(int(volume)), BVP_CULT=lang, BVP_GENDER=gender)
    script = ("Add-Type -AssemblyName System.Speech;"
              "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
              "$s.Volume = [int]$env:BVP_VOL;"
              "try { $s.SelectVoiceByHints([System.Enum]::Parse([System.Speech.Synthesis.VoiceGender], $env:BVP_GENDER), "
              "[System.Speech.Synthesis.VoiceAge]::NotSet, 0, [System.Globalization.CultureInfo]::GetCultureInfo($env:BVP_CULT)) } catch {"
              "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like ($env:BVP_CULT + '*') } | Select-Object -First 1;"
              "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) } };"
              "$s.Speak($env:BVP_SPEAK)")
    try:
        return subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], env=env,
                                creationflags=0x08000000, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        return None


# --- совместимость со старым простым интерфейсом
_proc = None


def stop():
    global _proc
    try:
        if _proc and _proc.poll() is None:
            _proc.kill()
    except Exception:
        pass
    _proc = None


def speak(text, lang="ru", volume=80):
    global _proc
    stop()
    _proc = speak_proc(text, lang, volume)
    return _proc is not None
