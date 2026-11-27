import sys, os; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a4")
from lib import *
from py_aep.models.properties.marker import MarkerValue
from py_aep.enums import Label
app = py_aep.new("26.0x67"); p = app.project
c = p.root_folder.add_comp("MARK", 256, 128, 1.0, 2.0, 25.0)
m = c.add_solid([0,0,0], "M", 64, 64, 1.0); m.enabled = False
mvA = MarkerValue(comment="ABCDE", chapter="xyz", url="http://a.b/cd", frame_target="frm", cue_point_name="cuep", params={"k": "vvv"})
mvA.duration = 0.4; mvA.label = Label.BLUE; mvA.protected_region = True
mvB = MarkerValue(comment="AB", chapter="x", url="u", frame_target="f", cue_point_name="c")
mvB.duration = 0.2; mvB.label = Label.RED; mvB.protected_region = False
mvA.navigation = True; mvB.navigation = False
m.marker.set_value_at_time(0.2, mvA)
m.marker.set_value_at_time(1.0, mvB)
print("readback", [(x.comment, x.chapter, x.url, x.frame_target, x.cue_point_name, x.duration, int(x.label), x.protected_region, x.event_cue_point, x.params) for x in m.markers])
# params set later via setter
mvB2 = m.markers[1]; mvB2.params = {"zz": "q"}
print("after params set", m.markers[1].params)
names = [("comment", "v.length*10"), ("chapter", "v.length*10"), ("url", "v.length*5"), ("frameTarget", "v.length*10"), ("cuePointName", "v.length*10"),
         ("duration", "v*100"), ("label", "v*5"), ("protectedRegion", "v?100:20"), ("eventCuePoint", "v?100:20")]
cells = []
for n, e in names:
    for k in (1, 2): cells.append((n, k, e))
# params probes (getParameters, params)
extra = [("getParameters().k len", "thisComp.layer('M').marker.key(1).getParameters().k.length*10"),
         ("getParameters().zz len key2", "thisComp.layer('M').marker.key(2).getParameters().zz.length*10"),
         ("params.k len", "thisComp.layer('M').marker.key(1).params.k.length*10"),
         ("key1 time", "thisComp.layer('M').marker.key(1).time*100"),
         ("key2 time", "thisComp.layer('M').marker.key(2).time*50")]
ex = []
for n, k, e in cells:
    ex.append((f"{n} key{k}", f"(function(v){{ return {e}; }})(thisComp.layer('M').marker.key({k}).{n})"))
ex += extra
for i, (n, e) in enumerate(ex):
    s = c.add_solid([1,1,1], f"p{i}", 8, 8, 1.0)
    prop(s, "ADBE Position").value = [4 + (i % 32) * 8, 4 + (i // 32) * 8, 0]
    prop(s, "ADBE Opacity").expression = f"var r = 0; try {{ r = {e}; }} catch(err) {{ r = 0; }} r"
f = W + r"\markers.aep"
if os.path.exists(f): os.remove(f)
p.save(f)
mp4 = render(f, "MARK", "markers")
d = frame(mp4, 256, 128)
for i, (n, e) in enumerate(ex):
    tot, *_ = cell(d, 256, (i % 32) * 8 + 2, (i // 32) * 8 + 2, 4, 4, 0)
    print(n, round(tot / 16 / 2.55, 1))
