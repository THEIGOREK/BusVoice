"""Перевод списка остановок (нужен интернет). Используется бесплатный публичный сервис Google Translate."""
import json
import urllib.parse
import urllib.request

CODES = {"ru": "ru", "uk": "uk", "en": "en"}


def translate_lines(lines, target):
    """Переводит каждую строку отдельно (так точнее для названий). Бросает исключение при ошибке сети."""
    out = []
    for line in lines:
        if not line.strip():
            out.append(line)
            continue
        url = ("https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=%s&dt=t&q=%s"
               % (CODES.get(target, target), urllib.parse.quote(line)))
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode("utf-8"))
        out.append("".join(seg[0] for seg in data[0] if seg and seg[0]))
    return out
