"""Схема PartSpec: общий контракт для api-режима и харнесс-режима.

Стандартные dataclasses — без внешних зависимостей, чтобы плагин работал
в python KiCad и в системном python. JSON Schema экспортируется для валидации
на стороне харнесса.
"""
from dataclasses import dataclass, field, asdict
from typing import List, Optional

PIN_TYPES = ("passive", "input", "output", "bidirectional", "power_in",
             "power_out", "open_collector", "open_emitter", "no_connect",
             "tri_state", "unspecified")

DEVICE_TYPES = ("R", "C", "L", "D", "Q", "M", "AMP", "generic")


@dataclass
class Pin:
    num: str
    name: str = ""
    type: str = "passive"
    unit: int = 1


@dataclass
class Package:
    name: str = ""
    body_length: Optional[float] = None
    body_width: Optional[float] = None
    pitch: Optional[float] = None
    pad_length: Optional[float] = None
    pad_width: Optional[float] = None
    lead_span: Optional[float] = None


@dataclass
class PartSpec:
    mpn: str = ""
    name: str = ""
    gost_code: str = ""          # R/C/VD/VT/DD/... по ГОСТ 2.710-81
    device_type: str = "generic"  # для spice_gen: R|C|L|D|Q|M|AMP|generic
    pins: List[Pin] = field(default_factory=list)
    package: Package = field(default_factory=Package)
    step_url: Optional[str] = None
    notes: str = ""

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        pins = [Pin(**{k: v for k, v in p.items()
                       if k in Pin.__dataclass_fields__})
                for p in d.get("pins", []) if p.get("num")]
        pkg = Package(**{k: v for k, v in d.get("package", {}).items()
                         if k in Package.__dataclass_fields__})
        rest = {k: v for k, v in d.items() if k not in ("pins", "package")}
        spec = cls(**{k: v for k, v in rest.items() if k in cls.__dataclass_fields__})
        spec.pins = pins
        spec.package = pkg
        return spec


JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "mpn": {"type": "string"},
        "name": {"type": "string"},
        "gost_code": {"type": "string", "enum": ["", "R", "C", "VD", "VS", "VT",
                                                 "DA", "DD", "XS", "XP", "EL",
                                                 "HL", "SB", "M", "HA", "L", "U"]},
        "device_type": {"type": "string", "enum": list(DEVICE_TYPES)},
        "pins": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "num": {"type": "string"},
                "name": {"type": "string"},
                "type": {"type": "string", "enum": list(PIN_TYPES)},
                "unit": {"type": "integer"},
            },
            "required": ["num"]}},
        "package": {"type": "object", "properties": {
            "name": {"type": "string"},
            "body_length": {"type": "number"},
            "body_width": {"type": "number"},
            "pitch": {"type": "number"},
            "pad_length": {"type": "number"},
            "pad_width": {"type": "number"},
            "lead_span": {"type": "number"}}},
        "step_url": {"type": "string"},
        "notes": {"type": "string"},
    },
    "required": ["pins"],
}