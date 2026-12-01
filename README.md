<div align="center">

<img src="docs/img/features-overview.svg" alt="BusVoice — автоинформатор остановок для openOMSI" width="100%">

# 🚌 BusVoice

### Автоинформатор, который оживляет поездки в openOMSI

Объявления остановок · нейроголоса · музыка и радио · автоматический режим

[![Скачать BusVoice](https://img.shields.io/badge/⬇_Скачать_BusVoice-17A398?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/THEIGOREK/BusVoice/releases/latest/download/BusVoice_Portable.zip)
[![Последняя версия](https://img.shields.io/github/v/release/THEIGOREK/BusVoice?style=for-the-badge&color=263746)](https://github.com/THEIGOREK/BusVoice/releases/latest)

![Windows 10/11](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6?style=flat-square&logo=windows&logoColor=white)
![5 языков](https://img.shields.io/badge/Интерфейс-5%20языков-7C5CFC?style=flat-square)
![Автообновления](https://img.shields.io/badge/Обновления-автоматические-17A398?style=flat-square)

[YouTube](https://www.youtube.com/@THEIGOREK) · [ВКонтакте](https://vk.ru/the_igorek) · [Telegram](https://t.me/the_ig0rek) · [Поддержать автора](https://dalink.to/theigorek)

</div>

---

> **BusVoice превращает обычную поездку в полноценную работу автобусного информатора.**
> Программа объявляет остановки, озвучивает названия голосом, управляет музыкой и умеет работать автоматически в openOMSI.

<div align="center">
<img src="docs/img/shot_pult.png" alt="Интерфейс пульта BusVoice" width="92%">
</div>

## ✨ Почему BusVoice?

<div align="center"><img src="docs/img/features-overview.svg" alt="Возможности BusVoice" width="100%"></div>


<table>
<tr>
<td width="50%" valign="top">

### 🚏 Реалистичные объявления
Сигнал, фраза «Следующая остановка», название и объявление конечной — настройте последовательность под себя.

### 🗣️ Озвучка без готовых файлов
Если нет записи остановки, её произнесёт голос Microsoft. Поддерживаются пять языков озвучки.

### 🤖 Автоматический режим
Для openOMSI программа отслеживает рейс и объявляет остановки без нажатия клавиш.

</td>
<td width="50%" valign="top">

### 🎵 Музыка и радио
Слушайте собственные треки, радио и поддерживаемые онлайн-источники. Во время объявления музыка приглушается.

### 🪟 Удобное управление
Мини-панель поверх игры, горячие клавиши и пять языков интерфейса.

### 🔄 Обновления без лишних действий
BusVoice проверяет обновления, скачивает пакет и сверяет контрольную сумму.

</td>
</tr>
</table>

## 👀 Посмотрите, как это выглядит

<div align="center">
<img src="docs/img/shot_maps.png" alt="Карты и маршруты" width="48%">
<img src="docs/img/shot_files.png" alt="Настройка озвучки" width="48%">
<img src="docs/img/shot_hotkeys.png" alt="Горячие клавиши" width="48%">
</div>

---

## ✨ Что это

<div align="center"><img src="docs/img/features-overview.svg" alt="Возможности BusVoice" width="100%"></div>


**BusVoice** объявляет остановки в автобусе так, как это делает настоящий информатор: сигнал → «Следующая остановка» → название. Программа работает поверх игры, понимает готовые озвучки (MP3 и десятки других форматов) и умеет сама озвучивать названия голосом, если файла нет. Для **openOMSI** есть авто-режим: остановки объявляются сами, без нажатия клавиш.

<div align="center">
<img src="docs/img/shot_pult.png" alt="Пульт BusVoice" width="85%">
</div>

## Счётчик «онлайн»

<div align="center"><img src="docs/img/online-features.svg" alt="Онлайн-возможности BusVoice" width="100%"></div>


Справа вверху показывается, сколько человек пользуется BusVoice прямо сейчас. Для этого программа раз в ~25 секунд отправляет в публичный MQTT-брокер случайный анонимный код (без имени, IP-адреса и путей) и номер версии. Данные нигде не сохраняются.

## Игра по сети

<div align="center"><img src="docs/img/online-features.svg" alt="Игра по сети BusVoiceNet" width="100%"></div>


В openOMSI LAN игроки с BusVoice слышат друг друга: объявления остановок и музыку (ссылка/радио) соседнего автобуса. Плагин BusVoiceNet ставится автоматически, настройки в игре — `Ctrl+Alt+B`. Звук объёмный (3D): внутри чужого автобуса музыку и объявления слышно нормально, снаружи — тихо и только рядом с автобусом.

## Реальная погода

<div align="center"><img src="docs/img/online-features.svg" alt="Реальная погода в BusVoice" width="100%"></div>


В настройках BusVoice: галочка «Реальная погода», режим «Авто» (ближайший к карте аэропорт) или выбор города вручную из списка аэропортов мира (ICAO, ~10 000 кодов). Список можно обновить из интернета; если вашего города нет — впишите код ICAO. BusVoice записывает `metar_sync` и `metar_station` в настройки openOMSI (`~/.openomsi/launcher.json`), погода применяется при следующем запуске игры.

## 🎯 Возможности

<div align="center"><img src="docs/img/features-overview.svg" alt="Основные возможности BusVoice" width="100%"></div>


| | |
|---|---|
| 🔔 **Объявления остановок** | Сигнал, «Следующая остановка», название, «Конечная». Всё включается и выключается галочками. |
| 🗣️ **Голосовая озвучка** | Нет MP3? Названия озвучат нейроголоса Microsoft: **BEL · UK · KAZ · ENG · RUS**, мужские и женские. Выбранный голос используется всегда, готовые фразы сохраняются и работают без интернета. |
| 🚏 **Карты, маршруты, линии** | Любое число карт и маршрутов, у маршрута — несколько линий (туда, обратно и т. д.). Список остановок можно вставить из Блокнота или импортировать из **HOF-файла**, в том числе с переводом на RU / UK / KAZ / BEL. |
| 🤖 **Авто-режим для openOMSI** | Плагин встроен и ставится сам. Программа видит рейс, расстояние и скорость и объявляет остановки без клавиш. Звук — из салона и снаружи автобуса. |
| 🎵 **Музыка и радио** | Свои файлы, радио, ссылки (YouTube и другие сайты), VK, Яндекс Музыка. Во время объявления музыка становится тише. |
| 🪟 **Мини-панель поверх игры** | Бегущая строка, два ползунка громкости (информатор и музыка), прозрачность и масштаб. |
| ⌨️ **Горячие клавиши** | Работают поверх openOMSI, настраиваются в программе. |

| 🌍 **5 языков интерфейса** | Русский, English, Українська, Беларуская, Қазақша — с флагами. |
| 🔄 **Автообновление** | Программа сама проверяет новую версию и показывает окно «Что нового». Заходить на GitHub не нужно. |
| 🎧 **Много форматов звука** | WAV, AIFF, FLAC, ALAC, APE, WavPack, TAK, MP3, AAC, OGG, Opus, WMA, DSD, DTS, AC3 и другие. |

## 📥 Установка

<div align="center"><img src="docs/img/install_steps.png" alt="Этапы установки BusVoice" width="100%"></div>


Никакого установщика — скачиваете архив, распаковываете и сразу играете. Внутри уже всё нужное, включая свой Python.

<div align="center">
<img src="docs/img/install_steps.png" alt="Установка BusVoice: скачать архив, перетащить файлы в папку, открыть BusVoice.exe" width="100%">
</div>

1. Скачайте **[BusVoice_Portable.zip](https://github.com/THEIGOREK/BusVoice/releases/latest/download/BusVoice_Portable.zip)**.
2. Создайте папку в любом месте (например, на рабочем столе) и перетащите туда всё содержимое архива.
3. Откройте в этой папке файл **BusVoice.exe** — программа запустится сразу.

**Как удалить:** удалите всё содержимое папки, после этого удалите саму папку. Больше ничего в системе не остаётся.

## 🛡 Проверка на вирусы

<div align="center"><img src="docs/img/security-guide.svg" alt="Как проверяется архив BusVoice" width="100%"></div>


Каждая версия BusVoice — и файл обновления, и установщик — автоматически отправляется на **[VirusTotal](https://www.virustotal.com)** (70+ антивирусных движков) прямо из GitHub Actions ([код](.github/scripts/vt_scan.py)), без участия автора. Нажмите на версию, чтобы открыть отчёт VirusTotal и сверить хеш SHA-256 со своим файлом.

<!-- VT:START -->
| Версия | Файл | Результат | Проверено | SHA-256 |
|---|---|---|---|---|
| [**1.59.0**](https://www.virustotal.com/gui/file/3391eec4b08c5fb6066cd3c97784ca33b20809b21c8a3dd29606d1efd48a42e0) | `update.zip` | ✅ чисто (0/65) | 2026-12-01 05:30 UTC | `3391eec4b08c5fb6…` |
| [**1.58.0**](https://www.virustotal.com/gui/file/6c4dc1087ead265a1d760e74a668b6c6e8a8af749588b0cf15325d7dbdb79252) | `update.zip` | ✅ чисто (0/65) | 2026-11-29 09:03 UTC | `6c4dc1087ead265a…` |
| [**1.57.0**](https://www.virustotal.com/gui/file/3c4ae77db71a1d3c187244dae4665e4e5cbf57b16e171c1bb0b4f954c392db94) | `update.zip` | ✅ чисто (0/65) | 2026-11-29 04:04 UTC | `3c4ae77db71a1d3c…` |
| [**1.56.0**](https://www.virustotal.com/gui/file/d353199ac6a16d97c4d816c621fd6070553796f77fc5bca05f5bed9777813a32) | `update.zip` | ✅ чисто (0/64) | 2026-11-28 03:14 UTC | `d353199ac6a16d97…` |
| [**1.55.0**](https://www.virustotal.com/gui/file/61c25c4b63cc32a9a4c8c8ecbb36ae079d5a3a4b3e0a2d5398a160dcabfa6dee) | `update.zip` | ✅ чисто (0/64) | 2026-11-27 07:38 UTC | `61c25c4b63cc32a9…` |
| [**1.54.0-beta**](https://www.virustotal.com/gui/file/f59e69c4817e1475e9ab13638bf5380f1bc0135069b7b8a412f81c601b5e1cca) | `update.zip` | ✅ чисто (0/65) | 2026-11-26 03:58 UTC | `f59e69c4817e1475…` |
| [**1.53.0-beta**](https://www.virustotal.com/gui/file/f1e375c72ae207744228a9277ae7d397424b6dda89e7b43508d79611565347da) | `update.zip` | ✅ чисто (0/64) | 2026-11-25 09:41 UTC | `f1e375c72ae20774…` |
| [**1.52.0-beta**](https://www.virustotal.com/gui/file/2aa47fe1ea5f0d4f60d85a5feb5b719ef153dd3d34888d16a3d7d8047a716fa6) | `update.zip` | ✅ чисто (0/63) | 2026-11-25 03:22 UTC | `2aa47fe1ea5f0d4f…` |
| [**1.51.0-beta**](https://www.virustotal.com/gui/file/a4cbee3677683695b6f0ab711e6050bcfdeab08a480b34e5afa0404554678486) | `update.zip` | ✅ чисто (0/65) | 2026-11-23 05:47 UTC | `a4cbee3677683695…` |
| [**1.50.0-beta**](https://www.virustotal.com/gui/file/4a5504cc18f41d7b6362ccb011f579686d83331813d189f08dc92aa20953d80e) | `update.zip` | ✅ чисто (0/64) | 2026-11-22 15:44 UTC | `4a5504cc18f41d7b…` |
| [**1.49.0-beta**](https://www.virustotal.com/gui/file/1e4d169f5f1313730574435628a9cad40639e1265d6321e0614f5f07850d28b2) | `update.zip` | ✅ чисто (0/65) | 2026-11-22 04:34 UTC | `1e4d169f5f131373…` |
| [**1.48.0-beta**](https://www.virustotal.com/gui/file/a38246e084fa0ccbb749bf48ec7a22d51145c49681e0833c36710a3587d66093) | `update.zip` | ✅ чисто (0/63) | 2026-11-20 04:31 UTC | `a38246e084fa0ccb…` |
| [**1.47.0-beta**](https://www.virustotal.com/gui/file/7a5e8620a61148668cdde402c35e9596a7375c229379dd8b2d1381fc6a1a446f) | `update.zip` | ✅ чисто (0/65) | 2026-11-19 09:36 UTC | `7a5e8620a6114866…` |
| [**1.46.0-beta**](https://www.virustotal.com/gui/file/b1172996b927f1dcbc27051ce646d8acd0152379a95bbf647970fa94c7fd7e9d) | `update.zip` | ✅ чисто (0/64) | 2026-11-19 04:50 UTC | `b1172996b927f1dc…` |
| [**1.45.0-beta**](https://www.virustotal.com/gui/file/84b09e35bfae511626b33284afe266b6d4bac834dcab072012781aa16a4e392b) | `update.zip` | ✅ чисто (0/64) | 2026-11-19 04:43 UTC | `84b09e35bfae5116…` |
| [**1.44.0-beta**](https://www.virustotal.com/gui/file/761673665eb9231481cfa667f003bdd96c6885b13dcf3686bf6894b27ed87429) | `update.zip` | ✅ чисто (0/65) | 2026-11-17 05:34 UTC | `761673665eb92314…` |
| [**1.44.1-beta**](https://www.virustotal.com/gui/file/dc20f99eee38f3d01a658d258ec288662c1018852bf71d90bc0974b77d561218) | `update.zip` | ✅ чисто (0/64) | 2026-11-17 05:56 UTC | `dc20f99eee38f3d0…` |
| [**1.44.2-beta**](https://www.virustotal.com/gui/file/8d04cc084a6c7d9ff89cdb14f505fc1bfbd6dda5eedf7224c313c15ddb30c652) | `update.zip` | ✅ чисто (0/64) | 2026-11-17 10:37 UTC | `8d04cc084a6c7d9f…` |
| [**1.44.3-beta**](https://www.virustotal.com/gui/file/977bccfba82d986e95eb827326463f6f0b4d90c7c357269cd61a5a240e3f2b0d) | `update.zip` | ✅ чисто (0/58) | 2026-11-17 10:54 UTC | `977bccfba82d986e…` |
| [**1.43.0-beta**](https://www.virustotal.com/gui/file/b0dd366f09d799cbc18676de3f57381d1b434a8ac5f80527b5c221f6a05ffa86) | `update.zip` | ✅ чисто (0/65) | 2026-11-15 19:21 UTC | `b0dd366f09d799cb…` |
| [**1.43.1-beta**](https://www.virustotal.com/gui/file/6b0e1440dbaeb1cbe765c5b9d46ec86d6a3e3957711b94b21423733fa292e6e9) | `update.zip` | ✅ чисто (0/65) | 2026-11-16 04:13 UTC | `6b0e1440dbaeb1cb…` |
| [**1.42.0-beta**](https://www.virustotal.com/gui/file/21a664e35efcd0fe1205cea0a4b48fe254bca7b77543d59ea80f32801a49c78e) | `update.zip` | ✅ чисто (0/66) | 2026-11-14 09:51 UTC | `21a664e35efcd0fe…` |
| [**1.42.1-beta**](https://www.virustotal.com/gui/file/3d9e0bd5cc4fe850b1170891f024008b3e1451f7fe85fb5c8e8cb1e311a2996a) | `update.zip` | ✅ чисто (0/64) | 2026-11-14 10:02 UTC | `3d9e0bd5cc4fe850…` |
| [**1.42.2-beta**](https://www.virustotal.com/gui/file/3df0dded7a7377555c6704960ab8f6801836bde364abbe437dbd8ace6ced304f) | `update.zip` | ✅ чисто (0/63) | 2026-11-14 10:15 UTC | `3df0dded7a737755…` |
| [**1.42.3-beta**](https://www.virustotal.com/gui/file/c1d71e470c1e4df33765624d94547657cc41a4dd7adfd69cc7fd9aa3cffd6ce2) | `update.zip` | ✅ чисто (0/64) | 2026-11-14 15:21 UTC | `c1d71e470c1e4df3…` |
| [**1.42.4-beta**](https://www.virustotal.com/gui/file/d12d12eb3ba93d75e7ddc2090afaf8484c8f6612ed03a82090d6575460cc739c) | `update.zip` | ✅ чисто (0/65) | 2026-11-15 08:42 UTC | `d12d12eb3ba93d75…` |
| [**1.41.0-beta**](https://www.virustotal.com/gui/file/e51dd54ca3f9c2ed26bc5c9afce7ede889be30f87bbe72bf2c21ccb8b491f0de) | `update.zip` | ✅ чисто (0/65) | 2026-11-13 09:42 UTC | `e51dd54ca3f9c2ed…` |
| [**1.41.1-beta**](https://www.virustotal.com/gui/file/73377c1c4db3be8e03fc4046c3f1a6d5e2aabd74030bab5c5c3cb9e57b14183f) | `update.zip` | ✅ чисто (0/66) | 2026-11-13 19:48 UTC | `73377c1c4db3be8e…` |
| [**1.41.2-beta**](https://www.virustotal.com/gui/file/8f8c1d7f421d22bbb6c2bc6a0afe7db2695af2bdd259010ff577384668a1121b) | `update.zip` | ✅ чисто (0/66) | 2026-11-13 20:22 UTC | `8f8c1d7f421d22bb…` |
| [**1.41.3-beta**](https://www.virustotal.com/gui/file/ba9d9713457693c6d5f4f99dd42ce66d1e97d2f2e4ecaf203850b5a66bc729a9) | `update.zip` | ✅ чисто (0/65) | 2026-11-14 04:50 UTC | `ba9d9713457693c6…` |
| [**1.40.0**](https://www.virustotal.com/gui/file/988153fa03156b3820aedeb23281eae66c1ba9576e2a22f633788d2185a73471) | `update.zip` | ✅ чисто (0/66) | 2026-11-11 09:17 UTC | `988153fa03156b38…` |
| [**1.39.1**](https://www.virustotal.com/gui/file/24501cda4984bb44aef74a173b37dd6690cef1ae671d8e88041d3f1247ab99f8) | `update.zip` | ✅ чисто (0/66) | 2026-11-10 09:29 UTC | `24501cda4984bb44…` |
| [**1.39.0**](https://www.virustotal.com/gui/file/f96b979fbc9f833b85c58f0ef6da8ddb79720efc0563b2406d7ff09bcb77ae2c) | `update.zip` | ✅ чисто (0/60) | 2026-11-10 09:19 UTC | `f96b979fbc9f833b…` |
| [**1.38.0**](https://www.virustotal.com/gui/file/1808a9f771f8cbdd6b879c9ca2478ae56328ca1afcd43c9120611bec355826f7) | `update.zip` | ✅ чисто (0/66) | 2026-11-10 04:16 UTC | `1808a9f771f8cbdd…` |
| [**1.37.0**](https://www.virustotal.com/gui/file/cba01bf6b5603f81e7428f59b2bc6ea6106ff298324bb75d53fddf873c94a633) | `update.zip` | ✅ чисто (0/66) | 2026-11-09 06:00 UTC | `cba01bf6b5603f81…` |
| [**1.36.1**](https://www.virustotal.com/gui/file/c1310c395ef68d06b6a56a48a69554bc29d14c630f39f7ba02d3adf4b82e0c4f) | `update.zip` | ✅ чисто (0/65) | 2026-11-08 19:24 UTC | `c1310c395ef68d06…` |
| [**1.36.0**](https://www.virustotal.com/gui/file/b9f1eaafd0c633713ce65995d845e15895bfbd0d767ce4967680a913feb09ddd) | `update.zip` | ✅ чисто (0/66) | 2026-11-08 14:42 UTC | `b9f1eaafd0c63371…` |
| [**1.35.0**](https://www.virustotal.com/gui/file/aa15a99235593e9d6eea3de284735ae517da4e399452b3e56f1975f7191c7b5d) | `update.zip` | ✅ чисто (0/66) | 2026-11-08 14:30 UTC | `aa15a99235593e9d…` |
| [**1.34.1**](https://www.virustotal.com/gui/file/b0cb90fe05477f218ef088f11281ba31ee9c4b7c973f15f67767f8fa8ef3d318) | `update.zip` | ✅ чисто (0/64) | 2026-11-08 09:23 UTC | `b0cb90fe05477f21…` |
| [**1.34.0**](https://www.virustotal.com/gui/file/e0a916c5eaf1d5a58e1cfa7c390a6502de212bf0c3209503583d838d82906625) | `update.zip` | ✅ чисто (0/63) | 2026-11-08 09:17 UTC | `e0a916c5eaf1d5a5…` |
| [**1.33.12**](https://www.virustotal.com/gui/file/874a87f6a97ef3d816abce81708aeda3381747a32840a330653eabd066666803) | `update.zip` | ✅ чисто (0/66) | 2026-11-08 05:47 UTC | `874a87f6a97ef3d8…` |
| [**1.33.11**](https://www.virustotal.com/gui/file/bf90990c73d869a485b2a139715747ec0f8af38110b72796734f349d329f59e1) | `update.zip` | ✅ чисто (0/66) | 2026-11-08 04:17 UTC | `bf90990c73d869a4…` |
| [**1.33.10**](https://www.virustotal.com/gui/file/0200f1f042f7ed95017b122ba887c0de22b27b6bee8a371602899c866af38b87) | `update.zip` | ✅ чисто (0/65) | 2026-11-07 12:22 UTC | `0200f1f042f7ed95…` |
| [**1.33.9**](https://www.virustotal.com/gui/file/7cea4ff7bc345db6f11d7a0e456dac86eb966a3664d2ca280e9a4bc6ab724116) | `update.zip` | ✅ чисто (0/65) | 2026-11-07 05:03 UTC | `7cea4ff7bc345db6…` |
| [**1.33.8**](https://www.virustotal.com/gui/file/26162ec46d79e3b3a6cfb276311fbcda576275e1c8bc427485ba4c8f025de7e6) | `update.zip` | ✅ чисто (0/64) | 2026-11-07 04:44 UTC | `26162ec46d79e3b3…` |
| [**1.33.7**](https://www.virustotal.com/gui/file/ec12ff1b1e6becdab65cef1b0a698166b5959581fd6b4ed1c5cd70abeee29c84) | `update.zip` | ✅ чисто (0/66) | 2026-11-07 04:38 UTC | `ec12ff1b1e6becda…` |
| [**1.33.6**](https://www.virustotal.com/gui/file/2ed527fd72d99b5e433f0785c28c982094b229403af8e0009b8e122ee7347abf) | `update.zip` | ✅ чисто (0/66) | 2026-11-07 04:30 UTC | `2ed527fd72d99b5e…` |
| [**1.33.5**](https://www.virustotal.com/gui/file/8503a10d674a267c25172f052586d4bd3749c39b11648bdc921a0ced85443026) | `update.zip` | ✅ чисто (0/66) | 2026-11-07 04:26 UTC | `8503a10d674a267c…` |
| [**1.33.4**](https://www.virustotal.com/gui/file/18d56e7534940babe4dc3280c0329233fce12d1dfe6cca9a0afb836ca33ff5bc) | `update.zip` | ✅ чисто (0/66) | 2026-11-07 04:19 UTC | `18d56e7534940bab…` |
| [**1.33.3**](https://www.virustotal.com/gui/file/c8e289a77b37422833c10f02b6c2f293114f475d071d93c7336421e7ad6dd136) | `update.zip` | ✅ чисто (0/66) | 2026-11-07 03:52 UTC | `c8e289a77b374228…` |
| [**1.33.2**](https://www.virustotal.com/gui/file/3cb4c41560d18befdd594d4a35752ca6d1783350e369b87b353e21f69570b351) | `update.zip` | ✅ чисто (0/65) | 2026-11-07 03:46 UTC | `3cb4c41560d18bef…` |
| [**1.33.1**](https://www.virustotal.com/gui/file/ca89974e9c8ba8780479f37bc196d23ffbb5542ae855d244405764ece090fe99) | `update.zip` | ✅ чисто (0/60) | 2026-11-06 19:41 UTC | `ca89974e9c8ba878…` |
| [**1.33.0**](https://www.virustotal.com/gui/file/4290508bd52eaeed1cacec906d9de842988eaf03c55f3d16613900f4dd7896c3) | `update.zip` | ✅ чисто (0/65) | 2026-11-06 19:33 UTC | `4290508bd52eaeed…` |
| [**1.32.0**](https://www.virustotal.com/gui/file/ff1a62e786d94ad0b0ffbdf57e383759733f32e16f33246890f619bba66685cf) | `update.zip` | ✅ чисто (0/66) | 2026-11-06 14:35 UTC | `ff1a62e786d94ad0…` |
| [**1.31.4**](https://www.virustotal.com/gui/file/8d5db4277cb57b027eaead894ae835c85ddb4fc8ccb17b77e2d1e007c61de2de) | `update.zip` | ✅ чисто (0/64) | 2026-11-06 09:34 UTC | `8d5db4277cb57b02…` |
| [**1.31.3**](https://www.virustotal.com/gui/file/702ceae6e2c07e7405bae1891b005481edf185f3a538cc57acbad148076522ce) | `update.zip` | ✅ чисто (0/64) | 2026-11-06 09:26 UTC | `702ceae6e2c07e74…` |
| [**1.31.2**](https://www.virustotal.com/gui/file/317233e3568c266de73edf01fb066bc0b9310209ef00b68a989b62dfa0173049) | `update.zip` | ✅ чисто (0/64) | 2026-11-06 09:18 UTC | `317233e3568c266d…` |
| [**1.31.1**](https://www.virustotal.com/gui/file/3493dc8f89ffb4e336c5c15923039f28930bfa1c50a2cf7ba396c5b315de873a) | `update.zip` | ✅ чисто (0/65) | 2026-11-06 09:15 UTC | `3493dc8f89ffb4e3…` |
| [**1.31.0**](https://www.virustotal.com/gui/file/e8622860ab9e44774148d63644bab7e88415240f764b9cbcfbd243c88a125094) | `update.zip` | ✅ чисто (0/65) | 2026-11-06 04:54 UTC | `e8622860ab9e4477…` |
| [**1.30.2**](https://www.virustotal.com/gui/file/a7b6f009cb6ada51aef7ad257467a08e926fbf9de2c9e09d550537d8d5b98d17) | `update.zip` | ✅ чисто (0/65) | 2026-11-06 04:44 UTC | `a7b6f009cb6ada51…` |
| [**1.30.1**](https://www.virustotal.com/gui/file/480653c32c8bc499726fbf88b68f8ee1dc2fbd3fcec251daaab0d10e8ece7e31) | `update.zip` | ✅ чисто (0/61) | 2026-11-06 04:38 UTC | `480653c32c8bc499…` |
| [**1.30.0**](https://www.virustotal.com/gui/file/12138d35082b0a6872b5226bdae03ecff1ba6c88afd8ccceb56f18e829a42fb9) | `update.zip` | ✅ чисто (0/56) | 2026-11-06 04:22 UTC | `12138d35082b0a68…` |
| [**1.29.1**](https://www.virustotal.com/gui/file/0f66f893ad20460269c9d9ccf6325f97b889a74fa6086bdbe937ddf73847efda) | `update.zip` | ✅ чисто (0/65) | 2026-11-05 09:45 UTC | `0f66f893ad204602…` |
| [**1.0.1**](https://www.virustotal.com/gui/file/4411c2d3b299c19853a8315e47aa4469fed9bd2d9f4b53a9c74835d5b75f5cf0) | `update.zip` | ✅ чисто (0/64) | 2026-11-27 07:32 UTC | `4411c2d3b299c198…` |
| [**1.0.0**](https://www.virustotal.com/gui/file/d5c85e2c8c663912450ad390775ce3604aaa14738d9638ccbc29298a02bf5f10) | `update.zip` | ✅ чисто (0/65) | 2026-11-27 01:21 UTC | `d5c85e2c8c663912…` |
<!-- VT:END -->

**Как проверить самому:** скачайте `BusVoice_Portable.zip` и посчитайте хеш (`certutil -hashfile BusVoice_Portable.zip SHA256` или PowerShell `Get-FileHash`), затем откройте ссылку нужной версии — хеш на странице VirusTotal должен совпасть. Подробнее: [docs/VIRUSTOTAL.md](docs/VIRUSTOTAL.md).

> Единичные срабатывания малоизвестных антивирусов на упакованные программы (в том числе на Python-приложения) бывают ложными.

## 🚌 Начните пользоваться BusVoice

<div align="center">

### Ваша поездка начинается здесь

Скачайте программу, подготовьте маршрут — и пользуйтесь автоинформатором в openOMSI.

[![Скачать BusVoice](https://img.shields.io/badge/⬇_СКАЧАТЬ_BUSVOICE-17A398?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/THEIGOREK/BusVoice/releases/latest/download/BusVoice_Portable.zip)

<sub>Портативная версия · без установщика</sub>

</div>

---

### 01 · Скачайте и запустите

<div align="center">
<img src="docs/img/shot_pult.png" alt="Главное окно BusVoice" width="88%">
</div>

Скачайте архив по кнопке выше, распакуйте его в отдельную папку и откройте **BusVoice.exe**.

### 02 · Подготовьте маршрут

<div align="center">
<img src="docs/img/shot_maps.png" alt="Карты и маршруты BusVoice" width="88%">
</div>

Выберите карту и маршрут, добавьте остановки или используйте поддерживаемые данные маршрута.

### 03 · Настройте объявления

<div align="center">
<img src="docs/img/shot_files.png" alt="Настройка озвучки и файлов BusVoice" width="88%">
</div>

Подберите голос для объявлений или добавьте аудиофайлы остановок. Проверьте, что всё звучит так, как вам нравится.

### 04 · Управляйте во время поездки

<div align="center">
<img src="docs/img/shot_hotkeys.png" alt="Горячие клавиши BusVoice" width="88%">
</div>

Запускайте openOMSI и пользуйтесь управлением BusVoice во время рейса. Для автоматических объявлений используйте автоматический режим и плагин BusVoice.

<div align="center">

**Готовы в путь?**

[![Скачать последнюю версию](https://img.shields.io/badge/СКАЧАТЬ_ПОСЛЕДНЮЮ_ВЕРСИЮ-17A398?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/THEIGOREK/BusVoice/releases/latest)

[Сообщить об ошибке](https://github.com/THEIGOREK/BusVoice/issues/new/choose)

</div>

---

## ⌨️ Горячие клавиши по умолчанию

<div align="center"><img src="docs/img/hotkeys-guide.svg" alt="Подсказка по горячим клавишам BusVoice" width="100%"></div>


| Действие | Клавиши |
|---|---|
| Следующая остановка | `Alt` + `5` |
| Назад на шаг | `Alt` + `2` |
| Следующая линия | `Alt` + `NumPad .` |
| Случайная фраза | `Alt` + `0` |
| Стоп (оборвать звук) | `Alt` + `Enter` |
| Музыка: следующий / предыдущий трек | `Alt` + `6` / `Alt` + `4` |
| Музыка: громче / тише | `Alt` + `9` / `Alt` + `3` |
| Музыка: пауза | `Alt` + `7` |

Любую клавишу можно поменять в «Настройках». Если клавиши не срабатывают в игре — запустите ярлык от имени администратора.

## ❓ Частые вопросы

<div align="center"><img src="docs/img/security-guide.svg" alt="Помощь и безопасность BusVoice" width="100%"></div>


<details>
<summary><b>Антивирус ругается на BusVoice.exe внутри архива</b></summary>

<div align="center"><img src="docs/img/security-guide.svg" alt="Проверка безопасности BusVoice" width="100%"></div>

Это **ложное срабатывание**: `BusVoice.exe` не подписан платным сертификатом, а такие непромышленные программы часто блокируют браузеры и некоторые антивирусы — особенно те, что запускают другие программы (а BusVoice.exe запускает свой Python). Отчёты проверки лежат в разделе «🛡 Проверка на вирусы» выше, файл можно проверить и самостоятельно на [VirusTotal](https://www.virustotal.com/).

<div align="center">
<img src="docs/img/smartscreen_steps.png" alt="Windows SmartScreen: нажмите «Подробнее», затем «Выполнить в любом случае»" width="100%">
</div>

**Если Chrome / Edge блокирует скачивание архива:** откройте список загрузок (Ctrl+J) → нажмите **«⋮» / «…» у файла → «Сохранить»** (в Edge — «Сохранить» → «Всё равно сохранить»).

**Если антивирус удаляет файл:** добавьте папку с BusVoice в исключения антивируса (в Защитнике Windows: «Защита от вирусов и угроз» → «Управление настройками» → «Исключения» → «Добавить исключение» → «Папка»).
</details>

<details>
<summary><b>Остановки звучат без MP3 — как это работает?</b></summary>

<div align="center"><img src="docs/img/features-overview.svg" alt="Голосовые объявления BusVoice" width="100%"></div>

Если для остановки нет файла, её озвучивает нейроголос Microsoft, выбранный в «Настройках → Голос озвучки». При первой озвучке фразы нужен интернет, потом она хранится на диске. Файл остановки (имя файла = название остановки) всегда в приоритете.
</details>

<details>
<summary><b>Как работает авто-режим?</b></summary>

<div align="center"><img src="docs/img/shot_pult.png" alt="BusVoice в работе" width="85%"></div>

Плагин для openOMSI устанавливается вместе с программой. Выберите рейс с расписанием в игре — BusVoice сам определит прибытие и отъезд. Горячие клавиши работают и без плагина.
</details>

<details>
<summary><b>Как обновляется программа?</b></summary>

<div align="center"><img src="docs/img/security-guide.svg" alt="Проверка и обновление BusVoice" width="100%"></div>

При запуске BusVoice сам проверяет обновления, скачивает их, сверяет контрольную сумму и показывает, что изменилось. Кнопка **«⟳ Обновить»** проверяет версию вручную.
</details>

<details>
<summary><b>Голоса пассажиров в игре</b></summary>

Голоса пассажиров воспроизводит сама игра, API плагина их не затрагивает, поэтому BusVoice их не переводит.
</details>

## 💻 Требования

<div align="center"><img src="docs/img/requirements-guide.svg" alt="Системные требования BusVoice" width="100%"></div>


- Windows 10 / 11, 64-разрядная
- openOMSI
- Интернет при установке (скачиваются библиотеки), для голосов, радио и обновлений

## 🐞 Нашли ошибку или есть идея?

<div align="center"><img src="docs/img/community-card.svg" alt="BusVoice — обратная связь с автором" width="100%"></div>


Создайте [обращение в Issues](https://github.com/THEIGOREK/BusVoice/issues/new/choose) — опишите, что случилось, и приложите скриншот.

## 👤 Автор

<div align="center"><img src="docs/img/community-card.svg" alt="Автор проекта BusVoice" width="100%"></div>


**THEIGOREK** — делаю инструменты для любителей автобусных симуляторов.

[![YouTube](https://img.shields.io/badge/YouTube-@THEIGOREK-FF0000?style=flat-square&logo=youtube&logoColor=white)](https://www.youtube.com/@THEIGOREK)
[![VK](https://img.shields.io/badge/VK-the__igorek-0077FF?style=flat-square&logo=vk&logoColor=white)](https://vk.ru/the_igorek)
[![Telegram](https://img.shields.io/badge/Telegram-the__ig0rek-26A5E4?style=flat-square&logo=telegram&logoColor=white)](https://t.me/the_ig0rek)
[![Поддержать](https://img.shields.io/badge/❤_Поддержать-DonationAlerts-F57D07?style=flat-square)](https://dalink.to/theigorek)

---

<details>
<summary><b>🇬🇧 English</b></summary>

**BusVoice** is a modern stop announcer for **openOMSI**: signal → "Next stop" → stop name, with neural voices (BEL · UK · KAZ · ENG · RUS) when no audio file exists, music & radio, an in-game mini panel, hotkeys, 5 interface languages and an **automatic mode for openOMSI** (no key presses needed).

**Install:** download [BusVoice_Portable.zip](https://github.com/THEIGOREK/BusVoice/releases/latest/download/BusVoice_Portable.zip), extract it into any folder, and open **BusVoice.exe** inside that folder. No installer, nothing else to download — its own Python is already bundled. To remove it, delete the folder.

Source code is not published; this repository hosts the portable build and the update packages.
</details>

<div align="center"><sub>© THEIGOREK · BusVoice</sub></div>
