import sys, os; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a4")
from lib import *
from py_aep import Shape
from py_aep.enums import *
app = py_aep.new("26.0x67"); p = app.project
c = p.root_folder.add_comp("MASKS4", 256, 256, 1.0, 1.0, 25.0)
def rect(x0, y0, x1, y1): return Shape([[x0,y0],[x0,y1],[x1,y1],[x1,y0]], [[0,0]]*4, [[0,0]]*4, closed=True)
for i, fo in enumerate((MaskFeatherFalloff.FFO_SMOOTH, MaskFeatherFalloff.FFO_LINEAR, None)):
    s = c.add_solid([1,1,1], f"f{i}", 128, 128, 1.0)
    prop(s, "ADBE Position").value = [(i % 2) * 128 + 64, (i // 2) * 128 + 64, 0]
    m = s.masks.add_property("ADBE Mask Atom")
    m["ADBE Mask Shape"].value = rect(-200, -200, 64, 328)
    m["ADBE Mask Feather"].value = [60.0, 60.0]
    if fo is not None: m.mask_feather_falloff = fo
f = W + r"\masks4.aep"
if os.path.exists(f): os.remove(f)
p.save(f)
mp4 = render(f, "MASKS4", "masks4")
d = frame(mp4, 256, 256)
def px(i, x, y):
    X = (i % 2) * 128 + x; Y = (i // 2) * 128 + y
    return d[(Y * 256 + X) * 3]
for i in range(3): print(i, [px(i, x, 64) for x in range(0, 128, 8)])
