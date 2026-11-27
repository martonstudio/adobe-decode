from h import *
import py_aep.enums as E
from py_aep.models.import_options import ImportOptions
path = os.path.join(W, "e10.aep")
if os.path.exists(path): os.remove(path)
path2 = os.path.join(W, "e10_after.aep")
if os.path.exists(path2): os.remove(path2)
p = newproj()
c = mkcomp(p, "E10", 128, 128, 1.0)
t = c.add_text("Hi"); t.name = "T"
td = t["ADBE Text Properties"]["ADBE Text Document"].value
print("font before", td.font)
td.font = "ArialMT"
t.enabled = False
print("font set", t["ADBE Text Properties"]["ADBE Text Document"].value.font)
cell(c, 0, value=0); cell(c, 1, value=100)
cell(c, 2, expr='thisComp.layer("T").text.sourceText.style.font.length * 5')
print("used", [f for f in p.used_fonts])
r = p.replace_font("ArialMT", "CourierNewPSMT")
print("replace_font ->", r, t["ADBE Text Properties"]["ADBE Text Document"].value.font)
p.save(path)
ok, out, errs = render(path, "E10", 0); print(ok, cells(out, 3), errs[:2])
# control without replace
p2 = newproj(); c2 = mkcomp(p2, "E10", 128, 128, 1.0); t2 = c2.add_text("Hi"); t2.name = "T"
t2["ADBE Text Properties"]["ADBE Text Document"].value.font = "ArialMT"; t2.enabled = False
cell(c2, 0, value=0); cell(c2, 1, value=100); cell(c2, 2, expr='thisComp.layer("T").text.sourceText.style.font.length * 5')
pc = os.path.join(W, "e10_ctrl.aep")
if os.path.exists(pc): os.remove(pc)
p2.save(pc)
ok, out, errs = render(pc, "E10", 0, tag="e10_ctrl"); print("ctrl", ok, cells(out, 3), errs[:2])
