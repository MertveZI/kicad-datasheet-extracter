#!/usr/bin/env python3
"""Сверка STYLES между gost_wizard/gen.py и ds2c/symbol_fallback.py.

Использование: python3 tools/check_styles_sync.py <wizard_gen.py> <fallback.py>
Несовпадение стилей или вывода build_symbol — exit 1 (падает и CI).
"""
import importlib.util
import sys


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    gen = load(sys.argv[1], "wizard_gen")
    fb = load(sys.argv[2], "fallback")

    errors = []
    if gen.STYLES != fb.STYLES:
        errors.append(f"STYLES differ:\n wizard: {gen.STYLES}\n fallback: {fb.STYLES}")

    pins = [("1", "A"), ("2", "K")]
    for style in ("gost", "generic"):
        a = gen.build_symbol("T", "R", "1к", pins, "Resistor_SMD:*", style)
        b = fb.build_symbol("T", "R", "1к", pins, "Resistor_SMD:*", style)
        if a != b:
            errors.append(f"build_symbol differs for style={style}")

    if errors:
        print("SYNC ERROR:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("styles in sync")


if __name__ == "__main__":
    main()