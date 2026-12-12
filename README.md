<div align="center">

![BusVoice PROJECT](assets/busvoice-project-banner.svg)

# BusVoice PROJECT

**Официальный репозиторий проекта THEIGOREK**

*Разработка, обновления и документация проекта.*

<sub>Текущая версия: **v0.4.0**</sub>

</div>

---

## О проекте

**BusVoice PROJECT** — программа для работы с объявлениями остановок и голосовым сопровождением в openOMSI. Здесь публикуются сведения о версиях, обновлениях и проверках безопасности.

## Последнее обновление

## v0.4.0

### Озвучка в игре
- Теперь остановки объявляются прямо из игры openOMSI: при остановке звучит «Остановка» и название, после отправления — «Следующая остановка» и название. На конечной — «Конечная остановка».
- Объявления не перебивают друг друга: сначала договаривается текущая фраза, потом звучит следующая.
- Новый сигнал перед объявлением.

### Голос
- Нейроголос стал быстрее: фразы запоминаются и готовятся заранее, поэтому пауз почти нет.
- Одно объявление всегда читается одним голосом. Если нейроголос недоступен, используется голос Windows того же пола.
- Если голос не заработал, программа пишет понятную причину.

### Оформление
- Новая кнопка «Оформление» в левой панели: сезонное, стандартное или праздничное оформление, а также режим «Для лучшей читаемости».
- Новые картинки для всех времён года и ночная заставка. Цвета интерфейса подстраиваются под цвет автобуса.
- Праздничное оформление: новогодняя картинка с мерцающими огнями гирлянд, звездой на ёлке и снегопадом.
- Новая кнопка «Поддержать автора»: на карту РФ, через «Донат» в любой валюте, PayPal появится позже.
- Новая иконка программы и звук клика.

### Обновления
- Когда выходит новая версия, на кнопке «Обновить» загорается красная точка. Достаточно нажать «Обновить», и программа скачает и установит новую версию сама.
- После обновления программа покажет, что нового.

### Скорость
- Интерфейс стал заметно отзывчивее: кнопки и прокрутка больше не лагают.
- Анимация фона: «Выкл» или «Лёгкая».

### Скоро
- Разделы «Музыка», «Погода» и «Гайд» пока в разработке.

## Проверка безопасности

Сборки проекта проверяются через [VirusTotal](https://www.virustotal.com). Отчёты и SHA-256 публикуются в [истории проверок](docs/VIRUSTOTAL.md).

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

## Документация

Инструкции по установке, настройке и использованию будут добавляться по мере подготовки.

## Автор

**THEIGOREK**

---

<div align="center">

*BusVoice PROJECT — развивается вместе с вами.*

</div>
