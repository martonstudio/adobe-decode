import sys
import py_aep
from py_aep.models.import_options import ImportOptions
out = sys.argv[1]; base = sys.argv[2]
app = py_aep.new("26.0x67", ae_preferences_dir=r"C:\adobe_decode\run\ae2\a5\prefs"); p = app.project
c = p.root_folder.add_comp("A5_COMP3", 64, 64, 1.0, 1.0, 25.0)
s = c.add_solid([1,1,1], "W", 64, 64, 1.0)
c2 = p.root_folder.add_comp("A5_XMPCOMP3", 64, 64, 1.0, 1.0, 25.0)
f = p.import_file(ImportOptions(r"C:\adobe_decode\run\ae2\a5\xmp_src2.png"))
c2.add(f)
def P(n, ext="tif"): return base + chr(92) + n + chr(92) + "f_[#####]." + ext
rq = p.render_queue
def mk(name, comp=c, span=(0, 0.04), tmpl=None):
    it = rq.add(comp)
    om = it.output_modules[0]
    if tmpl: om.apply_template(tmpl)
    om.file = P(name, "[fileExtension]") if False else base + chr(92) + name + chr(92) + "f_[#####].[fileExtension]" if not tmpl or "H.264" not in tmpl else base + chr(92) + name + chr(92) + "m.[fileExtension]"
    it.time_span_start = span[0]; it.time_span_duration = span[1]
    return it
q = {}
q["omalpha"] = mk("omalpha", tmpl="Alpha Only")
q["omphoto"] = mk("omphoto", tmpl="Photoshop")
H = "H.264 - Match Render Settings - 15 Mbps"
q["h_xmpT"] = mk("h_xmpT", c2, (0, 0.4), H); q["h_xmpT"].output_modules[0].include_source_xmp = True
q["h_xmpF"] = mk("h_xmpF", c2, (0, 0.4), H)
q["h_skip"] = mk("h_skip", c, (0, 0.4), H); q["h_skip"].skip_frames = 1
q["h_ctrl"] = mk("h_ctrl", c, (0, 0.4), H)
for k,v in q.items(): print(k, v.status.name, v.output_modules[0].file)
p.save(out)
