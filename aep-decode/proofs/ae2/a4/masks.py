import sys, os; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a4")
from lib import *
from py_aep import Shape
from py_aep.enums import *
app = py_aep.new("26.0x67"); p = app.project
c = p.root_folder.add_comp("MASKS", 256, 256, 1.0, 1.0, 25.0)
c.motion_blur = True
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
# 0 control
addmask(cellsolid(0, "m0"))
# 1 inverted
addmask(cellsolid(1, "m1"), inverted=True)
# 2 subtract
addmask(cellsolid(2, "m2"), mask_mode=MaskMode.SUBTRACT)
# 3 none
addmask(cellsolid(3, "m3"), mask_mode=MaskMode.NONE)
# 4 intersect
s = cellsolid(4, "m4"); addmask(s); addmask(s, rect(32,32,64,64), mask_mode=MaskMode.INTERSECT)
# 5 difference
s = cellsolid(5, "m5"); addmask(s); addmask(s, rect(32,32,64,64), mask_mode=MaskMode.DIFFERENCE)
# 6 darken: mask1 op100, mask2 op50
s = cellsolid(6, "m6"); addmask(s); m2 = addmask(s, rect(32,32,64,64), mask_mode=MaskMode.DARKEN); m2["ADBE Mask Opacity"].value = 50.0
# 7 lighten vs add: both 50%
s = cellsolid(7, "m7"); m1 = addmask(s); m1["ADBE Mask Opacity"].value = 50.0
m2 = addmask(s, rect(32,32,64,64), mask_mode=MaskMode.LIGHTEN); m2["ADBE Mask Opacity"].value = 50.0
# 8 add vs (7): both ADD 50%
s = cellsolid(8, "m8"); m1 = addmask(s); m1["ADBE Mask Opacity"].value = 50.0
m2 = addmask(s, rect(32,32,64,64)); m2["ADBE Mask Opacity"].value = 50.0
# 9 feather smooth, 10 feather linear
m = addmask(cellsolid(9, "m9"), mask_feather_falloff=MaskFeatherFalloff.FFO_SMOOTH); m["ADBE Mask Feather"].value = [24.0, 24.0]
m = addmask(cellsolid(10, "m10"), mask_feather_falloff=MaskFeatherFalloff.FFO_LINEAR); m["ADBE Mask Feather"].value = [24.0, 24.0]
# 11-13 motion blur OFF / ON / SAME, layer MB on
for i, mb in ((11, MaskMotionBlur.OFF), (12, MaskMotionBlur.ON), (13, MaskMotionBlur.SAME_AS_LAYER)):
    s = cellsolid(i, f"m{i}"); s.motion_blur = True
    m = addmask(s, rect(0,16,24,48), mask_motion_blur=mb)
    sp = m["ADBE Mask Shape"]
    sp.set_value_at_time(0.0, rect(0,16,24,48)); sp.set_value_at_time(0.08, rect(40,16,64,48))
# 14 layer MB OFF + mask mb ON
s = cellsolid(14, "m14"); s.motion_blur = False
m = addmask(s, rect(0,16,24,48), mask_motion_blur=MaskMotionBlur.ON)
sp = m["ADBE Mask Shape"]; sp.set_value_at_time(0.0, rect(0,16,24,48)); sp.set_value_at_time(0.08, rect(40,16,64,48))
# 15 roto bezier
sq = Shape([[8,32],[32,8],[56,32],[32,56]], [[0,0]]*4, [[0,0]]*4, closed=True)
s = cellsolid(15, "m15"); m = addmask(s, sq)
m.roto_bezier = True
f = W + r"\masks.aep"
if os.path.exists(f): os.remove(f)
p.save(f)
mp4 = render(f, "MASKS", "masks", 1, 1)
png(mp4, "masks.png")
d = frame(mp4, 256, 256)
def px(i, x, y):
    X = (i % 4) * 64 + x; Y = (i // 4) * 64 + y
    return d[(Y * 256 + X) * 3]
for i in range(16):
    print(i, "centre", px(i,32,32), "corner", px(i,4,4), "(20,20)", px(i,20,20), "(40,40)", px(i,40,40), "(56,56)", px(i,56,56), "row32:", [px(i,x,32) for x in range(0,64,4)])
