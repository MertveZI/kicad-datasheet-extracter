"""Общий конфиг плагинов (gost_wizard <-> datasheet-extracter).

Файл ds2c-shared.json в каталоге настроек KiCad; оба плагина читают/пишут
его, чтобы экстрактор мог передать визарду выбранную библиотеку и наоборот.
"""
import json
import os
import sys


def shared_path():
    if sys.platform.startswith("win"):
        base = os.path.join(os.environ.get("APPDATA", ""), "kicad", "10.0")
    else:
        base = os.path.join(os.path.expanduser("~"), ".config", "kicad", "10.0")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "ds2c-shared.json")


def load():
    try:
        with open(shared_path(), encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def save(update):
    data = load()
    data.update(update)
    with open(shared_path(), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    return data