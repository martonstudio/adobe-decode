import sys, os; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a4")
from lib import *
from py_aep import Shape
from py_aep.enums import *
import inspect
from py_aep.models.properties import shape as shp
print([n for n in dir(shp) if 'eather' in n])
app = py_aep.new("26.0x67"); p = app.project
c = p.root_folder.add_comp("MASKS3", 256, 256, 1.0, 1.0, 25.0)
def rect(x0, y0, x1, y1): return Shape([[x0,y0],[x0,y1],[x1,y1],[x1,y0]], [[0,0]]*4, [[0,0]]*4, closed=True)
def cellsolid(i, name):
    s = c.add_solid([1,1,1], name, 64, 64, 1.0)
    prop(s, "ADBE Position").value = [(i % 4) * 64 + 32, (i // 4) * 64 + 32, 0]
    return s
def addmask(s, shape=None, **kw):
    m = s.masks.add_property("ADBE Mask Atom")
    m["ADBE Mask Shape"].value = shape or rect(16,16,48,48)
    for k, v in kw.items(): setattr(m, k, v)
    return m
sq = Shape([[8,32],[32,8],[56,32],[32,56]], [[0,-14],[-14,0],[0,14],[14,0]], [[0,14],[14,0],[0,-14],[-14,0]], closed=True)
m0 = addmask(cellsolid(0, "r0"), sq); 
m1 = addmask(cellsolid(1, "r1"), sq); m1.roto_bezier = True
print("roto readback", m0.roto_bezier, m1.roto_bezier)
# feather falloff, shape 12..52 feather 40 
for i, fo in ((2, MaskFeatherFalloff.FFO_SMOOTH), (3, MaskFeatherFalloff.FFO_LINEAR)):
    m = addmask(cellsolid(i, f"f{i}"), rect(20,20,44,44)); m["ADBE Mask Feather"].value = [40.0, 40.0]
    m.mask_feather_falloff = fo
    print("falloff readback", m.mask_feather_falloff)
# feather with feather points
from py_aep.models.properties.shape import FeatherPoint
print(inspect.signature(FeatherPoint.__init__))
f = W + r"\masks3.aep"
if os.path.exists(f): os.remove(f)
p.save(f)
mp4 = render(f, "MASKS3", "masks3")
png(mp4, "masks3.png")
d = frame(mp4, 256, 256)
def px(i, x, y):
    X = (i % 4) * 64 + x; Y = (i // 4) * 64 + y
    return d[(Y * 256 + X) * 3]
for i in range(4):
    print(i, "(12,12)", px(i,12,12), "(20,20)", px(i,20,20), "(10,32)", px(i,10,32), "row32:", [px(i,x,32) for x in range(0,64,4)])
