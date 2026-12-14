# 🛡 Проверка файлов BusVoice PROJECT — VirusTotal

Каждый файл, прикреплённый к опубликованному релизу в разделе Assets, проверяется через [VirusTotal](https://www.virustotal.com). После завершения анализа результат, дата проверки и SHA-256 добавляются в таблицу на главной странице проекта и в историю ниже.

> **Malicious + Suspicious** — количество движков, отметивших файл как вредоносный или подозрительный. Это индикатор для дополнительной проверки, а не самостоятельное доказательство заражения.

<!-- VT_REPORT_START -->
| Релиз | Файл | Результат VirusTotal | Проверено | SHA-256 |
|---|---|---:|---|---|
| [v0.6.0](https://github.com/THEIGOREK/BusVoice-Project/releases/tag/v0.6.0) | [BusVoiceProject.exe](https://github.com/THEIGOREK/BusVoice-Project/releases/download/v0.6.0/BusVoiceProject.exe) | 🔴 **3 + 0** (3/73) · [Отчёт](https://www.virustotal.com/gui/file/f1618a5803c7265018ffc8f37032f5dcdd7c767815fef777bd6a07babe94d3bd) | 2026-12-14 13:28 UTC | [f1618a5803c7265018…](https://www.virustotal.com/gui/file/f1618a5803c7265018ffc8f37032f5dcdd7c767815fef777bd6a07babe94d3bd) |
| [v0.5.2](https://github.com/THEIGOREK/BusVoice-Project/releases/tag/v0.5.2) | [BusVoiceProject.exe](https://github.com/THEIGOREK/BusVoice-Project/releases/download/v0.5.2/BusVoiceProject.exe) | 🔴 **2 + 0** (2/73) · [Отчёт](https://www.virustotal.com/gui/file/71719786bbc16a0bc414c6acfa1aea60c397d989995b368ae97af2c062f948b8) | 2026-12-14 13:28 UTC | [71719786bbc16a0bc4…](https://www.virustotal.com/gui/file/71719786bbc16a0bc414c6acfa1aea60c397d989995b368ae97af2c062f948b8) |
| [v0.5.1](https://github.com/THEIGOREK/BusVoice-Project/releases/tag/v0.5.1) | [BusVoiceProject.exe](https://github.com/THEIGOREK/BusVoice-Project/releases/download/v0.5.1/BusVoiceProject.exe) | 🔴 **3 + 0** (3/73) · [Отчёт](https://www.virustotal.com/gui/file/e713cedbb983b58c20835edcc0aba591a71cd981d9ec19f55c47a0def76f1649) | 2026-12-14 13:28 UTC | [e713cedbb983b58c20…](https://www.virustotal.com/gui/file/e713cedbb983b58c20835edcc0aba591a71cd981d9ec19f55c47a0def76f1649) |

🟢 0 обнаружений · 🟡 Есть подозрительные результаты · 🔴 Есть обнаружения угроз. Результаты антивирусных движков не являются окончательным доказательством заражения; возможны ложные срабатывания.

[Полная история проверок и инструкции](docs/VIRUSTOTAL.md)
<!-- VT_REPORT_END -->

## Как проверить файл самостоятельно

1. Скачайте файл из соответствующего [релиза](https://github.com/THEIGOREK/BusVoice-Project/releases).
2. Посчитайте SHA-256 в Windows PowerShell: `Get-FileHash .\BusVoiceProject.exe -Algorithm SHA256`.
3. Сравните хеш с таблицей и откройте ссылку VirusTotal для подробного отчёта.

## Автоматическое обновление истории

Workflow [VirusTotal scan](../.github/workflows/virustotal.yml) запускается при публикации нового релиза. Он проверяет каждый файл из Assets и обновляет таблицы в README на трёх языках и эту страницу истории.

Для работы workflow в настройках **BusVoice-Project → Settings → Secrets and variables → Actions** должен быть добавлен секрет с именем `VIRUSTOTAL_API_KEY`.

<!-- VT_DATA_START
[
  {
    "tag": "v0.6.0",
    "version": "0.6.0",
    "name": "BusVoiceProject.exe",
    "size": 42460631,
    "malicious": 3,
    "suspicious": 0,
    "engines": 73,
    "checked": "2026-12-14 13:28 UTC",
    "sha256": "f1618a5803c7265018ffc8f37032f5dcdd7c767815fef777bd6a07babe94d3bd",
    "release_url": "https://github.com/THEIGOREK/BusVoice-Project/releases/tag/v0.6.0",
    "asset_url": "https://github.com/THEIGOREK/BusVoice-Project/releases/download/v0.6.0/BusVoiceProject.exe",
    "report_url": "https://www.virustotal.com/gui/file/f1618a5803c7265018ffc8f37032f5dcdd7c767815fef777bd6a07babe94d3bd"
  },
  {
    "tag": "v0.5.2",
    "version": "0.5.2",
    "name": "BusVoiceProject.exe",
    "size": 38176161,
    "malicious": 2,
    "suspicious": 0,
    "engines": 73,
    "checked": "2026-12-14 13:28 UTC",
    "sha256": "71719786bbc16a0bc414c6acfa1aea60c397d989995b368ae97af2c062f948b8",
    "release_url": "https://github.com/THEIGOREK/BusVoice-Project/releases/tag/v0.5.2",
    "asset_url": "https://github.com/THEIGOREK/BusVoice-Project/releases/download/v0.5.2/BusVoiceProject.exe",
    "report_url": "https://www.virustotal.com/gui/file/71719786bbc16a0bc414c6acfa1aea60c397d989995b368ae97af2c062f948b8"
  },
  {
    "tag": "v0.5.1",
    "version": "0.5.1",
    "name": "BusVoiceProject.exe",
    "size": 42427699,
    "malicious": 3,
    "suspicious": 0,
    "engines": 73,
    "checked": "2026-12-14 13:28 UTC",
    "sha256": "e713cedbb983b58c20835edcc0aba591a71cd981d9ec19f55c47a0def76f1649",
    "release_url": "https://github.com/THEIGOREK/BusVoice-Project/releases/tag/v0.5.1",
    "asset_url": "https://github.com/THEIGOREK/BusVoice-Project/releases/download/v0.5.1/BusVoiceProject.exe",
    "report_url": "https://www.virustotal.com/gui/file/e713cedbb983b58c20835edcc0aba591a71cd981d9ec19f55c47a0def76f1649"
  }
]
VT_DATA_END -->
