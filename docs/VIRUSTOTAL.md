# 🛡 Проверка на вирусы (VirusTotal)

Каждая новая сборка BusVoiceProject.exe автоматически отправляется на [VirusTotal](https://www.virustotal.com) (70+ антивирусных движков) прямо из GitHub Actions, без участия автора. Нажмите на версию, чтобы открыть отчёт VirusTotal и сверить хеш SHA-256 со своим файлом.

| Версия | Файл | Результат | Проверено | SHA-256 |
|---|---|---|---|---|

## Как проверить самому

1. Скачайте файл и посчитайте хеш: `certutil -hashfile BusVoice_Portable.zip SHA256` (Windows PowerShell: `Get-FileHash`).
2. Откройте ссылку нужной версии в таблице — хеш на странице VirusTotal должен совпасть.
3. Исходный код проверки — [`.github/scripts/vt_scan.py`](../.github/scripts/vt_scan.py), запуск — [`virustotal.yml`](../.github/workflows/virustotal.yml).

> Единичные срабатывания малоизвестных антивирусов на упакованные программы (в том числе на Python-приложения) бывают ложными. Если вы видите срабатывание — напишите в Issues, разберёмся.
