import copy
import json
import os

_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "BusVoiceProject")
_FILE = os.path.join(_DIR, "settings.json")

HOTKEY_DEFAULTS = {
    "next": "alt+5", "prev": "alt+2", "next_line": "alt+decimal", "random": "alt+0", "stop": "alt+enter",
    "music_next": "alt+6", "music_prev": "alt+4", "music_up": "alt+9", "music_down": "alt+3",
    "music_pause": "alt+7", "music_zone": "alt+8",
}
HOTKEY_ORDER = ["next", "prev", "next_line", "random", "stop", "music_next", "music_prev", "music_up",
                "music_down", "music_pause", "music_zone"]

DEFAULTS = {
    "volume": 80, "pause": 0.0,
    "autostart_next": True, "show_progress": True,
    "lang": "ru", "plugins_folder": "", "telemetry": True,
    "notify_sounds": True, "bg_anim": 1,        # 0 — выкл, 1 — лёгкая
    "update_done": None,                          # {"version", "notes"} — показать «Обновление установлено» после перезапуска
    # поведение озвучки
    "play_next": True, "play_prev": True, "play_terminus": True, "play_signal": True,
    "interrupt": True, "topmost": False, "speak_missing": True, "mini_panel": True,
    "file_next": "", "file_terminus": "",
    # голос озвучки
    "tts_lang": "ru",
    "tts_voice": {"ru": "ru-RU-DmitryNeural", "uk": "uk-UA-OstapNeural", "en": "en-US-GuyNeural"},
    # горячие клавиши
    "hotkeys": dict(HOTKEY_DEFAULTS),
    # тема оформления
    "m_volume": 80, "theme_mode": "season", "theme_readable": True      # theme_mode: season / standard / holiday,
}


def load():
    data = copy.deepcopy(DEFAULTS)
    try:
        with open(_FILE, encoding="utf-8") as f:
            saved = json.load(f)
        for k, v in saved.items():
            if isinstance(data.get(k), dict) and isinstance(v, dict):
                data[k].update(v)                 # вложенные словари (голоса, хоткеи) сливаем
            else:
                data[k] = v
    except Exception:
        pass
    if "theme_mode" not in data:                 # перенос со старых настроек (сезонная/праздничная тема были в «Настройках»)
        data["theme_mode"] = "holiday" if data.get("theme_holiday") else ("season" if data.get("theme_season", True) else "standard")
    for k in ("theme_season", "theme_holiday"):
        data.pop(k, None)
    if int(data.get("bg_anim", 1)) > 1:        # режим «Полная» убран — переводим на «Лёгкую»
        data["bg_anim"] = 1
    return data


def save(data):
    try:
        os.makedirs(_DIR, exist_ok=True)
        with open(_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
