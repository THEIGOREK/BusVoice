"""Живая связь с openOMSI: читает %USERPROFILE%\\.openomsi\\telemetry.json (игра сама пишет его ~2 раза в секунду,
но ТОЛЬКО пока этот файл существует — поэтому программа создаёт пустой файл) и сообщает о событиях рейса:

  "arrive" — автобус остановился на остановке (at_stop стал true): «Остановка — Название»
  "next"   — автобус отъехал, следующая остановка сменилась: «Следующая остановка — Название»
  "start"  — начало рейса (после смены рейса/линии)

Формат файла: docs/PLUGINS.md в репозитории openOMSI, раздел «The telemetry file»."""
import json
import os
import threading
import time

FILE = os.path.join(os.path.expanduser("~"), ".openomsi", "telemetry.json")
STALE = 6.0            # секунд: если "updated" не двигается — игра закрыта


def ensure_file():
    """Создать пустой telemetry.json (игра начинает писать в него сама). Возвращает True, если файл есть."""
    try:
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        if not os.path.isfile(FILE):
            with open(FILE, "w", encoding="utf-8") as f:
                f.write("")
        return True
    except Exception:
        return False


def read():
    """Один раз прочитать файл. Возвращает dict или None (нет файла / пусто / не успел записаться)."""
    try:
        with open(FILE, encoding="utf-8") as f:
            raw = f.read()
        if not raw.strip():
            return None
        return json.loads(raw)
    except Exception:
        return None


def summarize(d):
    """Из сырых данных — то, что нужно озвучке: dict(live, paused, line, terminus, trip, stops, next_id, next_name, index, at_stop, last)."""
    out = dict(live=False, paused=False, duty=False, line="", terminus="", trip=None, stops=[], next_id=None,
               next_name="", index=None, at_stop=False, last=False, speed=0.0)
    if not isinstance(d, dict):
        return out
    try:
        upd = float(d.get("updated") or 0)
    except Exception:
        upd = 0.0
    out["live"] = upd > 0 and abs(time.time() - upd) < STALE
    out["paused"] = bool(d.get("paused"))
    pl = d.get("player") or {}
    try:
        out["speed"] = float(pl.get("speed_kmh") or 0)
    except Exception:
        pass
    duty = d.get("duty")
    if not isinstance(duty, dict):
        return out
    out["duty"] = True
    out["line"] = str(duty.get("line") or "")
    out["terminus"] = str(duty.get("terminus") or "")
    out["trip"] = (duty.get("trip"), duty.get("tour"), duty.get("trip_index"))
    stops = [s for s in (duty.get("stops") or []) if isinstance(s, dict)]
    out["stops"] = [str(s.get("name") or "") for s in stops]
    out["next_id"] = duty.get("next_stop_id")
    out["next_name"] = str(duty.get("next_stop_name") or "")
    idx = duty.get("next_stop_index")
    out["index"] = idx if isinstance(idx, int) else None
    out["at_stop"] = bool(duty.get("at_stop"))
    last = False
    if stops:
        lid = stops[-1].get("object_id")
        if out["next_id"] is not None and lid is not None and str(lid) == str(out["next_id"]):
            last = True
        elif out["next_name"] and out["next_name"] == out["stops"][-1] and len(stops) > 1 and out["index"] in (len(stops) - 1, len(stops)):
            last = True
    out["last"] = last
    return out


class Telemetry:
    """Фоновый опрос файла. on_event(kind, info) вызывается из потока — передавать в главный поток через очередь."""

    def __init__(self, on_event, on_status=None):
        self.on_event, self.on_status = on_event, on_status
        self.enabled = False
        self._stop = threading.Event()
        self._prev = None
        self._trip = None
        self._status = None
        self._th = None

    def start(self):
        if self._th is None:
            self._th = threading.Thread(target=self._run, daemon=True)
            self._th.start()

    def set_enabled(self, on):
        self.enabled = bool(on)
        self._prev = None
        if on:
            ensure_file()

    def _emit_status(self, st):
        if st != self._status:
            self._status = st
            if self.on_status:
                try:
                    self.on_status(st)
                except Exception:
                    pass

    def _run(self):
        while not self._stop.is_set():
            time.sleep(0.35)
            if not self.enabled:
                continue
            try:
                self._tick()
            except Exception:
                pass

    def _tick(self):
        ensure_file()
        s = summarize(read())
        if not s["live"]:
            self._prev = None
            return self._emit_status(dict(state="waiting"))
        self._emit_status(dict(state="live" if s["duty"] else "noduty", next=s["next_name"], line=s["line"], terminus=s["terminus"]))
        if not s["duty"] or s["paused"]:
            if not s["duty"]:
                self._prev = None
            return
        prev, self._prev = self._prev, s
        if prev is None:                       # первый кадр — запоминаем состояние, ничего не объявляем
            self._trip = s["trip"]
            return
        if s["trip"] != self._trip:            # новый рейс
            self._trip = s["trip"]
            if s["next_name"] and not s["at_stop"]:
                self.on_event("next", s)
            return
        if s["at_stop"] and not prev["at_stop"] and s["next_name"]:
            return self.on_event("arrive", s)
        changed = (s["next_id"], s["next_name"], s["index"]) != (prev["next_id"], prev["next_name"], prev["index"])
        if changed and s["next_name"] and not s["at_stop"]:
            self.on_event("next", s)
