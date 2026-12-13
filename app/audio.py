"""Озвучки остановок: поиск файлов по названию остановки.
Источники (по приоритету): вручную -> папка КАРТЫ (общая для всех маршрутов карты) -> общая папка («общие»)."""
import os
import re
import shutil
import zipfile
from . import store

EXT = (".mp3", ".wav", ".ogg")
COMMON_DIR = os.path.join(store.DIR, "audio", "common")
MAPS_DIR = os.path.join(store.DIR, "audio", "maps")


def norm(s):
    s = s.lower().replace("ё", "е")
    return re.sub(r"[\W_]+", "", s, flags=re.UNICODE)


def safe(name):
    return re.sub(r'[<>:"/\\|?*]+', "_", name).strip() or "route"


def map_dir(map_name):
    return os.path.join(MAPS_DIR, safe(map_name))


def _index(folder):
    out = {}
    if os.path.isdir(folder):
        for fn in os.listdir(folder):
            base, ext = os.path.splitext(fn)
            if ext.lower() in EXT:
                out.setdefault(norm(base), os.path.join(folder, fn))
    return out


def resolve(stops, map_name, manual):
    """Для каждой остановки -> (статус, путь). Статус: manual / map / common / none."""
    rmap, common = _index(map_dir(map_name)), _index(COMMON_DIR)
    res = []
    for s in stops:
        m = (manual or {}).get(s)
        if m and os.path.isfile(m):
            res.append(("manual", m))
        elif norm(s) in rmap:
            res.append(("map", rmap[norm(s)]))
        elif norm(s) in common:
            res.append(("common", common[norm(s)]))
        else:
            res.append(("none", ""))
    return res


def import_files(paths, map_name):
    """Копирует mp3/wav/ogg (из файлов, папок и zip) в папку карты. Возвращает число файлов."""
    dst = map_dir(map_name)
    os.makedirs(dst, exist_ok=True)
    n = 0

    def copy_one(p):
        nonlocal n
        if os.path.splitext(p)[1].lower() in EXT:
            try:
                shutil.copy2(p, os.path.join(dst, os.path.basename(p)))
                n += 1
            except Exception:
                pass

    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for fn in files:
                    copy_one(os.path.join(root, fn))
        elif p.lower().endswith(".zip"):
            try:
                with zipfile.ZipFile(p) as z:
                    for info in z.infolist():
                        if os.path.splitext(info.filename)[1].lower() in EXT and not info.is_dir():
                            with z.open(info) as src, open(os.path.join(dst, os.path.basename(info.filename)), "wb") as out:
                                shutil.copyfileobj(src, out)
                            n += 1
            except Exception:
                pass
        else:
            copy_one(p)
    return n
