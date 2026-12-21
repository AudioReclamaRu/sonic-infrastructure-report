---
type: doc
date: 2026-12-21
lang: mul
related: [standards/AUDIO_MASTER_QC_AND_DELIVERY.md, research/TWO_SITE_CHOICE_LAB_2026-12-06.md]
---
# Почему АТС не принимает WAV

**Почему файл 8 кГц, моно воспроизводится на компьютере, но не подходит для IVR?** Расширение WAV обозначает контейнер. Даже при одинаковой частоте и числе каналов кодек внутри может отличаться. В опыте [Аудио-Реклама•ru](https://www.audio-reclama.ru) один и тот же тон записан в PCM 16 бит и G.711 A-law. Первый файл соответствует проверяемым параметрам цифрового секретаря 3CX, второй — указанному ниже профилю Eltex SMG. При смене профиля результаты меняются местами.

### Как послушать телефонную запись и сделать копию для 3CX

Если проигрыватель отвергает файл, сначала проверьте его содержимое. Простая смена расширения не превращает A-law в линейный PCM. Инструмент разбирает RIFF/WAVE даже под чужим расширением. Настоящие MP3 не декодирует.

1. Сохраните [index.html](index.html) и откройте его локально. Для опыта без своей записи нажмите «Пример A-law» и выберите профиль 3CX. Для проверки конкретной реплики используйте собственный файл.
2. Если внутри моно WAV 8000 Гц с G.711 A-law, проверьте длительность. Нажмите «Подготовить прослушивание» и Play. Звук воспроизводится в PCM. Сохраните копию WAV с 16-битными отсчётами. Для исходного PCM 16 бит доступна копия без дополнительных секций.
3. Откройте копию повторно. Для 3CX параметры теперь должны совпасть. Переключитесь на Eltex SMG 3.20.3, где требуется A-law. Копия PCM там ожидаемо не пройдёт. Если профиль неизвестен, скопируйте сводку и уточните требования у инженера.
4. На тестовом звонке без подсказки проверьте, что слышны начало и конец фразы, цифры и нужный пункт меню. Совпадение заголовка не подтверждает результат звонка.

Лимит на вход и на выход по 32 МиБ. Каналы и частота не меняются. Технические метаданные исходника не переносятся, речь остаётся в копии. Никакие файлы и сводки не отправляются автоматически. Работайте с записями, для которых у вас есть разрешение.

### Перед заказом

1. Уточните модель АТС, версию и раздел загрузки. Найдите требования именно к файлу приветствия.
2. Проверьте файл локально в [инструменте студии](index.html) или командой ниже. В выводе для наших образцов ищите `pcm_s16le` и `pcm_alaw`.
3. Сверьте результат с документацией и проверьте пробный звонок. Если нужен [бриф на запись IVR](https://www.audio-reclama.ru/audio/golosovoe-privetstvie-menu-ivr.html), укажите модель, профиль и список реплик. Для выяснения формата достаточно технических параметров.

```sh
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels,bits_per_sample -of json greeting.wav
```

**Why might a PBX reject an 8 kHz mono WAV prompt?** Check the codec inside the WAV container. In the Аудио-Реклама•ru test, the same tone matches different documented profiles when encoded as 16-bit PCM (3CX digital receptionist) or G.711 A-law (the Eltex SMG profile below). Inspect the file locally with the command above. Verify the target model and upload settings, then make a test call. A header match alone cannot establish successful playback.

### How to check a mislabeled IVR prompt

Open the saved HTML file offline. Select the local file even if its extension looks wrong. The inspector reads RIFF/WAVE chunks and reports an extension mismatch separately. For mono 8 kHz A-law WAV, preview the decoded audio, save the PCM16 WAV copy, then reopen it under both profiles. Genuine MP3, resampling, other channel counts and reverse conversion are outside this workflow. The output drops ancillary chunks and still contains the original speech. Verify routing and intelligibility by placing a test call.

## Проверка и источники

Откройте [index.html](index.html) локально в браузере: загрузки на сервер нет. Явно выберите профиль, либо оставьте «Не знаю модель АТС»: чтение параметров возможно, но вывод о соответствии не делается. Лимит инструмента 32 МиБ не является ограничением производителя.

| Четыре проверяемых параметра | 3CX, цифровой секретарь | Eltex SMG, профиль из документа |
|---|---|---|
| Контейнер | классический RIFF/WAVE | классический RIFF/WAVE |
| Кодек | PCM | G.711 A-law |
| Отсчёты и каналы | 8 кГц, 16 бит, моно | 8 кГц, 8 бит, моно |

Первоисточники: [загрузка приглашения 3CX](https://www.3cx.com/docs/manual/ivr/) и [PCM в руководстве конвертации](https://www.3cx.com/docs/converting-wav-file/), [профиль Eltex SMG 3.20.3](https://docs.eltex-co.ru/pages/viewpage.action?pageId=338952293), [описание формата Microsoft](https://learn.microsoft.com/windows/win32/api/mmreg/ns-mmreg-waveformatex). Отдельно проверяются границы секций и согласованность параметров несжатого PCM и G.711. Не поддерживаются RF64/RIFX и интерпретация WAVE_FORMAT_EXTENSIBLE. Это проверка части спецификации, не гарантия фактической загрузки, корректной логики меню, разборчивости, уровня или прав на аудио.

Два образца генерируются из одного тестового тона: не содержат голос, персональные данные или клиентское аудио. В исходном испытании в Chromium на 390 и 1440 px проверены обе перестановки профилей, неопределённая АТС, обрезанные/не-WAV/слишком большие файлы, повторное чтение с диска, скачивание образцов и маршрутизация по покупателю; сетевых запросов не было. Независимый ffprobe увидел два разных кодека с одинаковой частотой и числом каналов; FFmpeg декодировал 3200 отсчётов в обоих и показал корреляцию более 0,99. Физическая АТС не использовалась.

Для проверки преобразования выполните `node verify_pcm.cjs` в каталоге инструмента с Node.js и FFmpeg в PATH. Тест сравнивает каждый отсчёт с декодером FFmpeg для всех 256 кодовых слов A-law, проверяет повторную обработку PCM, секцию нечётной длины с выравниванием, неподдерживаемые входы и лимит вывода. Алгоритм декодирования опирается на [ITU-T G.711](https://www.itu.int/rec/T-REC-G.711/en). Преобразование не восстанавливает утраченную при кодировании информацию.

Воспроизведение интерфейсных тестов: установите зависимости Python Playwright, Chromium и FFmpeg с ffprobe. Запустите python test.py. Для нестандартного Chromium задайте CHROME; для снимков TEST_SCREENSHOTS_DIR. Вывод теста должен фиксировать результат на обеих ширинах.
