#!/usr/bin/env python3
"""Компиляция .po -> .mo (чистый Python, без msgfmt).

Ограничение: поддерживаются msgid/msgstr; msgctxt и множественное
число (plural) не обрабатываются — достаточно для фикс-каталогов плагинов.

Использование: python3 tools/compile_locale.py [locale_dir]
"""
import os
import re
import glob
import struct
import sys


def unescape(s):
    return (s.replace('\\n', '\n').replace('\\t', '\t')
             .replace('\\"', '"').replace('\\\\', '\\'))


def parse_po(path):
    entries = []
    msgid = msgstr = cur = None

    def add():
        if msgid is not None and msgstr is not None:
            entries.append((unescape(msgid), unescape(msgstr)))

    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line.startswith("msgid "):
                add()
                msgid, msgstr, cur = line[6:].strip().strip('"'), None, "msgid"
            elif line.startswith("msgstr "):
                msgstr, cur = line[7:].strip().strip('"'), "msgstr"
            elif line.startswith('"'):
                s = line.strip().strip('"')
                if cur == "msgid":
                    msgid += s
                elif cur == "msgstr":
                    msgstr += s
            elif not line:
                add()
                msgid = msgstr = cur = None
    add()
    return entries


def write_mo(entries, path):
    pairs = [(k.encode("utf-8"), v.encode("utf-8")) for k, v in entries if k or v]
    n = len(pairs)
    ks = b""
    vs = b""
    ko = []
    vo = []
    for k, v in pairs:
        ko.append((len(k), len(ks)))
        ks += k + b"\x00"
    for k, v in pairs:
        vo.append((len(v), len(vs)))
        vs += v + b"\x00"
    keystart = 28 + 16 * n          # без hash-таблицы
    valuestart = keystart + len(ks)
    header = struct.pack("<IIIIIII", 0x950412de, 0, n, 28, 28 + 8 * n, 0, 0)
    ktab = b"".join(struct.pack("<ii", l, o + keystart) for l, o in ko)
    vtab = b"".join(struct.pack("<ii", l, o + valuestart) for l, o in vo)
    with open(path, "wb") as fh:
        fh.write(header + ktab + vtab + ks + vs)


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gost_wizard", "locale")
    for lang in sorted(os.listdir(base)):
        ldir = os.path.join(base, lang, "LC_MESSAGES")
        for po in glob.glob(os.path.join(ldir, "*.po")):
            mo = po[:-3] + ".mo"
            write_mo(parse_po(po), mo)
            print("compiled", mo)


if __name__ == "__main__":
    main()