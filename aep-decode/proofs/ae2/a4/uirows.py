import sys, os; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a4")
from lib import *
from py_aep import Shape
from py_aep.enums import *
from py_aep.models.properties.marker import MarkerValue
app = py_aep.new("26.0x67"); p = app.project
c = p.root_folder.add_comp("UIROWS", 128, 128, 1.0, 1.0, 25.0)
s = c.add_solid([1,1,1], "S", 128, 128, 1.0)
m = s.masks.add_property("ADBE Mask Atom")
m.locked = True; m.color = [1.0, 0.5, 0.0]; m.mask_feather_falloff = MaskFeatherFalloff.FFO_LINEAR
mv = MarkerValue(comment="c", params={"a": "b"}); mv.label = Label.GREEN
s.marker.set_value_at_time(0.1, mv)
t = c.add_text("Hag"); td = t.text.source_text.value; td.auto_hyphenate = True; td.no_break = True
f = W + r"\uirows.aep"
if os.path.exists(f): os.remove(f)
p.save(f)
mp4 = render(f, "UIROWS", "uirows")
print("render", bool(mp4))
c2 = py_aep.parse(f).project.compositions[0]
l = [x for x in c2.layers if x.name == "S"][0]; mm = l.masks[0] if hasattr(l.masks, "__getitem__") else None
mk = l.masks.properties[0]
print("mask", mk.locked, [round(x, 3) for x in mk.color], mk.mask_feather_falloff)
print("marker", [(int(x.label), x.params) for x in l.markers])
td2 = c2.text_layers[0].text.source_text.value
print("text", td2.auto_hyphenate, td2.no_break)
