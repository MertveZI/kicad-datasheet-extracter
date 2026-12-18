"""Пайплайн ingest→extract→cross-check и CLI.

Режим api:   python3 -m ds2c.extract datasheet.pdf --mpn X [--json out.json]
Режим harness: харнесс вызывает build_messages() сам, валидирует ответ по
JSON_SCHEMA (см. skills/datasheet-to-component.md) и передаёт его в from_dict().
"""
import argparse
import json
import re

from . import llm_client
from .pdf_extract import extract_text, extract_tables, pin_like_lines
from .schema import JSON_SCHEMA, PartSpec


def build_messages(text, tables, schema):
    t = tables[:6]
    table_txt = "\n\n".join(
        " | ".join(" | ".join(row) for row in tbl) for tbl in t) or "(none)"
    return [
        {"role": "system", "content":
            "You extract component data from datasheet text. Reply with JSON only, "
            "matching the provided schema. No markdown fences."},
        {"role": "user", "content":
            f"Schema:\n{json.dumps(schema, ensure_ascii=False)}\n\n"
            f"Datasheet text:\n{text[:12000]}\n\n"
            f"Tables:\n{table_txt[:6000]}\n\n"
            "Return PartSpec JSON: mpn, name, gost_code (GOST 2.710-81 letter code), "
            "device_type, pins[{num,name,type,unit}], package{...}, step_url."},
    ]


def parse_reply(reply):
    txt = reply.strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```[a-z]*\n", "", txt)
        txt = re.sub(r"\n```$", "", txt)
    return PartSpec.from_dict(json.loads(txt))


def cross_check(spec, text):
    """Сверка pin-таблицы LLM с regex-извлечением по тексту; отчёт о расхождениях."""
    found = dict(pin_like_lines(text))
    report = []
    for p in spec.pins:
        if p.num in found:
            llm_name = (p.name or "").strip().lower()
            pdf_name = found[p.num].strip().lower()
            if llm_name and pdf_name and llm_name not in pdf_name and pdf_name not in llm_name:
                report.append(f"pin {p.num}: LLM «{p.name}» vs text «{found[p.num]}»")
        else:
            report.append(f"pin {p.num}: not found in raw text")
    extra = sorted(set(found) - {p.num for p in spec.pins})
    if extra:
        report.append(f"in text but not in LLM pins: {', '.join(extra)}")
    return report


def run(pdf_path, mpn=None, cfg=None):
    text = extract_text(pdf_path)
    tables = extract_tables(pdf_path)
    spec = parse_reply(llm_client.chat(build_messages(text, tables, JSON_SCHEMA), cfg))
    if mpn:
        spec.mpn = mpn
    return spec, cross_check(spec, text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--mpn")
    ap.add_argument("--json", help="path to write PartSpec JSON")
    a = ap.parse_args()
    spec, report = run(a.pdf, a.mpn)
    out = json.dumps(spec.to_dict(), ensure_ascii=False, indent=1)
    print(out)
    print("cross-check:", "OK" if not report else "; ".join(report))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            fh.write(out)


if __name__ == "__main__":
    main()