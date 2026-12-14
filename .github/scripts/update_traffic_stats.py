#!/usr/bin/env python3
"""Refresh public README traffic counters from GitHub's private traffic API."""
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
REPO = os.environ.get("GITHUB_REPOSITORY", "THEIGOREK/BusVoice-Project")
TOKEN = os.environ.get("TRAFFIC_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
if not TOKEN:
    raise SystemExit("Missing TRAFFIC_TOKEN. Create a fine-grained PAT with Administration: Read for this repository and save it as the TRAFFIC_TOKEN Actions secret.")

session = requests.Session()
session.headers.update({
    "Accept": "application/vnd.github+json",
    "Authorization": "Bearer " + TOKEN,
    "X-GitHub-Api-Version": "2022-11-28",
})

def get_metric(name):
    url = f"https://api.github.com/repos/{REPO}/traffic/{name}"
    response = session.get(url, timeout=30)
    if response.status_code == 403:
        raise SystemExit(
            "GitHub denied access to repository traffic. The TRAFFIC_TOKEN secret must contain a fine-grained personal access token "
            "with repository access to this repo and Administration: Read permission."
        )
    response.raise_for_status()
    data = response.json()
    return int(data.get("count", 0)), int(data.get("uniques", 0))

views, unique_views = get_metric("views")
clones, unique_clones = get_metric("clones")
updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")

releases_response = session.get(f"https://api.github.com/repos/{REPO}/releases?per_page=100", timeout=30)
releases_response.raise_for_status()
releases = releases_response.json()
exe_releases = []
for release in releases:
    exe_assets = [asset for asset in release.get("assets", []) if asset.get("name", "").lower().endswith(".exe")]
    if exe_assets:
        exe_releases.append((release.get("tag_name", "release"), sum(int(asset.get("download_count", 0)) for asset in exe_assets)))
total_exe_downloads = sum(count for _, count in exe_releases)
release_breakdown_ru = " · ".join(f"{tag}: {count:,}" for tag, count in exe_releases) or "Пока нет опубликованных EXE"
release_breakdown_en = " · ".join(f"{tag}: {count:,}" for tag, count in exe_releases) or "No EXE releases yet"
release_breakdown_uk = " · ".join(f"{tag}: {count:,}" for tag, count in exe_releases) or "Поки немає опублікованих EXE"

blocks = {
    "README.md": (
        "| **Показатель** | **Значение** | **Период / подробности** |\n"
        "|:---|---:|:---|\n"
        f"| ⬇️ Скачивания EXE всего | **{total_exe_downloads:,}** | За всё время · {release_breakdown_ru} |\n"
        f"| 👀 Просмотры страницы проекта | **{views:,}** | За 14 дней · {unique_views:,} уникальных посетителей |\n"
        f"| 🔁 Клонирования исходного кода | **{clones:,}** | За 14 дней · {unique_clones:,} уникальных клонирований |\n\n"
        f"<sub>Скачивания считаются по EXE-файлам всех опубликованных релизов. Просмотры — открытия страницы репозитория; клонирования — копирования исходного кода через Git. Данные GitHub обновляются ежедневно. Обновлено: {updated} UTC.</sub>"
    ),
    "README.en.md": (
        "| **Metric** | **Value** | **Period / details** |\n"
        "|:---|---:|:---|\n"
        f"| ⬇️ Total EXE downloads | **{total_exe_downloads:,}** | All time · {release_breakdown_en} |\n"
        f"| 👀 Repository page views | **{views:,}** | Last 14 days · {unique_views:,} unique visitors |\n"
        f"| 🔁 Source code clones | **{clones:,}** | Last 14 days · {unique_clones:,} unique cloners |\n\n"
        f"<sub>Downloads count EXE assets across all published releases. Views are repository page visits; clones are copies of the source code via Git. GitHub data is refreshed daily. Updated: {updated} UTC.</sub>"
    ),
    "README.uk.md": (
        "| **Показник** | **Значення** | **Період / подробиці** |\n"
        "|:---|---:|:---|\n"
        f"| ⬇️ Завантаження EXE загалом | **{total_exe_downloads:,}** | За весь час · {release_breakdown_uk} |\n"
        f"| 👀 Перегляди сторінки проєкту | **{views:,}** | За 14 днів · {unique_views:,} унікальних відвідувачів |\n"
        f"| 🔁 Клонування вихідного коду | **{clones:,}** | За 14 днів · {unique_clones:,} унікальних клонувань |\n\n"
        f"<sub>Завантаження рахуються за EXE-файлами всіх опублікованих релізів. Перегляди — відкриття сторінки репозиторію; клонування — копіювання вихідного коду через Git. Дані GitHub оновлюються щодня. Оновлено: {updated} UTC.</sub>"
    ),
}

for filename, body in blocks.items():
    path = ROOT / filename
    text = path.read_text(encoding="utf-8")
    start = "<!-- TRAFFIC_STATS_START -->"
    end = "<!-- TRAFFIC_STATS_END -->"
    if start not in text or end not in text:
        raise SystemExit(f"Traffic markers are missing in {filename}")
    before, remainder = text.split(start, 1)
    _, after = remainder.split(end, 1)
    path.write_text(before + start + "\n" + body + "\n" + end + after, encoding="utf-8")

print(f"Updated traffic stats: {views} views ({unique_views} unique), {clones} clones ({unique_clones} unique).")
