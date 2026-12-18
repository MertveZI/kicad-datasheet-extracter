# Дизайн плагина «datasheet-to-component» (план, не реализация)

## 1. Ревью похожих решений (GitHub, поиск 2026-12)

| Проект | Что делает | Чего не хватает для нас |
|---|---|---|
| [devbisme/datasheet-to-symbol-lib](https://github.com/devbisme/datasheet-to-symbol-lib) (9★, + тест-репозиторий 100_part_test) | Claude-skill: даташит → KiCad symbol | только symbol; footprint/3D нет; жёсткая привязка к Claude |
| [LBurnsUF/datasheet2kicad](https://github.com/LBurnsUF/datasheet2kicad) | symbol + footprint + lib tables + BOM row | нет 3D; качество footprint не гарантировано |
| [FacundoDallaFontana/datasheet2kicad-claude](https://github.com/FacundoDallaFontana/datasheet2kicad-claude) | .kicad_sym + .kicad_mod из даташита | 0★, нет валидации, нет 3D |
| [HaydenHu/kicad-sch-ai-assistant](https://github.com/HaydenHu/kicad-sch-ai-assistant) (3★) | AI symbol из pin-диаграмм даташита | только symbol |
| [evanblasband/pcb_footprint_generator](https://github.com/evanblasband/pcb_footprint_generator) | AI-извлечение footprint-данных из изображения даташита | только данные, не генерация |
| [mingyo186/partreel](https://github.com/mingyo186/partreel) (4★) | открытый реестр проверенных KiCad-частей для людей и AI-агентов | это реестр, а не генератор; годится как источник 3D/проверенных footprint |
| [terry-dactle/KiComport](https://github.com/terry-dactle/KiComport) | Docker-импортёр с LLM | тяжёлая обвязка, нет GOST |
| Коммерческие API (SnapEDA, Ultra Librarian, Mouser/Octopart) | part number → symbol+footprint+3D | привязка к каталогу, а не к даташиту; проприетарные |

**Вывод:** полного цикла «даташит → symbol + footprint + 3D-модель» с настраиваемым LLM-API
и выходом в стиле ГОСТ нет ни у кого. partreel можно использовать как источник проверенных
артефактов/3D вместо генерации, когда часть есть в реестре.

## 2. Архитектура

```
datasheet.pdf (+MPN)
   │
   ▼
[1 ingest]  PyMuPDF: текст + таблицы → raw_text
   │
   ▼
[2 extract] LLM (OpenAI-compatible, env-конфиг) → pydantic-схема PartSpec:
   │        pins[{num,name,type}], function, GOST-код (R/C/VD/VT/DD/…),
   │        package{name, dims{body,pitch,pad,span}}, mpn, step_url?
   │        + cross-check: regex по raw_text (-pin table) ↔ LLM-вывод, отчёт о расхождениях
   ▼
[3 symbol]  gost_wizard/gen.py (GOST-стиль) или generic-генератор;
   │        multi-unit для сложных ИС (units[] в схеме)
   ▼
[4 footprint] режим A: маппинг на стандартный IPC-footprint (SOIC-8, TO-252…) — предпочтительно;
   │          режим B: параметрический .kicad_mod из dims (pad grid + courtyard)
   ▼
[5 model3d]  A: partreel/Octopart/SnapEDA API по MPN → STEP;
   │         B: параметрическая STEP-коробка из dims;
   │         C: step_url из даташита/LLM
   ▼
[6 assembly] запись в библиотеки проекта (.kicad_sym + .kicad_mod),
   │         привязка 3D-модели к footprint, регистрация в sym-lib-table/fp-lib-table
   ▼
[7 validate] парсинг kicad-skip/sexpdata; pin count symbol == footprint;
             GOST-стиль (шрифт/обводка) в GOST-режиме; существование 3D-файла
```

### Компоненты (пакет `ds2c/`)

| Модуль | Ответственность |
|---|---|
| `schema.py` | pydantic-модели PartSpec/Pin/Package/Units |
| `pdf_extract.py` | PyMuPDF: текст, таблицы, crop-изображения страниц с pin-диаграммами |
| `llm_client.py` | OpenAI-compatible chat-completions; base/key/model из env или config json |
| `symbol_gen.py` | обёртка над gost_wizard/gen.py + generic-режим; расстановка выводов по units |
| `footprint_gen.py` | режим A (таблица соответствий package→IPC-name) и режим B (параметрика) |
| `model3d.py` | partreel/Octopart/SnapEDA-клиент + параметрическая STEP-коробка + step_url |
| `validate.py` | проверки из шага 7 |
| `cli.py` | `ds2c datasheet.pdf --mpn LM358 [--gost] [--mode A|B] [-o libs/]` |
| `plugin.py` | KiCad ActionPlugin: wx-диалог (pdf, mpn, endpoint/key, libs), запуск пайплайна |
| `mcp_tools.py` | (опционально) exposition как MCP-tools для DSH/агентов |

### Конфигурация LLM

- env: `DS2C_LLM_BASE`, `DS2C_LLM_KEY`, `DS2C_LLM_MODEL` (OpenAI-compatible; работает с/local vLLM)
- либо `ds2c.json` в каталоге проекта (endpoint/key/model, режим footprint по умолчанию)

### Ключевые решения

1. **LLM только структурирует, не рисует.** S-выражения генерируют наши детерминированные
   генераторы (gen.py/footprint_gen) — это сохраняет стиль ГОСТ и валидность синтаксиса.
2. **Footprint: маппинг > параметрика.** Даташит-размеры LLM читает плохо; маппинг на
   стандартный IPC-footprint надёжнее; параметрика — fallback для кастомных корпусов.
3. **3D: реестр > генерация.** partreel (открытый, без логина) и API каталогов дают
   готовые STEP; параметрическая коробка — последний fallback.
4. **Cross-check LLM↔текст.** Pin table из LLM сверяется regex'ом по извлечённому тексту;
   расхождения печатаются в отчёте (пользователь видит риск галлюцинации).
5. **Валидация до записи.** Парсинг+sxa-data и pin-count до записи в библиотеки; при
   провале — отчёт, библиотека не трогается.

## 3. Требования v2 (уточнены заказчиком)

1. Плагин KiCad (ActionPlugin) + поддержка **скиллов** и интеграция с **харнессами** (DSH/Claude и т.п.)
2. Генерация **SPICE**-модели для симуляции (ngspice)
3. УГО генерирует **визард** (gost_wizard), пригодный и для людей вне ЕСКД → нужен
   generic-стиль визарда наряду с ГОСТ
4. **3D-модели и посадочные места — из локальной библиотеки**; пути задаются в настройках
   (как и API-эндпоинт)
5. Два варианта работы: **через API** (плагин сам ходит в LLM) или **через харнесс**
   (модель харнесса извлекает PartSpec, плагин exposes tools/skills)
6. Весь интерфейс/описания **RU + EN**, переключение языка
7. Максимальная универсальность → всё через конфиг

## 4. Архитектура v2

```
            ┌─────────────── режимы входа ───────────────┐
            │ mode=api:     плагин → LLM endpoint (env)  │
            │ mode=harness: харнесс → tools/skills плагина│
            └────────────────────┬───────────────────────┘
                                 ▼  PartSpec (pydantic, общий для обоих режимов)
   [pdf_extract] → [extract/LLM] → [cross-check]
                                 ▼
   [symbol_gen]  ← gost_wizard (style=gost|generic) + Sim.* props для SPICE
   [spice_gen]   → .lib/.spice subcircuit по типу устройства (R/C/L/D/Q/M/AMP/blackbox)
   [footprint]   → локальная библиотека (config paths + mapping) → KiCad std libs → parametric
   [model3d]     → локальная 3dmodels dir (шаблон имени) → partreel/API → parametric box
   [validate] → [assembly: библиотеки + lib-table + привязка 3D]
```

### Конфиг `ds2c.json` (всё опционально, есть дефолты)

```json
{
  "lang": "ru",
  "mode": "api",
  "style": "gost",
  "llm": { "base": "...", "key": "...", "model": "..." },
  "local_library": {
    "footprints": ["~/kicad-gost/libs/my.pretty"],
    "3dmodels":   ["~/kicad-gost/3dshapes"],
    "3d_name_template": "{mpn}.step",
    "mapping": { "SOIC-8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm" }
  },
  "spice": true
}
```

env-переменные (`DS2C_*`) перекрывают конфиг; `DS2C_LANG`/`lang` переключает язык GUI/CLI.

### SPICE

- Символ получает свойства симуляции KiCad: `Sim.Device` (D/Q/Y/X), `Sim.Model`,
  `Sim.Pins`, `Sim.Library`, `Sim.Params` — по типу устройства из PartSpec.
- `spice_gen` пишет behavioral subcircuit: R/C/L — аналитические; D — level-1 с IS/RS/CJ0;
  Q — Gummel-Poon level-1; M — level-1/3 MOSFET; AMP — VCVS-макрос; неизвестное —
  blackbox-сабкircuit с pin-порядком из PartSpec. Файл `.lib` кладётся рядом с библиотеками.

### Визард (УГО) для всех

- `gost_wizard` получает флаг `--style gost|generic` и опцию в диалоге;
  generic = дефолтный стиль KiCad (шрифт KiCad Font, без OpenGost/italic),
  ГОСТ-стиль — для ЕСКД-разработки. Визард остаётся самостоятельным инструментом.
- `ds2c` вызывает генератор визарда как backend symbol_gen (один код на оба входа).

### Скиллы и харнесс-интеграция

- В репозитории плагина: `skills/datasheet-to-component.md` — скилл в формате
  DSH/Claude-skill: процедура «извлеки pin-таблицу из текста PDF → заполни PartSpec
  (JSON Schema прилагается) → вызови инструмент сборки».
- MCP-поверхность: `build_component`, `generate_spice`, `register_libraries` —
  харнесс вызывает их с готовым PartSpec; в режиме api те же функции доступны из CLI/GUI.
- PartSpec JSON Schema экспортируется (`ds2c schema`) для валидации на стороне харнесса.

### i18n

- `locale/ru.json` + `locale/en.json`: строки GUI-диалога, CLI-вывода, сообщений валидации,
  текстов скилла; выбор: `lang` в конфиге → `DS2C_LANG` → дефолт `ru`.
- README/INSTRUCTION дублируются на двух языках (секции RU/EN в одном файле).

## 5. План работ (этапы, когда начнём)

1. `schema.py` + `pdf_extract.py` + `llm_client.py` (ingest→extract, кросс-чек)
2. `gost_wizard`: `--style gost|generic` (общий backend для визарда и ds2c)
3. `symbol_gen.py` (GOST+generic + Sim.* props)
4. `spice_gen.py` (subcircuit по типу устройства)
5. `footprint_gen.py` (локальная библиотека → KiCad std → параметрика)
6. `model3d.py` (локальный 3dmodels dir → partreel/API → параметрика)
7. `validate.py` + `assembly` (lib-table, привязка 3D)
8. `cli.py` + `plugin.py` (GUI, i18n ru/en) + `mcp_tools.py` + `skills/*.md` + JSON Schema
9. Тест на 3-5 даташитах (R/ОУ/МК/транзистор): symbol+footprint парсятся, pin count
   совпадает, SPICE-модель грузится ngspice, 3D существует, язык переключается