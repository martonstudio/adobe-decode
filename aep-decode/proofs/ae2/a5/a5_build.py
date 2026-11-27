import sys, os
import py_aep
from py_aep.enums import LogType, PostRenderAction
out = sys.argv[1]; base = sys.argv[2]
app = py_aep.new("26.0x67"); p = app.project
c = p.root_folder.add_comp("A5_COMP", 64, 64, 1.0, 2.0, 25.0)
s = c.add_solid([1,1,1], "W", 64, 64, 1.0)
op = next(x for x in s.transform.properties if x.match_name == "ADBE Opacity")
op.expression = "time*50"
rq = p.render_queue
def P(n): return base + chr(92) + n + chr(92) + "f_[#####].tif"
def mk(name, span=None):
    it = rq.add(c)
    it.output_modules[0].file = P(name)
    if span:
        it.time_span_start = span[0]; it.time_span_duration = span[1]
    return it
q = {}
q["span"] = mk("span", (0.4, 0.8))
d = q["span"].duplicate()
d.output_modules[0].file = P("dup")
q["dup"] = d
q["norender"] = mk("norender", (0, 0.08)); q["norender"].render = False
r = mk("removed", (0, 0.08)); r.remove()
q["log"] = mk("log", (0, 0.08)); q["log"].log_type = LogType.ERRORS_AND_PER_FRAME_INFO
q["res"] = mk("res", (0, 0.04)); q["res"].settings["Resolution"] = [2, 2]
q["res2"] = mk("res2", (0, 0.04)); q["res2"].settings = {"Resolution": [3, 3]}
q["skip"] = mk("skip", (0, 0.4)); q["skip"].skip_frames = 1
q["crop"] = mk("crop", (0, 0.04))
om = q["crop"].output_modules[0]
om.settings["Crop"] = True; om.settings["Crop Top"] = 8; om.settings["Crop Left"] = 4
q["crop2"] = mk("crop2", (0, 0.04))
q["crop2"].output_modules[0].settings = {"Crop": True, "Crop Bottom": 16}
q["start"] = mk("start", (0, 0.08))
q["start"].output_modules[0].settings["Use Comp Frame Number"] = False
q["start"].output_modules[0].settings["Starting #"] = 100
q["omadd"] = mk("omadd_a", (0, 0.04))
o2 = q["omadd"].output_modules[0].parent.add()
o2.file = P("omadd_b"); o2.settings["Crop"] = True; o2.settings["Crop Right"] = 10
q["omrem"] = mk("omrem_a", (0, 0.04))
o3 = q["omrem"].add(); o3.file = P("omrem_b")
o3.remove()
q["xmp"] = mk("xmp", (0, 0.04))
q["xmp"].output_modules[0].include_source_xmp = True
q["post"] = mk("post", (0, 0.04))
q["post"].output_modules[0].post_render_action = PostRenderAction.IMPORT
project = p
for k, v in q.items():
    print(k, v.status, v.time_span_start, v.time_span_duration, v.num_output_modules)
project.save(out)
