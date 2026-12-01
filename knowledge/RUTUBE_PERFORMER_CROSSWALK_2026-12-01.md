---
type: guide
date: 2026-12-01
lang: ru
status: historical_textual_crosswalk
related: [knowledge/RUTUBE_CHANNEL_ARCHIVE.v1.json, knowledge/RUTUBE_PRODUCTION_CREDITS.v1.json, knowledge/STUDIO_COMPETENCE_ATLAS.v1.json]
---
# Именной архив Rutube и адреса дикторских профилей

**Аудио-Реклама•ru.** Срез 01.12.2026. [Машинный реестр](RUTUBE_PERFORMER_CROSSWALK.v1.json) · [архив Rutube](RUTUBE_CHANNEL_ARCHIVE.v1.json).

## Что сопоставлено

Из 422 метаданных видео выделена последовательность именных записей на страницах 3–11 и отдельная выборка именных профессиональных кредитов. Сопоставление не является исчерпывающей инвентаризацией артистов. Использован [датированный снимок каталога 22.11.2026](https://github.com/AudioReclamaRu/sonic-infrastructure-report/blob/9fba1813cb0e4c41553321b9f8c5ab2f6a80e2df/research/catalog-profile-inventory.json) из открытого, неслитого PR #83: 528 URL, не полный актуальный CMS. Дополнительные заголовки — [131 квалифицированный URL](https://github.com/AudioReclamaRu/sonic-infrastructure-report/blob/9fba1813cb0e4c41553321b9f8c5ab2f6a80e2df/research/v3-qualified-profiles.json). Список URL сравнен с файлом sitemap.xml релизного кандидата GitLab, project 29409891, SHA 9d303e94fbc5bc8ac70e0e45e46f6cb74afc52c9 (874 URL). Сайт повторно не обойдён: серверный P0 #19 остаётся открыт.

| Контроль | Количество |
|---|---:|
| Именные архивные записи | 161 |
| Дополнительные именные кредиты | 33 |
| Уникальные видео-ID | 194 |
| Различные именные обозначения после группировки | 171 |
| Единственный текстовый кандидат профиля | 148 |
| Несколько кандидатов | 0 |
| Не найдено по полному имени | 23 |
| Точный транслитерированный адрес | 105 |
| Нормализованный вариант написания | 32 |
| Ручной вариант полного имени | 11 |
| Кандидаты с заголовком из предыдущей проверки | 25 |
| Заголовки с буквальным нормализованным полным именем | 25 |
| Адреса вне sitemap кандидата | 25 |
| Из них прежний HTTP 200 | 25 |

Ни одно совпадение не является установлением личности по голосу. Архивные имена и адреса — кандидаты для последующей проверки. Для неоднозначных случаев не использовать совпадение только по фамилии. Не утверждать, что незамеченный в снимке исполнитель отсутствует в каталоге.

## Языковые маршруты по адресам

| Префикс профиля | Различные URL |
|---|---:|
| arabic | 1 |
| chinese | 2 |
| english | 9 |
| english-polish | 1 |
| french | 5 |
| german | 1 |
| italian | 1 |
| polish | 1 |
| russian | 114 |
| russian-english | 6 |
| russian-english-hebrew | 1 |
| russian-spanish | 1 |
| russian-uzbek | 2 |
| spanish | 3 |

Префикс адреса отражает маршрутизацию каталога, не подтверждает гражданство, носительство, акцент, уровень языка или возможность заказать голос. Русский и английский архивы Ильи Гулько, узбекская запись Эрика Таджибаева, липсинк Андрея Лысенко и именные закадровые кредиты сохраняются как отдельные наблюдения по подписям. Не объединять фильмы, рекламу и демо в единый заказ.

## Приоритетные связи персональных компетенций

- **Андрей Демин**: [Рекламный ролик](https://rutube.ru/video/464608721bfc9d02bc7858ee25664ae6/); [Презентационный фильм](https://rutube.ru/video/fbb6ca575ad47a0792b24924232405fa/). [Кандидат профиля](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-andrey-demin.html).
- **Эрик Таджибаев**: [Московский Провансаль; узбекский язык](https://rutube.ru/video/a89380d1595d0bae05fb7ff650055386/). [Кандидат профиля](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-uzbek-diktor-erik-tadzhibaev.html).
- **Илья Гулько**: [Озвучивание видео; русский язык](https://rutube.ru/video/a7a1882e656e20f9a7308d64e731418a/); [Озвучивание видео; английский язык](https://rutube.ru/video/8480bccbd9d9eab3ab255594d4bfed58/). [Кандидат профиля](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-english-diktor-iliya-gulko.html).
- **Вячеслав Тимошенко**: [Закадровая начитка; Google](https://rutube.ru/video/b360530c1d5dc8677618366923d99a4e/). [Кандидат профиля](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-vyacheslav-timoshenko.html).
- **Андрей Лысенко**: [Дубляж и липсинк](https://rutube.ru/video/2fbb6ea80d8fa7a9c701f0d162c53c62/). Адрес не установлен однозначно.
- **Геннадий Венгеров**: [Закадровая озвучка; Связь-Банк](https://rutube.ru/video/c2ea0a0298a748f392aa41b978ee7cb4/). Адрес не установлен однозначно.

## Проверка потери видимости

25 адресов с текстовыми кандидатами имён отсутствуют в закреплённом файле sitemap.xml. Это не новые независимые дефекты сверх ранее известного каталожного отставания. Передавать как точный список для сверки CMS, HTTP 200, canonical, индексации и полноты маршрутов. Не добавлять автоматически в sitemap, не объявлять отсутствующими на сайте.

- [Julia Krynke](https://www.audio-reclama.ru/diktoryi/inostrannye-diktor-golosa/english-polish-diktor-julia-krynke.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Шерус Рустамов](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-uzbek-diktor-sherus-rustamov.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Андрей Демин](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-andrey-demin.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Lewis Sauerwein](https://www.audio-reclama.ru/diktoryi/inostrannye-diktor-golosa/english-diktor-lewis-sauerwein.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Елена Иванова](https://www.audio-reclama.ru/diktoryi/zhenskie-diktor-golosa/russian-diktor-elena-ivanova.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Игорь Сергеев](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-igor-sergeev.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Сергей Костылёв](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-sergey-kostylev.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Александр Шаронов](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-spanish-diktor-aleksandr-sharonov.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Виктор Гусев](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-victor-gusev.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Владимир Зайцев](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-vladimir-zaycev.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Варвара Ревнюк](https://www.audio-reclama.ru/diktoryi/zhenskie-diktor-golosa/russian-diktor-varvara-revnuk.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Евгения Лебедева](https://www.audio-reclama.ru/diktoryi/zhenskie-diktor-golosa/russian-diktor-evgeniya-lebedeva.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Анастасия Ларчева](https://www.audio-reclama.ru/diktoryi/zhenskie-diktor-golosa/russian-diktor-anastasiya-larcheva.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Игорь Старосельцев](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-igor-staroseltsev.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Сергей Габриелян](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-sergei-gabrielyan.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Наталья Коршун](https://www.audio-reclama.ru/diktoryi/zhenskie-diktor-golosa/russian-diktor-natalya-korshun.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Иван Чабан](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-english-diktor-ivan-chaban.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Антон Виноградов](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-anton-vinogradov.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Мария Цветкова-Овсянникова](https://www.audio-reclama.ru/diktoryi/zhenskie-diktor-golosa/russian-diktor-mariya-tsvetkova-ovsyannikova.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Диомид Виноградов](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-diomid-vinogradov.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Марьяна Спивак](https://www.audio-reclama.ru/diktoryi/zhenskie-diktor-golosa/russian-diktor-maryana-spivak.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Pete Scott](https://www.audio-reclama.ru/diktoryi/inostrannye-diktor-golosa/english-diktor-pete-scott.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Елизавета Чабан](https://www.audio-reclama.ru/diktoryi/zhenskie-diktor-golosa/russian-diktor-elizaveta-chaban.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Владимир Антоник](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-vladimir-antonik.html) — прежний статус: NOT_in_sitemap / HTTP 200.
- [Алексей Никитин](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-aleksey-nikitin.html) — прежний статус: NOT_in_sitemap / HTTP 200.

## Неразрешённые имена

Claudir Gomes; Emilia Jasinska; Асхат Булатов; Евгений Бут; Francesco Seminara; Кирилл Радциг; Олег Милёхин; Александр Головчанский; Алексей Неаполитанский; Вероника Вульф; Алексей Востриков; Олег Вирозуб; Andres Macías; Михаил Кшиштовский; Margaritha Bröchin; Павел Диденко; Андрей Лысенко; Прохоров Юрий Михайлович; Евгений Хорошевцев; Александр Татаринцев; Екатерина Грефенштейн; Андрей Чернуха; Геннадий Венгеров.

Следующий шаг — сверить эти имена с полной разрешённой выгрузкой CMS и реальными заголовками профилей, затем получить отдельные ссылки на категории детей, вокалистов, пародистов и актёров. Не выводить специализацию по одному имени или голосу из ролика. Публичный сайт, sitemap, продакшен, статусы компетенций и список заказов не менялись.

English summary: 194 archival video records, 171 grouped name labels, 148 single textual catalog profile candidates. 25 candidate URLs absent from the pinned release sitemap, not verified live defects. No biometric matching or booking claims.
