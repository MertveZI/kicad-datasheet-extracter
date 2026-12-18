# kicad-datasheet-extracter

Извлечение структуры компонента из даташита (PDF) в PartSpec — первый этап
пайплайна **datasheet-to-component** (символ ГОСТ/generic + SPICE + посадочное место
+ 3D-модель). Дизайн — [docs/DESIGN.md](docs/DESIGN.md).

## Состав (этап 1)

| Модуль | Что делает |
|---|---|
| [ds2c/schema.py](ds2c/schema.py) | PartSpec/Pin/Package (dataclasses, без зависимостей) + JSON_SCHEMA для валидации харнессом |
| [ds2c/pdf_extract.py](ds2c/pdf_extract.py) | PyMuPDF: текст, таблицы, regex-кандидаты pin-строк |
| [ds2c/llm_client.py](ds2c/llm_client.py) | OpenAI-compatible клиент на urllib; env `DS2C_LLM_BASE/KEY/MODEL` или `ds2c.json` |
| [ds2c/extract.py](ds2c/extract.py) | пайплайн ingest→extract→cross-check + CLI |
| [skills/datasheet-to-component.md](skills/datasheet-to-component.md) | скилл для харнессов (режим harness) |

## GUI-плагин (Tools → Datasheet extractor)

Меню настроек (сохраняется в `ds2c-shared.json`):

- **Language** — en (дефолт) / ru
- **Harness** — выбор харнесса (`dsh`, `claude`) или `none (API)` с ручным вводом
  API-эндпоинта
- **Source library (footprints + 3D)** — список библиотек, откуда берутся посадочное
  место и 3D-модели; **не найдено → оставляется пустым**
- **Target library** — библиотека, куда добавляется компонент (значения из
  sym-lib-table + целевая библиотека, выбранная в gost_wizard)
- **Symbol wizard** — какой визард генерирует УГО (`gost_wizard:gost`,
  `gost_wizard:generic`, `fallback`)

Пайплайн Run: extract (при заданном API+PDF) → символ через выбранный визард в
target library → поиск footprint/3D в source library (иначе пусто) → отчёт.

## Режимы

- **api** — плагин сам ходит в LLM:
  `python3 -m ds2c.extract datasheet.pdf --mpn LM358 --json spec.json`
- **harness** — харнесс извлекает сам по скиллу, валидирует по JSON_SCHEMA,
  передаёт PartSpec в генераторы (этапы 2+)

## Проверено (этап 1)

- schema round-trip (PartSpec → dict → PartSpec)
- pdf_extract на сгенерированном PDF (текст/таблицы/pin-строки)
- cross_check: LLM-пины сверяются с текстом, расхождения в отчёт
  (на тесте поймал намеренный лишний пин «GHOST»)

## Дальше (этапы 2+)

symbol_gen (gost_wizard backend), spice_gen, footprint_gen (локальная библиотека),
model3d (локальный каталог/реестр), validate/assembly, KiCad ActionPlugin GUI,
MCP-tools. См. план в docs/DESIGN.md.