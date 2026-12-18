"""Смоук-тесты ds2c (pytest)."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ds2c import schema, extract  # noqa: E402
from ds2c.pdf_extract import pin_like_lines  # noqa: E402
from ds2c import symbol_fallback as fb  # noqa: E402


def test_schema_roundtrip():
    spec = schema.PartSpec(mpn="X", gost_code="VD", device_type="D")
    spec.pins = [schema.Pin("1", "A"), schema.Pin("2", "K", type="passive")]
    back = schema.PartSpec.from_dict(json.loads(json.dumps(spec.to_dict())))
    assert back.mpn == "X" and len(back.pins) == 2


def test_extra_pin_keys_filtered():
    back = schema.PartSpec.from_dict(
        {"pins": [{"num": "1", "name": "A", "electrical": "passive"}]})
    assert back.pins[0].name == "A"


def test_cross_check_finds_extra_pin():
    text = "1  A\n2  K\n"
    spec = schema.PartSpec()
    spec.pins = [schema.Pin("1", "A"), schema.Pin("2", "K"), schema.Pin("9", "X")]
    report = extract.cross_check(spec, text)
    assert any("9" in r for r in report)


def test_pin_like_lines():
    assert ("1", "A") in pin_like_lines("1  A\n2  K\n")


def test_styles_generic_vs_gost():
    g = fb.build_symbol("T", "R", "1", [("1", ""), ("2", "")], "", "gost")
    gen = fb.build_symbol("T", "R", "1", [("1", ""), ("2", "")], "", "generic")
    assert "OpenGost" in g and "0.5" in g
    assert "OpenGost" not in gen and "0.254" in gen


def test_mo_compile_and_load(tmp_path):
    from tools import compile_locale as cl
    po = tmp_path / "x.po"
    po.write_text('msgid ""\nmsgstr ""\n"Content-Type: text/plain; '
                  'charset=UTF-8\\n"\n\nmsgid "Hello"\nmsgstr "Привет"\n',
                  encoding="utf-8")
    mo = tmp_path / "x.mo"
    cl.write_mo(cl.parse_po(str(po)), str(mo))
    import gettext
    with open(mo, "rb") as fh:
        tr = gettext.GNUTranslations(fh)
    assert tr.gettext("Hello") == "Привет"


def test_append_symbol_balanced(tmp_path):
    lib = tmp_path / "lib.kicad_sym"
    fb.ensure_lib(str(lib))
    fb.append_symbol(str(lib), fb.build_symbol(
        "T", "R", "1", [("1", ""), ("2", "")], "", "gost"))
    text = lib.read_text()
    assert text.count("(") == text.count(")")