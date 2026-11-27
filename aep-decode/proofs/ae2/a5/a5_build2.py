import sys
import py_aep
from py_aep.enums import LogType
from py_aep.models.import_options import ImportOptions
out = sys.argv[1]; base = sys.argv[2]
app = py_aep.new("26.0x67", ae_preferences_dir=r"C:\adobe_decode\run\ae2\a5\prefs"); p = app.project
c = p.root_folder.add_comp("A5_COMP2", 64, 64, 1.0, 1.0, 25.0)
s = c.add_solid([1,1,1], "W", 64, 64, 1.0)
c2 = p.root_folder.add_comp("A5_XMPCOMP", 64, 64, 1.0, 1.0, 25.0)
f = p.import_file(ImportOptions(r"C:\adobe_decode\run\ae2\a5\xmp_src.png"))
c2.layers.add(f) if hasattr(c2.layers,"add") else c2.add(f)
def P(n, ext="tif"): return base + chr(92) + n + chr(92) + "f_[#####]." + ext
rq = p.render_queue
def mk(name, comp=c, span=(0, 0.04)):
    it = rq.add(comp); it.output_modules[0].file = P(name)
    it.time_span_start = span[0]; it.time_span_duration = span[1]
    return it
q = {}
for nm, lt in (("logA", LogType.ERRORS_ONLY), ("logB", LogType.ERRORS_AND_SETTINGS), ("logC", LogType.ERRORS_AND_PER_FRAME_INFO)):
    q[nm] = mk(nm, span=(0, 0.08)); q[nm].log_type = lt
q["xmpT"] = mk("xmpT", c2); q["xmpT"].output_modules[0].include_source_xmp = True
q["xmpF"] = mk("xmpF", c2)
q["rsdraft"] = mk("rsdraft"); q["rsdraft"].apply_template("Draft Settings")
q["rsdv"] = mk("rsdv"); q["rsdv"].apply_template("DV Settings")
q["omalpha"] = mk("omalpha"); q["omalpha"].output_modules[0].apply_template("Alpha Only")
q["omphoto"] = mk("omphoto"); q["omphoto"].output_modules[0].apply_template("Photoshop")
q["ctrl"] = mk("ctrl")
for k,v in q.items():
    om=v.output_modules[0]
    try: print(k, v.status.name, om.file[-30:], om.get_setting("Channels"), v.get_setting("Quality"), v.get_setting("Resolution"))
    except Exception as e: print(k, "readerr", e)
p.save(out)
