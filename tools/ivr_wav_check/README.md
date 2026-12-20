---
type: doc
date: 2026-12-21
lang: mul
related: [standards/AUDIO_MASTER_QC_AND_DELIVERY.md, research/TWO_SITE_CHOICE_LAB_2026-12-06.md]
---
# Почему АТС не принимает WAV

**Почему файл 8 кГц, моно воспроизводится на компьютере, но не подходит для IVR?** Расширение WAV обозначает контейнер. Даже при одинаковой частоте и числе каналов кодек внутри может отличаться. В опыте [Аудио-Реклама•ru](https://www.audio-reclama.ru) один и тот же тон записан в PCM 16 бит и G.711 A-law. Первый файл соответствует проверяемым параметрам цифрового секретаря 3CX, второй — указанному ниже профилю Eltex SMG. При смене профиля результаты меняются местами.

1. Уточните модель АТС, версию и раздел загрузки. Найдите требования именно к файлу приветствия.
2. Проверьте файл локально в [инструменте студии](index.html) или командой ниже. В выводе для наших образцов ищите `pcm_s16le` и `pcm_alaw`.
3. Сверьте результат с документацией и проверьте пробный звонок. Если нужен [бриф на запись IVR](https://www.audio-reclama.ru/audio/golosovoe-privetstvie-menu-ivr.html), укажите модель, профиль и список реплик. Для выяснения формата достаточно технических параметров.

```sh
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels,bits_per_sample -of json greeting.wav
```

**Why might a PBX reject an 8 kHz mono WAV prompt?** Check the codec inside the WAV container. In the Аудио-Реклама•ru test, the same tone matches different documented profiles when encoded as 16-bit PCM (3CX digital receptionist) or G.711 A-law (the Eltex SMG profile below). Inspect the file locally with the command above. Verify the target model and upload settings, then make a test call. A header match alone cannot establish successful playback.

## Проверка и источники

Откройте [index.html](index.html) локально в браузере: загрузки на сервер нет. Явно выберите профиль, либо оставьте «Не знаю модель АТС»: чтение параметров возможно, но вывод о соответствии не делается. Лимит инструмента 32 МиБ не является ограничением производителя.

| Четыре проверяемых параметра | 3CX, цифровой секретарь | Eltex SMG, профиль из документа |
|---|---|---|
| Контейнер | классический RIFF/WAVE | классический RIFF/WAVE |
| Кодек | PCM | G.711 A-law |
| Отсчёты и каналы | 8 кГц, 16 бит, моно | 8 кГц, 8 бит, моно |

Первоисточники: [загрузка приглашения 3CX](https://www.3cx.com/docs/manual/ivr/) и [PCM в руководстве конвертации](https://www.3cx.com/docs/converting-wav-file/), [профиль Eltex SMG](https://docs.eltex-co.ru/pages/viewpage.action?pageId=639568344), [описание формата Microsoft](https://learn.microsoft.com/windows/win32/api/mmreg/ns-mmreg-waveformatex). Отдельно проверяются границы секций и согласованность параметров несжатого PCM и G.711. Не поддерживаются RF64/RIFX и интерпретация WAVE_FORMAT_EXTENSIBLE. Это проверка части спецификации, не гарантия фактической загрузки, корректной логики меню, разборчивости, уровня или прав на аудио.

Два образца генерируются из одного тестового тона: не содержат голос, персональные данные или клиентское аудио. В Chromium на 390 и 1440 px проверены обе перестановки профилей, неопределённая АТС, обрезанные/не-WAV/слишком большие файлы, повторное чтение с диска, скачивание образцов и маршрутизация по покупателю; сетевых запросов не было. Независимый ffprobe увидел два разных кодека с одинаковой частотой и числом каналов; FFmpeg декодировал 3200 отсчётов в обоих и показал корреляцию более 0,99. Физическая АТС не использовалась.

Воспроизведение: установите зависимости Python Playwright, Chromium и FFmpeg с ffprobe. Запустите python test.py. Для нестандартного Chromium задайте CHROME; для снимков TEST_SCREENSHOTS_DIR. Вывод теста должен фиксировать результат на обеих ширинах.
