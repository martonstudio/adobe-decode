from h import *
import py_aep.enums as E
from py_aep.models.import_options import ImportOptions
F = E.FieldSeparationType
M = r"C:\adobe_decode\media"
path = os.path.join(W, "e6f.aep")
if os.path.exists(path): os.remove(path)
p = newproj()
names = []
for nm, ft, hq in [("F0", F.OFF, False), ("F1", F.UPPER_FIELD_FIRST, False), ("F2", F.UPPER_FIELD_FIRST, True)]:
    it = p.import_file(ImportOptions(os.path.join(M, "XX"))); s = it.main_source
    s.field_separation_type = ft
    if ft != F.OFF: s.high_quality_field_separation = hq
    c = p.root_folder.add_comp(nm, 640, 360, 1.0, 1.0, 25.0); l = c.add(it)
    prop(l, "ADBE Scale").value = [50.0, 50.0, 100.0]
    prop(l, "ADBE Position").value = [320.0, 180.0, 0.0]
    l.start_time = -2.0
p.save(path)
import hashlib
outs = {}
for nm in ("F0", "F1", "F2"):
    ok, out, errs = render(path, nm, 10, tag="e6f_" + nm); outs[nm] = out; print(nm, ok, errs[:1])
def raw(o):
    return subprocess.run([FF, "-v", "error", "-i", o, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
d = {k: raw(v) for k, v in outs.items()}
def diff(a, b): return sum(abs(x - y) for x, y in zip(d[a], d[b])) / len(d[a])
print("mean abs diff F0-F1", diff("F0", "F1"), "F1-F2", diff("F1", "F2"), "F0-F2", diff("F0", "F2"))
