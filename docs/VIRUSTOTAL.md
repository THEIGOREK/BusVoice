# 🛡 Проверка файлов BusVoice PROJECT — VirusTotal

Каждый опубликованный бинарный файл релиза (EXE, ZIP, MSI и MSIX) проверяется через [VirusTotal](https://www.virustotal.com). После завершения анализа результат, дата проверки и SHA-256 добавляются в таблицу на главной странице проекта и в историю ниже.

> **Malicious + Suspicious** — количество движков, отметивших файл как вредоносный или подозрительный. Это индикатор для дополнительной проверки, а не самостоятельное доказательство заражения.

<!-- VT_REPORT_START -->
| Релиз | Файл | Результат VirusTotal | Проверено | SHA-256 |
|---|---|---:|---|---|
| [**v0.5.1**](https://github.com/THEIGOREK/BusVoice-Project/releases/tag/v0.5.1) | [BusVoiceProject.exe](https://github.com/THEIGOREK/BusVoice-Project/releases/download/v0.5.1/BusVoiceProject.exe) | ⚠️ **3 + 0** (3/68) | 2026-12-13 12:54 UTC | [e713cedbb983b58c…](https://www.virustotal.com/gui/file/e713cedbb983b58c20835edcc0aba591a71cd981d9ec19f55c47a0def76f1649) |
<!-- VT_REPORT_END -->

## Как проверить файл самостоятельно

1. Скачайте файл из соответствующего [релиза](https://github.com/THEIGOREK/BusVoice-Project/releases).
2. Посчитайте SHA-256 в Windows PowerShell: `Get-FileHash .\BusVoiceProject.exe -Algorithm SHA256`.
3. Сравните хеш с таблицей и откройте ссылку VirusTotal для подробного отчёта.

## Автоматическое обновление истории

Workflow [VirusTotal scan](../.github/workflows/virustotal.yml) запускается при публикации нового релиза. Он проверяет все поддерживаемые бинарные файлы в Assets и обновляет таблицы в README на трёх языках и эту страницу истории.

Для работы workflow в настройках **BusVoice-Project → Settings → Secrets and variables → Actions** должен быть добавлен секрет с именем `VIRUSTOTAL_API_KEY`.

<!-- VT_DATA_START
[
  {
    "tag": "v0.5.1",
    "name": "BusVoiceProject.exe",
    "version": "0.5.1",
    "malicious": 3,
    "suspicious": 0,
    "engines": 68,
    "checked": "2026-12-13 12:54 UTC",
    "sha256": "e713cedbb983b58c20835edcc0aba591a71cd981d9ec19f55c47a0def76f1649",
    "release_url": "https://github.com/THEIGOREK/BusVoice-Project/releases/tag/v0.5.1",
    "asset_url": "https://github.com/THEIGOREK/BusVoice-Project/releases/download/v0.5.1/BusVoiceProject.exe",
    "report_url": "https://www.virustotal.com/gui/file/e713cedbb983b58c20835edcc0aba591a71cd981d9ec19f55c47a0def76f1649"
  }
]
VT_DATA_END -->
