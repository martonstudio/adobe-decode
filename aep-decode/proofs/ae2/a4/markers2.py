import sys, os; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a4")
from lib import *
from py_aep.models.properties.marker import MarkerValue
from py_aep.enums import Label
app = py_aep.new("26.0x67"); p = app.project
c = p.root_folder.add_comp("MARK2", 256, 128, 1.0, 2.0, 25.0)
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
K = "thisComp.layer('M').marker.key(%d)"
ex = [("typeof label", "(function(v){return typeof v=='undefined'?5:typeof v=='number'?25:typeof v=='string'?45:typeof v=='object'?65:85;})(%s.label)" % (K%1)),
 ("label str len k1", "String(%s.label).length*10" % (K%1)),
 ("label str len k2", "String(%s.label).length*10" % (K%2)),
 ("label num k1", "Number(%s.label)*5" % (K%1)),
 ("label num k2", "Number(%s.label)*5" % (K%2)),
 ("typeof getParameters", "(function(v){return typeof v=='undefined'?5:typeof v=='function'?25:typeof v=='object'?45:65;})(%s.getParameters)" % (K%1)),
 ("typeof params", "(function(v){return typeof v=='undefined'?5:typeof v=='function'?25:typeof v=='object'?45:65;})(%s.params)" % (K%1)),
 ("params count k1", "(function(o){var n=0; for (var q in o) n++; return n*20;})(%s.getParameters())" % (K%1)),
 ("params k len", "(function(o){var n=0; for (var q in o) n+=String(o[q]).length; return n*10;})(%s.getParameters())" % (K%1)),
 ("params2 k len", "(function(o){var n=0; for (var q in o) n+=String(o[q]).length; return n*10;})(%s.getParameters())" % (K%2)),
]
for i, (n, e) in enumerate(ex):
    s = c.add_solid([1,1,1], f"p{i}", 8, 8, 1.0)
    prop(s, "ADBE Position").value = [4 + (i % 32) * 8, 4 + (i // 32) * 8, 0]
    prop(s, "ADBE Opacity").expression = f"var r = 0; try {{ r = {e}; }} catch(err) {{ r = 0; }} r"
f = W + r"\markers2.aep"
if os.path.exists(f): os.remove(f)
p.save(f)
mp4 = render(f, "MARK2", "markers2")
d = frame(mp4, 256, 128)
for i, (n, e) in enumerate(ex):
    tot, *_ = cell(d, 256, (i % 32) * 8 + 2, (i // 32) * 8 + 2, 4, 4, 0)
    print(n, round(tot / 16 / 2.55, 1))
