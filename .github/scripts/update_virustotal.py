#!/usr/bin/env python3
"""Scan every binary asset in a GitHub release and refresh VirusTotal tables."""
import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
REPO = os.environ["GITHUB_REPOSITORY"]
TAG = os.environ.get("RELEASE_TAG", "").strip()
SCAN_ALL = os.environ.get("SCAN_ALL_RELEASES", "").lower() == "true"
GH_TOKEN = os.environ.get("GITHUB_TOKEN", "")
VT_KEY = os.environ.get("VIRUSTOTAL_API_KEY") or os.environ.get("VT_API_KEY", "")
if not TAG and not SCAN_ALL:
    raise SystemExit("Missing release tag. Set SCAN_ALL_RELEASES=true to scan all published releases.")
if not VT_KEY:
    raise SystemExit("Add the VIRUSTOTAL_API_KEY Actions secret to this repository.")

GH = "https://api.github.com"
VT = "https://www.virustotal.com/api/v3"
gh = requests.Session()
gh.headers.update({"Accept": "application/vnd.github+json", "Authorization": "Bearer " + GH_TOKEN})
vt = requests.Session()
vt.headers.update({"x-apikey": VT_KEY})

def vt_request(method, url, **kwargs):
    response = vt.request(method, url, timeout=240, **kwargs)
    if response.status_code >= 400:
        raise RuntimeError("VirusTotal HTTP " + str(response.status_code) + ": " + response.text[:500])
    return response.json()

if SCAN_ALL:
    release_response = gh.get(f"{GH}/repos/{REPO}/releases?per_page=100", timeout=60)
    release_response.raise_for_status()
    releases = [r for r in release_response.json() if not r.get("draft", False)]
else:
    release_response = gh.get(f"{GH}/repos/{REPO}/releases/tags/{TAG}", timeout=60)
    release_response.raise_for_status()
    releases = [release_response.json()]

if not releases:
    raise SystemExit("No published releases found.")



def scan(asset, release):
    name = asset["name"]
    release_url = release["html_url"]
    tmp = ROOT / ".virustotal-upload.tmp"
    response = requests.get(asset["browser_download_url"], stream=True, timeout=240)
    response.raise_for_status()
    hasher = hashlib.sha256()
    size = 0
    with tmp.open("wb") as target:
        for chunk in response.iter_content(1024 * 1024):
            if chunk:
                hasher.update(chunk)
                target.write(chunk)
                size += len(chunk)
    sha = hasher.hexdigest()
    file_url = VT + "/files/" + sha
    found = vt.get(file_url, timeout=90)
    analysis_id = None
    if found.status_code == 200:
        report = found.json()
    elif found.status_code == 404:
        endpoint = VT + "/files"
        if size > 32 * 1024 * 1024:
            endpoint = vt_request("GET", VT + "/files/upload_url")["data"]
        with tmp.open("rb") as source:
            queued = vt_request("POST", endpoint, files={"file": (name, source)})
        analysis_id = queued["data"]["id"]
        report = None
    else:
        raise RuntimeError("VirusTotal lookup failed: " + found.text[:500])

    if analysis_id:
        for _ in range(90):
            analysis = vt_request("GET", VT + "/analyses/" + analysis_id)["data"]["attributes"]
            if analysis.get("status") == "completed":
                break
            time.sleep(10)
        else:
            raise RuntimeError("Analysis timed out for " + name)
        report = None
        for _ in range(12):
            indexed = vt.get(file_url, timeout=90)
            if indexed.status_code == 200:
                report = indexed.json()
                break
            if indexed.status_code != 404:
                raise RuntimeError("VirusTotal report lookup failed: " + indexed.text[:500])
            time.sleep(5)
        if report is None:
            raise RuntimeError("VirusTotal analysis completed but the file report is not indexed yet: " + name)

    tmp.unlink(missing_ok=True)
    stats = report.get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
    if not stats and analysis_id:
        stats = analysis.get("stats", {})
    total = sum(v for v in stats.values() if isinstance(v, int))
    if total < 1:
        raise RuntimeError("VirusTotal returned no engine statistics for " + name)
    return {
        "tag": TAG,
        "version": TAG.lstrip("v"),
        "name": name,
        "size": size,
        "malicious": int(stats.get("malicious", 0)),
        "suspicious": int(stats.get("suspicious", 0)),
        "engines": total,
        "checked": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "sha256": sha,
        "release_url": release_url,
        "asset_url": asset["browser_download_url"],
        "report_url": "https://www.virustotal.com/gui/file/" + sha,
    }

def load_records(text):
    match = re.search(r"<!-- VT_DATA_START\s*(.*?)\s*VT_DATA_END -->", text, re.S)
    if not match:
        return []
    return json.loads(match.group(1))

def table(records, lang):
    labels = {
        "ru": ("Релиз", "Файл", "Результат VirusTotal", "Проверено", "Отчёт"),
        "en": ("Release", "File", "VirusTotal result", "Scanned", "Report"),
        "uk": ("Реліз", "Файл", "Результат VirusTotal", "Перевірено", "Звіт"),
    }[lang]
    rows = ["| " + " | ".join(labels[:4] + ("SHA-256",)) + " |", "|---|---|---:|---|---|"]
    for row in sorted(records, key=lambda x: (x.get("tag", ""), x.get("name", "")), reverse=True):
        detected = row["malicious"] + row["suspicious"]
        if row["malicious"] > 0:
            indicator = "🔴"
        elif row["suspicious"] > 0:
            indicator = "🟡"
        else:
            indicator = "🟢"
        result = f"{indicator} **{row['malicious']} + {row['suspicious']}** ({detected}/{row['engines']})"
        rows.append(
            f"| [{row['tag']}]({row['release_url']}) "
            f"| [{row['name']}]({row['asset_url']}) "
            f"| {result} · [{labels[4]}]({row['report_url']}) "
            f"| {row['checked']} "
            f"| [{row['sha256'][:18]}…]({row['report_url']}) |"
        )
    legends = {
        "ru": "🟢 0 обнаружений · 🟡 Есть подозрительные результаты · 🔴 Есть обнаружения угроз. Результаты антивирусных движков не являются окончательным доказательством заражения; возможны ложные срабатывания.",
        "en": "🟢 0 detections · 🟡 Suspicious results · 🔴 Malicious detections. Antivirus engine results are not definitive proof of infection; false positives are possible.",
        "uk": "🟢 0 виявлень · 🟡 Є підозрілі результати · 🔴 Є виявлення загроз. Результати антивірусних рушіїв не є остаточним доказом зараження; можливі хибні спрацювання.",
    }
    history_link = {"ru": "[Полная история проверок и инструкции](docs/VIRUSTOTAL.md)", "en": "[Full scan history and instructions](docs/VIRUSTOTAL.md)", "uk": "[Повна історія перевірок та інструкції](docs/VIRUSTOTAL.md)"}[lang]
    return "\n".join(rows) + "\n\n" + legends[lang] + "\n\n" + history_link

def replace_block(text, start, end, body):
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    result, count = pattern.subn(lambda _: start + "\n" + body + "\n" + end, text, count=1)
    if count != 1:
        raise RuntimeError("Missing README/history markers: " + start)
    return result

history_path = ROOT / "docs" / "VIRUSTOTAL.md"
history = history_path.read_text(encoding="utf-8")
records = load_records(history)
scanned = []
errors = []
for release in releases:
  release_tag = release["tag_name"]
  TAG = release_tag
  for asset in release.get("assets", []):
    try:
        item = scan(asset, release)
        records = [r for r in records if not (r.get("tag") == item["tag"] and r.get("name") == item["name"])]
        records.append(item)
        scanned.append(item)
        print("Scanned " + release_tag + "/" + asset["name"] + ": " + str(item["malicious"]) + " malicious, " + str(item["suspicious"]) + " suspicious")
    except Exception as exc:
        errors.append(release_tag + "/" + asset["name"] + ": " + str(exc))
        print("::error::" + release_tag + "/" + asset["name"] + ": " + str(exc))

if not scanned:
    raise SystemExit("No files were successfully scanned. " + " | ".join(errors))

history = replace_block(history, "<!-- VT_REPORT_START -->", "<!-- VT_REPORT_END -->", table(records, "ru"))
data_marker = "<!-- VT_DATA_START\n" + json.dumps(records, ensure_ascii=False, indent=2) + "\nVT_DATA_END -->"
history, count = re.subn(r"<!-- VT_DATA_START.*?VT_DATA_END -->", lambda _: data_marker, history, count=1, flags=re.S)
if count != 1:
    history += "\n\n" + data_marker + "\n"
history_path.write_text(history, encoding="utf-8")

for filename, lang in [("README.md", "ru"), ("README.en.md", "en"), ("README.uk.md", "uk")]:
    path = ROOT / filename
    content = path.read_text(encoding="utf-8")
    content = replace_block(content, "<!-- VT_REPORT_START -->", "<!-- VT_REPORT_END -->", table(records, lang))
    path.write_text(content, encoding="utf-8")

print(f"Updated {len(scanned)} release asset(s); {len(records)} VirusTotal record(s) now listed.")
if errors:
    raise SystemExit("Some files could not be scanned: " + " | ".join(errors))
