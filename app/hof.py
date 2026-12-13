"""Разбор HOF-файла OMSI: рейсы и остановки.

Структура (по тегам настоящего файла): [servicetrip] — начало рейса, [infosystem_trip] — данные рейса для
информационной системы, [infosystem_busstop_list] — число остановок и затем сами остановки, [end] — конец.
Разбор терпимый: число остановок может быть указано или нет, на остановку может приходиться несколько строк
(тогда берётся первая строка каждой группы). Запасной вариант — повторяющийся тег с названиями."""
import re
from collections import Counter

TAG = re.compile(r"^\[(.+)\]$")
HAS_LETTER = re.compile(r"[^\W\d_]", re.UNICODE)


def _read(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1251", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("latin-1", "ignore")


def _block(lines, i):
    """Строки после тега i до следующего тега (пустые отбрасываются)."""
    out = []
    for j in range(i + 1, len(lines)):
        t = lines[j]
        if TAG.match(t):
            break
        if t:
            out.append(t)
    return out


def _stops_from_list(block):
    """Содержимое [infosystem_busstop_list]: число (если есть) + остановки."""
    n = 0
    if block and re.fullmatch(r"\d+", block[0]):
        n = int(block[0])
        block = block[1:]
    if n > 0 and len(block) >= n:
        if len(block) == n:
            return block
        if len(block) % n == 0:
            k = len(block) // n
            return block[::k]
        return block[:n]
    return [b for b in block if HAS_LETTER.search(b)]


def parse(path):
    """-> (имя_hof, [(название_рейса, [остановки]), ...]). Пустой список — формат не распознан."""
    lines = [l.strip() for l in _read(path).splitlines()]
    hof_name, trips = "", []
    cur = None                       # [название, остановки]
    for i, l in enumerate(lines):
        m = TAG.match(l)
        if not m:
            continue
        tag = m.group(1).strip().lower()
        blk = _block(lines, i)
        text = next((b for b in blk if HAS_LETTER.search(b)), "")
        if tag == "name" and not hof_name:
            hof_name = text
        elif tag in ("servicetrip", "trip", "tour"):
            cur = [text, []]
            trips.append(cur)
        elif tag == "infosystem_trip":
            if cur is None:
                cur = ["", []]
                trips.append(cur)
            if not cur[0] and text:
                cur[0] = text
        elif tag == "infosystem_busstop_list":
            if cur is None or cur[1]:
                cur = ["", []]
                trips.append(cur)
            cur[1] = _stops_from_list(blk)
        elif tag in ("station", "stop", "busstop", "haltestelle") and text:
            if cur is None:
                cur = ["", []]
                trips.append(cur)
            if text not in cur[1][-1:]:
                cur[1].append(text)
    result = []
    for k, (title, stops) in enumerate(trips):
        if not stops:
            continue
        name = title or "Рейс %d" % (k + 1)
        result.append(("%s → %s" % (name, stops[-1]), stops))
    if not result:
        result = _fallback(lines)
    return hof_name, result


def _fallback(lines):
    """Запасной разбор: тег, который повторяется и после которого идут разные названия."""
    vals = {}
    for i, l in enumerate(lines):
        m = TAG.match(l)
        if m:
            blk = _block(lines, i)
            t = next((b for b in blk if HAS_LETTER.search(b)), "")
            if t:
                vals.setdefault(m.group(1).strip().lower(), []).append(t)
    skip = {"name", "comment", "version", "description", "info", "end", "global_strings"}
    best = None
    for tag, v in vals.items():
        if tag in skip or len(v) < 2:
            continue
        if best is None or len(set(v)) > best[0]:
            best = (len(set(v)), tag, v)
    if not best:
        return []
    seen, stops = set(), []
    for x in best[2]:
        if x not in seen:
            seen.add(x)
            stops.append(x)
    return [("Все остановки [%s]" % best[1], stops)]


def tags(path, top=8):
    """Для диагностики: самые частые теги файла."""
    try:
        c = Counter(m.group(1).strip().lower() for m in (TAG.match(l.strip()) for l in _read(path).splitlines()) if m)
        return [t for t, _ in c.most_common(top)]
    except Exception:
        return []
