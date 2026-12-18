# kicad-datasheet-extracter

Извлечение PartSpec из даташита (PDF) для пайплайна ЕСКД: пины, корпус, ГОСТ-код,
типы выводов. Два режима: headless CLI с LLM-эндпоинтом и интеграция с харнессом
(DSH/Claude) через скилл и MCP-совместимый интерфейс.

## Возможности

- **PDF → текст/таблицы** (pymupdf) + regex-кандидаты выводов
- **PartSpec** (dataclasses): mpn, gost_code (ГОСТ 2.710-81), device_type,
  пины (num/name/type/unit), корпус (DIP/SOIC/… с размерами)
- **Cross-check**: сверка извлечённых пинов с текстом даташита, отчёт о расхождениях
- **Режимы**: `api` (OpenAI-compatible эндпоинт) и `harness` (модель харнесса
  извлекает по скиллу `skills/datasheet-to-component.md`)
- **Стили символов**: gost (OpenGost) / generic (KiCad Font) — согласованы с
  kicad-gost-wizard (сверка в CI)

## Быстрый старт

```bash
pip3 install --user pymupdf

# headless: LLM-эндпоинт
DS2C_LLM_BASE=http://127.0.0.1:8000/v1 \
  python3 -c "from ds2c.extract import extract; print(extract('datasheet.pdf'))"

# harness: скилл для агента
# см. skills/datasheet-to-component.md (процедура извлечения по шагам)
```

## Структура

| Путь | Назначение |
|---|---|
| `ds2c/schema.py` | модель PartSpec + валидация |
| `ds2c/pdf_extract.py` | текст/таблицы/пины из PDF |
| `ds2c/llm_client.py` | OpenAI-compatible клиент (env-конфиг) |
| `ds2c/extract.py` | пайплайн извлечения + cross-check |
| `ds2c/symbol_fallback.py` | стили символов (зеркало gost-wizard) |
| `ds2c/plugin.py` | KiCad ActionPlugin (wx-мастер) |
| `skills/datasheet-to-component.md` | скилл для харнессов |
| `tools/check_styles_sync.py` | сверка стилей с kicad-gost-wizard (CI) |

## Зависимости

Внешних репозиториев нет (см. [DEPENDENCIES.md](DEPENDENCIES.md)); python: `pymupdf`.
LLM-эндпоинт настраивается через `DS2C_LLM_BASE/KEY/MODEL` или `ds2c.json`.

## Лицензия

MIT — см. [LICENSE](LICENSE).