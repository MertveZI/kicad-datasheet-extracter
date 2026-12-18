# Skill: datasheet-to-component (этап extract)

Процедура для харнесса (DSH/Claude/любой MCP-клиент). Режим harness: модель харнесса
сама выполняет извлечение и валидацию; плагин даёт детерминированные функции.

## Шаги

1. Извлеки текст и таблицы:
   ```python
   from ds2c import pdf_extract
   text = pdf_extract.extract_text("datasheet.pdf")
   tables = pdf_extract.extract_tables("datasheet.pdf")
   ```
2. Собери промпт (или свой): `ds2c.extract.build_messages(text, tables, ds2c.JSON_SCHEMA)`.
3. Получи JSON от модели; распарсь: `ds2c.extract.parse_reply(reply)`.
4. Валидируй по `ds2c.JSON_SCHEMA` (pins обязателены; type из PIN_TYPES;
   gost_code из списка ГОСТ 2.710-81).
5. Кросс-чек с текстом: `ds2c.extract.cross_check(spec, text)` — расхождения
   (pin не найден в тексте / имена не совпадают) попадут в отчёт; при расхождениях
   перепроверь pin-таблицу вручную по `pdf_extract.pin_like_lines(text)`.
6. Передай PartSpec в генераторы (этапы 2+: symbol/spice/footprint/3d) или в KiCad-плагин.

## Режим api

Плагин сам зовёт LLM: `python3 -m ds2c.extract datasheet.pdf --mpn X --json spec.json`
(конфиг: `DS2C_LLM_BASE/KEY/MODEL` или `ds2c.json`).

## Примечания

- Ответ модели должен быть чистым JSON (без markdown fences) — `parse_reply`
  всё равно срезает fences.
- `gost_code` и `device_type` влияют на стиль символа и SPICE-модель на этапах 2+.