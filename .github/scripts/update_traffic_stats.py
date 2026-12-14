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
updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

blocks = {
    "README.md": (
        "| **Показатель** | **За последние 14 дней** | **Уникальные** |\\n"
        "|:---|---:|---:|\\n"
        f"| 👀 Просмотры страницы проекта | **{views:,}** | **{unique_views:,}** посетителей |\\n"
        f"| 🔁 Клонирования исходного кода | **{clones:,}** | **{unique_clones:,}** клонирований |\\n\\n"
        f"<sub>Просмотры — открытия страницы репозитория; клонирования — копирования исходного кода через Git, а не скачивания EXE. Данные GitHub обновляются ежедневно. Обновлено: {updated} UTC.</sub>"
    ),
    "README.en.md": (
        "| **Metric** | **Last 14 days** | **Unique** |\\n"
        "|:---|---:|---:|\\n"
        f"| 👀 Repository page views | **{views:,}** | **{unique_views:,}** visitors |\\n"
        f"| 🔁 Source code clones | **{clones:,}** | **{unique_clones:,}** cloners |\\n\\n"
        f"<sub>Views are visits to the repository page; clones are copies of the source code via Git, not EXE downloads. GitHub data is refreshed daily. Updated: {updated} UTC.</sub>"
    ),
    "README.uk.md": (
        "| **Показник** | **За останні 14 днів** | **Унікальні** |\\n"
        "|:---|---:|---:|\\n"
        f"| 👀 Перегляди сторінки проєкту | **{views:,}** | **{unique_views:,}** відвідувачів |\\n"
        f"| 🔁 Клонування вихідного коду | **{clones:,}** | **{unique_clones:,}** клонувань |\\n\\n"
        f"<sub>Перегляди — відкриття сторінки репозиторію; клонування — копіювання вихідного коду через Git, а не завантаження EXE. Дані GitHub оновлюються щодня. Оновлено: {updated} UTC.</sub>"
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
