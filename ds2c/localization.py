# Локализация ds2c: gettext-паттерн, override GOST_WIZARD_LANGUAGE/DS2C_LANG.
import gettext
import locale as _locale
import os

DOMAIN = "ds2c"
HERE = os.path.dirname(os.path.abspath(__file__))


def _candidates():
    override = os.environ.get("DS2C_LANG") or os.environ.get("GOST_WIZARD_LANGUAGE")
    if override:
        return [override]
    try:
        import wx
        get_locale = getattr(wx, "GetLocale", None)
        if get_locale is not None:
            current = get_locale()
            if current is not None:
                name = current.GetCanonicalName()
                if name:
                    return [name]
    except Exception:
        pass
    return [_locale.getdefaultlocale()[0] or "en"]


def load(lang):
    for candidate in (lang, (lang or "").split("_")[0]):
        if not candidate:
            continue
        path = os.path.join(HERE, "locale", candidate, "LC_MESSAGES", DOMAIN + ".mo")
        if os.path.exists(path):
            with open(path, "rb") as fh:
                return gettext.GNUTranslations(fh)
    return None


def get(defaults=None):
    lang = (defaults or {}).get("lang")
    if lang:
        return load(lang) or gettext.NullTranslations()
    for candidate in _candidates():
        found = load(candidate)
        if found is not None:
            return found
    return gettext.NullTranslations()