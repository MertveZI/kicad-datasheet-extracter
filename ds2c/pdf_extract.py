"""Извлечение текста и таблиц из даташита (PyMuPDF)."""
import re


def _doc(path):
    try:
        import pymupdf
    except ImportError:
        import fitz as pymupdf
    return pymupdf.open(path)


def extract_text(path, max_pages=40):
    doc = _doc(path)
    out = []
    for i, page in enumerate(doc):
        if i >= max_pages:
            break
        out.append(page.get_text())
    doc.close()
    return "\n".join(out)


def extract_tables(path, max_pages=40):
    """Таблицы страниц → список таблиц (список строк из строк)."""
    doc = _doc(path)
    tables = []
    for i, page in enumerate(doc):
        if i >= max_pages:
            break
        try:
            for t in page.find_tables().tables:
                tables.append([[c or "" for c in row] for row in t.extract()])
        except Exception:
            pass
    doc.close()
    return tables


def pin_like_lines(text):
    """Строки-кандидаты pin-таблицы: номер + имя в начале строки."""
    pat = re.compile(r"^\s*(\d{1,3})\s+([A-Z][A-Za-z0-9#/,\-\.+ ]{0,30})\s*$", re.M)
    return [(m.group(1), m.group(2).strip()) for m in pat.finditer(text)]