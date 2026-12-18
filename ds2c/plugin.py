# KiCad ActionPlugin: datasheet extractor с меню настроек.
# Настройки: язык (дефолт en), харнесс или API, исходная библиотека
# (footprints+3D), целевая библиотека, визард для УГО.
# Не найденные footprint/3D оставляются пустыми.
import glob
import os
import sys
import pcbnew
import wx

from . import settings
from . import localization


def _sym_lib_table():
    if sys.platform.startswith("win"):
        base = os.path.join(os.environ.get("APPDATA", ""), "kicad", "10.0")
    else:
        base = os.path.join(os.path.expanduser("~"), ".config", "kicad", "10.0")
    return os.path.join(base, "sym-lib-table")


def _table_libs():
    import re
    path = _sym_lib_table()
    if not os.path.exists(path):
        return []
    text = open(path, encoding="utf-8").read()
    return re.findall(r'\(uri "([^"]+\.kicad_sym)"', text)


def _source_libs(cfg):
    libs = list(cfg.get("source_libraries", []))
    home = os.path.expanduser("~/kicad-gost")
    for depth in (1, 2, 3):  # ограничена глубина, рекурсивный glob по ~ дорог
        pattern = "/".join(["*"] * depth) + ".pretty"
        for pretty in glob.glob(os.path.join(home, pattern)):
            if pretty not in libs:
                libs.append(pretty)
    return libs or ["(none)"]


def _gen_module(wizard):
    if wizard.startswith("fallback"):
        from . import symbol_fallback as gen
        return gen
    # грузим gen.py напрямую из каталога плагина gost_wizard: импорт пакета
    # запустил бы его __init__ с Plugin().register() повторно (fatal в KiCad)
    import importlib.util
    plug_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    gen_path = os.path.join(plug_dir, "gost_wizard", "gen.py")
    if os.path.exists(gen_path):
        spec = importlib.util.spec_from_file_location("gost_wizard_gen", gen_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    from . import symbol_fallback as gen
    return gen


def find_footprint(src_lib, pkg_name):
    """Ищет .kicad_mod по имени корпуса в исходной библиотеке; пусто, если нет."""
    if not src_lib or not pkg_name or src_lib == "(none)":
        return ""
    pattern = os.path.join(src_lib, "*.kicad_mod") if src_lib.endswith(".pretty") \
        else os.path.join(src_lib, "**", "*.kicad_mod")
    for mod in glob.glob(pattern, recursive=True):
        if pkg_name.lower() in os.path.basename(mod).lower():
            return os.path.splitext(os.path.basename(mod))[0]
    return ""


def _attach_footprint(src_lib, fp_name, tgt_sym, m3d):
    """Копирует найденный .kicad_mod в target .pretty и при необходимости
    прописывает в него 3D-модель. Не найдено/не скопировано — компонент остаётся
    без посадочного места (пусто)."""
    import shutil
    src_mod = os.path.join(src_lib, fp_name + ".kicad_mod")
    if not os.path.exists(src_mod):
        return ""
    tgt_pretty = tgt_sym.replace(".kicad_sym", ".pretty")
    os.makedirs(tgt_pretty, exist_ok=True)
    dst = os.path.join(tgt_pretty, fp_name + ".kicad_mod")
    shutil.copyfile(src_mod, dst)
    if m3d:
        text = open(dst, encoding="utf-8").read().rstrip()
        model = (f'\n  (model "{m3d}"\n    (offset (xyz 0 0 0))\n'
                 f'    (scale (xyz 1 1 1))\n    (rotate (xyz 0 0 0))\n  )\n')
        text = text[:-1].rstrip() + model + ")\n" if text.endswith(")") \
            else text + model + ")\n"
        open(dst, "w", encoding="utf-8").write(text)
    return dst


def find_3d(cfg, mpn):
    """Ищет 3D-модель по MPN в настроенных каталогах; пусто, если нет."""
    for d in cfg.get("3d_directories", [os.path.expanduser("~/kicad-gost/3dshapes")]):
        for ext in ("step", "stp", "wrl"):
            hits = glob.glob(os.path.join(d, f"{mpn}*.{ext}"))
            if hits:
                return hits[0]
    return ""



def _choice_str(choice):
    sel = choice.GetSelection()
    return choice.GetString(sel) if sel != wx.NOT_FOUND else ""

class Plugin(pcbnew.ActionPlugin):

    def defaults(self):
        self.name = "Datasheet extractor"
        self.description = "Extract component from datasheet: symbol, footprint, 3D"
        self.show_toolbar_button = True

    def Run(self):
        parent = wx.GetApp().GetTopWindow()
        with Ds2cDialog(parent) as dlg:
            dlg.ShowModal()


class Ds2cDialog(wx.Dialog):

    def __init__(self, parent):
        wx.Dialog.__init__(self, parent, title="Datasheet extractor")
        cfg = settings.load()
        self.t = localization.get({"lang": cfg.get("lang", "en")})
        _ = self.t.gettext

        grid = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
        self.f_lang = wx.Choice(self, choices=["en", "ru"])
        self.f_lang.SetSelection(0 if cfg.get("lang", "en") == "en" else 1)
        self.f_harness = wx.Choice(self, choices=["none (API)", "dsh", "claude"])
        self.f_api = wx.TextCtrl(self, value=cfg.get("api", ""))
        self.f_pdf = wx.TextCtrl(self, value=cfg.get("last_pdf", ""))
        self.f_mpn = wx.TextCtrl(self, value=cfg.get("last_mpn", ""))
        srcs = _source_libs(cfg)
        self.f_src = wx.Choice(self, choices=srcs)
        self.f_src.SetSelection(0)
        tgts = _table_libs()
        shared_tgt = cfg.get("target_library", "")
        if shared_tgt and shared_tgt not in tgts:
            tgts.append(shared_tgt)
        self.f_tgt = wx.Choice(self, choices=tgts or ["(none)"])
        if shared_tgt in tgts:
            self.f_tgt.SetSelection(tgts.index(shared_tgt))
        self.f_wizard = wx.Choice(self, choices=["gost_wizard:gost",
                                                 "gost_wizard:generic", "fallback"])
        rows = [
            (_("Language"), self.f_lang),
            (_("Harness"), self.f_harness),
            (_("API endpoint"), self.f_api),
            (_("Datasheet PDF"), self.f_pdf),
            (_("MPN"), self.f_mpn),
            (_("Source library (footprints + 3D)"), self.f_src),
            (_("Target library"), self.f_tgt),
            (_("Symbol wizard"), self.f_wizard),
        ]
        for label, ctrl in rows:
            grid.Add(wx.StaticText(self, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            grid.Add(ctrl, 1, wx.EXPAND)
        btn_ok = wx.Button(self, wx.ID_OK, _("Run"))
        btn_cancel = wx.Button(self, wx.ID_CANCEL, _("Cancel"))
        btns = wx.BoxSizer(wx.HORIZONTAL)
        btns.AddStretchSpacer()
        btns.Add(btn_ok, 0, wx.ALL, 4)
        btns.Add(btn_cancel, 0, wx.ALL, 4)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(grid, 1, wx.EXPAND | wx.ALL, 8)
        outer.Add(btns, 0, wx.EXPAND)
        self.SetSizerAndFit(outer)
        self.Bind(wx.EVT_BUTTON, self._on_run, btn_ok)

    def _on_run(self, event):
        _ = self.t.gettext
        cfg = settings.save({
            "lang": ["en", "ru"][self.f_lang.GetSelection()],
            "harness": ["none (API)", "dsh", "claude"][self.f_harness.GetSelection()],
            "api": self.f_api.GetValue(),
            "last_pdf": self.f_pdf.GetValue(),
            "last_mpn": self.f_mpn.GetValue(),
            "source_library": _choice_str(self.f_src),
            "target_library": _choice_str(self.f_tgt),
            "wizard": ["gost_wizard:gost", "gost_wizard:generic", "fallback"][
                self.f_wizard.GetSelection()],
        })
        spec, report = None, []
        pdf = self.f_pdf.GetValue()
        if pdf and cfg["api"]:
            try:
                from . import extract
                spec, report = extract.run(pdf, self.f_mpn.GetValue(),
                                           {"base": cfg["api"]})
            except Exception as exc:
                report.append(f"extract: {exc}")
        gen = _gen_module(cfg["wizard"])
        style = "gost" if cfg["wizard"].endswith("gost") else "generic"
        mpn = self.f_mpn.GetValue() or "PART"
        name = (spec.name if spec and spec.name else mpn)
        ref = (spec.gost_code if spec and spec.gost_code else "U")
        pins = [(p.num, p.name) for p in spec.pins] if spec and spec.pins \
            else [("1", ""), ("2", "")]
        tgt = cfg["target_library"]
        if not tgt or tgt == "(none)":
            wx.MessageBox(_("Target library not selected"), _("Datasheet extractor"))
            return
        fp = find_footprint(cfg["source_library"],
                            spec.package.name if spec else "")
        m3d = find_3d(cfg, mpn)
        gen.ensure_lib(tgt)
        gen.append_symbol(tgt, gen.build_symbol(
            name, ref, mpn, pins, fp, style))
        if fp:
            _attach_footprint(cfg["source_library"], fp, tgt, m3d)
        msg = _("Symbol added: %s") % name
        msg += "\n" + _("Footprint: %s") % (fp or _("(empty)"))
        msg += "\n" + _("3D model: %s") % (m3d or _("(empty)"))
        if report:
            msg += "\n" + "; ".join(report)
        wx.MessageBox(msg, _("Datasheet extractor"))
        event.Skip()