"""Хранилище: КАРТЫ -> МАРШРУТЫ -> остановки. Файл %APPDATA%\\BusVoiceProject\\routes.json.
Игрок играет на разных картах, у каждой карты свои маршруты; озвучки остановок общие для всей карты."""
import json
import os

DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "BusVoiceProject")
FILE = os.path.join(DIR, "routes.json")
EMPTY_ROUTE = {"stops": [], "manual": {}}


class Store:
    def __init__(self, path=FILE):
        self.path = path
        self.data = {"version": 2, "map": "", "route": "", "maps": {}}
        first = not os.path.exists(path)
        self.load()
        if first and not self.data["maps"]:
            self.add_map("Карта 1")          # только при самом первом запуске
            self.add("Маршрут 1")

    # ---- файл
    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            return
        if isinstance(d.get("maps"), dict):
            self.data = {"version": 2, "map": d.get("map", ""), "route": d.get("route", ""), "maps": d["maps"]}
        elif isinstance(d.get("routes"), dict) and d["routes"]:      # старый формат: маршруты без карт
            self.data = {"version": 2, "map": "Моя карта", "route": d.get("current", ""),
                         "maps": {"Моя карта": {"routes": d["routes"]}}}
        self._fix()

    def _fix(self):
        m = self.data["maps"]
        if self.data["map"] not in m:
            self.data["map"] = next(iter(m), "")
        rs = m.get(self.data["map"], {}).get("routes", {})
        if self.data["route"] not in rs:
            self.data["route"] = next(iter(rs), "")

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)
            return True
        except Exception:
            return False

    @staticmethod
    def _unique(name, existing, default):
        name = (name or "").strip() or default
        base, n = name, 2
        while name in existing:
            name = "%s (%d)" % (base, n)
            n += 1
        return name

    # ---- карты
    @property
    def current_map(self):
        return self.data["map"]

    def map_names(self):
        return list(self.data["maps"].keys())

    def add_map(self, name):
        name = self._unique(name, self.data["maps"], "Карта")
        self.data["maps"][name] = {"routes": {}}
        self.data["map"], self.data["route"] = name, ""
        self.save()
        return name

    def delete_map(self, name=None):
        name = name or self.current_map
        self.data["maps"].pop(name, None)
        self._fix()
        self.save()

    def select_map(self, name):
        if name in self.data["maps"]:
            self.data["map"] = name
            self.data["route"] = ""
            self._fix()
            self.save()

    # ---- маршруты (внутри текущей карты)
    @property
    def current(self):
        return self.data["route"]

    def _routes(self):
        return self.data["maps"].get(self.data["map"], {}).get("routes", {})

    def names(self):
        return list(self._routes().keys())

    def route(self, name=None):
        return self._routes().get(name or self.current, EMPTY_ROUTE)

    def add(self, name):
        if not self.current_map:
            self.add_map("Карта 1")
        rs = self.data["maps"][self.current_map].setdefault("routes", {})
        name = self._unique(name, rs, "Маршрут")
        rs[name] = {"stops": [], "manual": {}}
        self.data["route"] = name
        self.save()
        return name

    def delete(self, name=None):
        name = name or self.current
        self._routes().pop(name, None)
        self._fix()
        self.save()

    def select(self, name):
        if name in self._routes():
            self.data["route"] = name
            self.save()

    # ---- остановки
    @property
    def stops(self):
        return self.route()["stops"]

    def set_stops(self, stops):
        if not self.current:
            if not any(x.strip() for x in stops):
                return
            self.add("Маршрут 1")             # начали вводить остановки без маршрута — создаём его (и карту, если нужно)
        r = self._routes()[self.current]
        r["stops"] = [s for s in (x.strip() for x in stops) if s]

    def set_manual(self, stop, path):
        if not self.current:
            return
        r = self._routes()[self.current]
        if path:
            r.setdefault("manual", {})[stop] = path
        else:
            r.setdefault("manual", {}).pop(stop, None)
