"""Минимальный генератор символа (fallback, если gost_wizard не импортируется).

Стиль повторяет gost_wizard.gen.STYLES; используется экстрактором, когда
плагин визарда недоступен.
"""
STYLES = {
    "gost": dict(face="(face \"OpenGost Type B TT\")", size="3.5 3.5",
                 italic="\n\t\t\t\t\t(italic yes)", width="0.5", offset="0.5"),
    "generic": dict(face="", size="1.27 1.27", italic="", width="0.254", offset="1.016"),
}


def _font(st):
    face = f"\n\t\t\t\t\t{st['face']}" if st["face"] else ""
    italic = f"\n\t\t\t\t\t{st['italic']}" if st["italic"] else ""
    return f"(font{face}\n\t\t\t\t\t(size {st['size']}){italic}\n\t\t\t\t)"


def _stroke(st):
    return (f"(stroke\n\t\t\t\t\t(width {st['width']})\n\t\t\t\t\t(type default)"
            f"\n\t\t\t\t\t(color 0 0 0 1)\n\t\t\t\t)")


def _prop(name, value, at, st, hide=False):
    hid = "\n\t\t\t\t(hide yes)" if hide else ""
    font = _font(st) if st else "(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)"
    return (f'\t\t(property "{name}" "{value}"\n\t\t\t(at {at})\n\t\t\t(effects\n'
            f'\t\t\t\t{font}{hid}\n\t\t\t)\n\t\t)')


def _pin(num, name, x, y, angle):
    return (f'(pin passive line\n\t\t\t\t(at {x} {y} {angle})\n\t\t\t\t(length 5)\n'
            f'\t\t\t\t(name "{name}"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n'
            f'\t\t\t\t\t\t\t(size 0 0)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n'
            f'\t\t\t\t(number "{num}"\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n'
            f'\t\t\t\t\t\t\t(size 0 0)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)')


def build_symbol(name, ref, value, pins, fp_filter="", style="gost"):
    st = STYLES.get(style, STYLES["gost"])
    stroke = _stroke(st)
    n = max(len(pins), 2)
    top = round(((n - 1) / 2.0 + 0.5) * 2.5, 1)
    bot = round(-((n - 1) / 2.0 + 0.5) * 2.5, 1)
    syms = [f'\t(symbol "{name}"',
            f"\t\t(pin_names\n\t\t\t(offset {st['offset']})\n\t\t)",
            "\t\t(exclude_from_sim no)", "\t\t(in_bom yes)", "\t\t(on_board yes)",
            _prop("Reference", ref, f"0 {round(top+2.5,1)} 0", st),
            _prop("Value", value, f"0 {round(bot-2.5,1)} 0", st),
            _prop("Footprint", "", "0 0 0", None, hide=True),
            _prop("Datasheet", "", "0 0 0", None, hide=True),
            _prop("Description", "", "0 0 0", None, hide=True),
            _prop("ki_keywords", f"{ref} {name}", "0 0 0", None, hide=True),
            _prop("ki_fp_filters", fp_filter, "0 0 0", None, hide=True)]
    unit = [f'\t\t(symbol "{name}_1_1"',
            f'\t\t\t(rectangle\n\t\t\t\t(start -5 {round(top+1.25,1)})\n'
            f'\t\t\t\t(end 5 {round(bot-1.25,1)})\n\t\t\t\t{stroke}\n'
            f'\t\t\t\t(fill\n\t\t\t\t\t(type none)\n\t\t\t\t)\n\t\t\t)']
    y = top
    for i, (num, pname) in enumerate(pins):
        side = -1 if i % 2 == 0 else 1
        unit.append(_pin(num, pname, side * 10, round(y, 1), 0 if side == -1 else 180))
        unit.append(f'\t\t\t(polyline\n\t\t\t\t(pts\n\t\t\t\t\t(xy {side*10} {round(y,1)})'
                    f' (xy {side*5} {round(y,1)})\n\t\t\t\t)\n\t\t\t\t{stroke}\n'
                    f'\t\t\t\t(fill\n\t\t\t\t\t(type none)\n\t\t\t\t)\n\t\t\t)')
        y -= 2.5
    unit.append("\t\t)")
    syms += unit + ["\t)"]
    return "\n".join(syms) + "\n"


def append_symbol(path, block):
    with open(path, encoding="utf-8") as fh:
        text = fh.read().rstrip()
    header = ("(kicad_symbol_lib\n\t(version 20220914)\n"
              "\t(generator \"kicad_symbol_editor\")\n")
    if not text:
        text = header.rstrip()
    if text.endswith(")"):
        depth = 0
        cut = None
        for i, ch in enumerate(text):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    cut = i
        if cut is not None:
            text = text[:cut].rstrip()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text + "\n" + block + ")\n")


def ensure_lib(path):
    import os
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("(kicad_symbol_lib\n\t(version 20220914)\n"
                     "\t(generator \"kicad_symbol_editor\")\n")
        return True
    return False