#!/usr/bin/env python3
"""Отправляет новую сборку BusVoiceProject.exe в VirusTotal и обновляет страницу docs/VIRUSTOTAL.md."""
import hashlib, json, os, sys, time, uuid, datetime, urllib.request

KEY = os.environ.get("VT_API_KEY", "").strip()
API = "https://www.virustotal.com/api/v3"
FILES = ["BusVoiceProject.exe"]
HIST = "docs/virustotal/history.json"
PAGE = "docs/VIRUSTOTAL.md"
README = "README.md"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def req(method, url, data=None, headers=None):
    h = {"x-apikey": KEY, "accept": "application/json"}
    h.update(headers or {})
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(r, timeout=120) as resp:
        return json.loads(resp.read().decode())


def upload(path):
    size = os.path.getsize(path)
    url = API + "/files"
    if size > 32 * 1024 * 1024:
        url = req("GET", API + "/files/upload_url")["data"]
    boundary = uuid.uuid4().hex
    with open(path, "rb") as f:
        file_data = f.read()
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{os.path.basename(path)}\"\r\n"
            "Content-Type: application/octet-stream\r\n\r\n").encode() + file_data + f"\r\n--{boundary}--\r\n".encode()
    return req("POST", url, body, {"content-type": "multipart/form-data; boundary=" + boundary})["data"]["id"]


def wait(analysis_id):
    for _ in range(60):
        attrs = req("GET", API + "/analyses/" + analysis_id)["data"]["attributes"]
        if attrs.get("status") == "completed":
            return attrs["stats"]
        time.sleep(20)
    raise SystemExit("VirusTotal не завершил проверку вовремя")


def main():
    if not KEY:
        sys.exit("Не задан секрет VT_API_KEY (Settings → Secrets and variables → Actions)")
    ver = os.environ.get("VT_RELEASE_TAG", "").strip().removeprefix("v")
    if not ver:
        ver = open("PROJECT_VERSION", encoding="utf-8").read().strip()
    hist = json.load(open(HIST, encoding="utf-8")) if os.path.exists(HIST) else []
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    for fn in FILES:
        if not os.path.exists(fn):
            raise SystemExit(f"Файл для проверки не найден: {fn}")
        file_hash = sha256(fn)
        if any(e["sha256"] == file_hash and e.get("done") for e in hist):
            print("Уже проверено, пропускаю:", fn, file_hash)
            continue
        print("Проверяю", fn, file_hash)
        stats = wait(upload(fn))
        malicious, suspicious = stats.get("malicious", 0), stats.get("suspicious", 0)
        total = sum(stats.get(k, 0) for k in ("malicious", "suspicious", "undetected", "harmless"))
        hist = [e for e in hist if not (e["version"] == ver and e["file"] == fn)]
        hist.append({"version": ver, "file": fn, "sha256": file_hash, "malicious": malicious,
                     "suspicious": suspicious, "total": total, "date": now, "done": True})
        print(fn, "→", malicious, "вредоносных,", suspicious, "подозрительных из", total)
    json.dump(hist, open(HIST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    render(hist)


def vkey(version):
    return tuple(int(x) if x.isdigit() else 0 for x in version.split("."))


def render(hist):
    rows = sorted(hist, key=lambda e: (vkey(e["version"]), e["file"]), reverse=True)
    out = ["# 🛡 Проверка на вирусы (VirusTotal)", "",
           "Каждый опубликованный релиз BusVoiceProject.exe автоматически отправляется на [VirusTotal](https://www.virustotal.com) "
           "(70+ антивирусных движков) через GitHub Actions. Нажмите на версию, чтобы открыть отчёт VirusTotal "
           "и сверить хеш SHA-256 со своим файлом.", "",
           "| Версия | Файл | Результат | Проверено | SHA-256 |", "|---|---|---|---|---|"]
    for e in rows:
        link = "https://www.virustotal.com/gui/file/" + e["sha256"]
        result = "✅ чисто" if e["malicious"] == 0 and e["suspicious"] == 0 else f"⚠️ {e['malicious']} + {e['suspicious']}"
        out.append(f"| [**{e['version']}**]({link}) | {e['file']} | {result} ({e['malicious']}/{e['total']}) | {e['date']} | {e['sha256'][:16]}… |")
    out += ["", "## Как проверить самому", "",
            "1. Скачайте BusVoiceProject.exe и посчитайте SHA-256 командой Get-FileHash .\\BusVoiceProject.exe -Algorithm SHA256.",
            "2. Откройте ссылку нужной версии в таблице — хеш на странице VirusTotal должен совпасть.",
            "3. Исходный код проверки: [vt_scan.py](../.github/scripts/vt_scan.py), workflow: [virustotal.yml](../.github/workflows/virustotal.yml).", "",
            "> Единичные срабатывания малоизвестных антивирусов на упакованные программы (в том числе на Python-приложения) бывают ложными. "
            "Если вы видите срабатывание — напишите в Issues, разберёмся.", ""]
    open(PAGE, "w", encoding="utf-8").write("\n".join(out))
    table = "\n".join(out[out.index("| Версия | Файл | Результат | Проверено | SHA-256 |"):out.index("## Как проверить самому") - 1])
    if os.path.exists(README):
        readme = open(README, encoding="utf-8").read()
        start, end = "<!-- VT:START -->", "<!-- VT:END -->"
        if start in readme and end in readme:
            readme = readme[:readme.index(start) + len(start)] + "\n" + table + "\n" + readme[readme.index(end):]
            open(README, "w", encoding="utf-8").write(readme)


if __name__ == "__main__":
    main()
