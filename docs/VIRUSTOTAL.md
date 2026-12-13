# 🛡 Проверка на вирусы (VirusTotal)

Каждый опубликованный релиз BusVoiceProject.exe автоматически отправляется на [VirusTotal](https://www.virustotal.com) (70+ антивирусных движков) через GitHub Actions. Нажмите на версию, чтобы открыть отчёт VirusTotal и сверить хеш SHA-256 со своим файлом.

| Версия | Файл | Результат | Проверено | SHA-256 |
|---|---|---|---|---|
| [**0.5.1**](https://www.virustotal.com/gui/file/e713cedbb983b58c20835edcc0aba591a71cd981d9ec19f55c47a0def76f1649) | BusVoiceProject.exe | ⚠️ 3 + 0 (3/68) | 2026-12-13 12:54 UTC | e713cedbb983b58c… |

## Как проверить самому

1. Скачайте BusVoiceProject.exe и посчитайте SHA-256 командой Get-FileHash .\BusVoiceProject.exe -Algorithm SHA256.
2. Откройте ссылку нужной версии в таблице — хеш на странице VirusTotal должен совпасть.
3. Исходный код проверки: [vt_scan.py](../.github/scripts/vt_scan.py), workflow: [virustotal.yml](../.github/workflows/virustotal.yml).

> Единичные срабатывания малоизвестных антивирусов на упакованные программы (в том числе на Python-приложения) бывают ложными. Если вы видите срабатывание — напишите в Issues, разберёмся.
