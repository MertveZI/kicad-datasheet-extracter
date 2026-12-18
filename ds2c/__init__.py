"""ds2c — datasheet-to-component: извлечение PartSpec из даташита."""
from .schema import JSON_SCHEMA, PartSpec, Pin, Package
from .extract import run, build_messages, parse_reply, cross_check

__all__ = ["JSON_SCHEMA", "PartSpec", "Pin", "Package",
           "run", "build_messages", "parse_reply", "cross_check"]
try:
    from .plugin import Plugin
    Plugin().register()
except Exception:
    pass
