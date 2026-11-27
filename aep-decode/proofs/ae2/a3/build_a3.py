"""a3 probes: DATA comp holds layers with the edited properties; PROBES (64x64) has one 8x8 white solid per probe,
Opacity = expression reading the value from DATA. Gray level / 2.55 = value."""
import sys, json
import py_aep
from py_aep.enums import KeyframeInterpolationType as KI
from py_aep.models.properties.keyframe_ease import KeyframeEase

out = sys.argv[1]
app = py_aep.new("26.0x67"); proj = app.project
data = proj.root_folder.add_comp("DATA_A3", 100, 100, 1.0, 10.0, 10.0)
pr = proj.root_folder.add_comp("PROBES_A3", 64, 64, 1.0, 1.0, 10.0)
bg = pr.add_solid([0, 0, 0], "bg", 64, 64, 1.0)
probes = []
log = []
def mk(name):
    l = data.add_null(); l.name = name; return l
def P(label, layer, expr, pre=""):
    i = len(probes)
    s = pr.add_solid([1, 1, 1], f"p{i}", 8, 8, 1.0)
    s.transform.position.value = [(i % 8) * 8 + 4, (i // 8) * 8 + 4, 0]
    full = f'try{{var L=comp("DATA_A3").layer("{layer}");{pre}Math.max(0,Math.min(100,({expr})));}}catch(e){{100}}'
    s.transform.opacity.expression = full
    probes.append((i, label, layer, expr))
BEZ = KI.BEZIER

# --- effects: duplicate, move_to
l = mk("FXD"); fx = l.effects.add_property("ADBE Invert"); d = fx.duplicate(); d.name = "Dup2"
log.append(("FXD effects", [e.name for e in l.effects.properties]))
l = mk("FXC"); l.effects.add_property("ADBE Invert")
l = mk("FXM"); a = l.effects.add_property("ADBE Invert"); a.name = "AAA"; b = l.effects.add_property("ADBE Tint"); b.name = "BBBBBB"
log.append(("FXM before", [e.name for e in l.effects.properties])); b.move_to(0)
log.append(("FXM after", [e.name for e in l.effects.properties]))
l = mk("FXN"); a = l.effects.add_property("ADBE Invert"); a.name = "AAA"; b = l.effects.add_property("ADBE Tint"); b.name = "BBBBBB"
P("duplicate: effect(2).name.length*10 (Dup2=40)", "FXD", "L.effect(2).name.length*10")
P("duplicate: effect(1).name.length*10 (Invert=60)", "FXD", "L.effect(1).name.length*10")
P("duplicate control: effect(2) on single-effect layer (error sentinel 100)", "FXC", "L.effect(2).name.length*10")
P("move_to: effect(1).name.length*10 (BBBBBB moved first = 60)", "FXM", "L.effect(1).name.length*10")
P("move_to: effect(2).name.length*10 (AAA = 30)", "FXM", "L.effect(2).name.length*10")
P("move_to control: effect(1).name.length*10 (AAA first = 30)", "FXN", "L.effect(1).name.length*10")

# --- dimensions_separated
l = mk("SEP"); p = l.transform.position; p.value = [30, 60, 0]; p.dimensions_separated = True
fx0 = p.get_separation_follower(0); fy0 = p.get_separation_follower(1)
fx0.value = 40; fy0.value = 70
log.append(("SEP", p.dimensions_separated, fx0.name, fx0.value, fy0.value))
l = mk("SEP2"); p = l.transform.position; p.value = [30, 60, 0]; p.dimensions_separated = True
l = mk("SEPC"); l.transform.position.value = [30, 60, 0]
P("separated: xPosition (40)", "SEP", "L.transform.xPosition")
P("separated: yPosition (70)", "SEP", "L.transform.yPosition")
P("separated: position[0] (40)", "SEP", "L.transform.position[0]")
P("separated flag only: xPosition (30)", "SEP2", "L.transform.xPosition")
P("not separated control: xPosition (error 100 if not available)", "SEPC", "L.transform.xPosition")
P("not separated control: position[0] (30)", "SEPC", "L.transform.position[0]")

# --- expression_enabled
for nm, en in (("EXE0", False), ("EXE1", True)):
    l = mk(nm); o = l.transform.opacity; o.value = 20; o.expression = "55"; o.expression_enabled = en
    log.append((nm, o.expression_enabled))
P("expression_enabled False: opacity (static 20)", "EXE0", "L.transform.opacity")
P("expression_enabled True: opacity (expr 55)", "EXE1", "L.transform.opacity")

# --- add_key, setValueAtKey, remove_key, set_values_at_times
l = mk("AK"); o = l.transform.opacity; o.value = 40
i0 = o.add_key(1.0); o.keyframes[0].value = 20; i1 = o.add_key(3.0); o.keyframes[1].value = 80
log.append(("AK", i0, i1, [(k.time, k.value) for k in o.keyframes]))
P("add_key: numKeys*10 (20)", "AK", "L.transform.opacity.numKeys*10")
P("add_key: key(1).time*10 (10)", "AK", "L.transform.opacity.key(1).time*10")
P("setValueAtKey: key(1).value (20)", "AK", "L.transform.opacity.key(1).value")
P("setValueAtKey: key(2).value (80)", "AK", "L.transform.opacity.key(2).value")
P("add_key: valueAtTime(2) (50)", "AK", "L.transform.opacity.valueAtTime(2)")
for nm, rm in (("RK", True), ("RKC", False)):
    l = mk(nm); o = l.transform.opacity
    for t, v in ((0, 10), (1, 90), (2, 70)): o.set_value_at_time(t, v)
    if rm: o.remove_key(1)
    log.append((nm, [(k.time, k.value) for k in o.keyframes]))
P("remove_key: numKeys*10 (20)", "RK", "L.transform.opacity.numKeys*10")
P("remove_key: key(2).value (70)", "RK", "L.transform.opacity.key(2).value")
P("remove_key: valueAtTime(1) (40)", "RK", "L.transform.opacity.valueAtTime(1)")
P("remove_key control: numKeys*10 (30)", "RKC", "L.transform.opacity.numKeys*10")
P("remove_key control: valueAtTime(1) (90)", "RKC", "L.transform.opacity.valueAtTime(1)")
l = mk("SV"); o = l.transform.opacity; o.set_values_at_times([0, 1, 2], [10, 60, 30])
P("set_values_at_times: numKeys*10 (30)", "SV", "L.transform.opacity.numKeys*10")
P("set_values_at_times: key(2).value (60)", "SV", "L.transform.opacity.key(2).value")
P("set_values_at_times: valueAtTime(1.5) (45)", "SV", "L.transform.opacity.valueAtTime(1.5)")

# --- spatial keys
def poskeys(name, bez=True):
    l = mk(name); p = l.transform.position
    for t, v in ((0, [10, 10, 0]), (1, [50, 80, 0]), (2, [90, 10, 0])): p.set_value_at_time(t, v)
    if bez:
        for k in p.keyframes: k.in_interpolation_type = BEZ; k.out_interpolation_type = BEZ
    return p
poskeys("PLIN", bez=False)
poskeys("PB0")
p = poskeys("PTAN")
p.keyframes[0].out_spatial_tangent = [0, 40, 0]; p.keyframes[1].in_spatial_tangent = [-40, 0, 0]
log.append(("PTAN", p.keyframes[0].out_spatial_tangent, p.keyframes[1].in_spatial_tangent))
p = poskeys("PSAB"); p.keyframes[1].spatial_auto_bezier = True
log.append(("PSAB", p.keyframes[1].spatial_auto_bezier, p.keyframes[1].spatial_continuous, p.keyframes[1].in_spatial_tangent, p.keyframes[1].out_spatial_tangent))
for nm, cont in (("PSC0", False), ("PSC1", True)):
    p = poskeys(nm); k = p.keyframes[1]
    k.spatial_continuous = cont
    k.in_spatial_tangent = [-20, 0, 0]; k.out_spatial_tangent = [20, 30, 0]
    k.spatial_continuous = cont
    log.append((nm, k.spatial_continuous, k.in_spatial_tangent, k.out_spatial_tangent))
for nm in ("PLIN", "PB0", "PTAN", "PSAB"):
    P(f"{nm}: valueAtTime(0.5) x", nm, "L.transform.position.valueAtTime(0.5)[0]")
    P(f"{nm}: valueAtTime(0.5) y", nm, "L.transform.position.valueAtTime(0.5)[1]")
for nm in ("PSC0", "PSC1"):
    P(f"{nm}: valueAtTime(0.75) x", nm, "L.transform.position.valueAtTime(0.75)[0]")
    P(f"{nm}: valueAtTime(0.75) y", nm, "L.transform.position.valueAtTime(0.75)[1]")
    P(f"{nm}: valueAtTime(1.25) x", nm, "L.transform.position.valueAtTime(1.25)[0]")
    P(f"{nm}: valueAtTime(1.25) y", nm, "L.transform.position.valueAtTime(1.25)[1]")
# roving: 4 keys on a line
for nm, rov in (("RV0", False), ("RV1", True)):
    l = mk(nm); p = l.transform.position
    for t, v in ((0, [10, 50, 0]), (1, [20, 50, 0]), (2, [90, 50, 0]), (4, [100, 50, 0])): p.set_value_at_time(t, v)
    for k in p.keyframes: k.in_interpolation_type = BEZ; k.out_interpolation_type = BEZ
    if rov:
        p.keyframes[1].roving = True; p.keyframes[2].roving = True
    log.append((nm, [(k.time, k.value[0], k.roving) for k in p.keyframes]))
    P(f"{nm}: key(2).time*20", nm, "L.transform.position.key(2).time*20")
    P(f"{nm}: key(3).time*20", nm, "L.transform.position.key(3).time*20")

# --- temporal
def opkeys(name, bez=True):
    l = mk(name); o = l.transform.opacity
    for t, v in ((0, 0), (1, 30), (2, 100)): o.set_value_at_time(t, v)
    if bez:
        for k in o.keyframes: k.in_interpolation_type = BEZ; k.out_interpolation_type = BEZ
    return o
opkeys("TLIN", False); opkeys("TB0")
o = opkeys("TAB"); o.keyframes[1].temporal_auto_bezier = True
log.append(("TAB", o.keyframes[1].temporal_auto_bezier, o.keyframes[1].temporal_continuous, o.keyframes[1].in_temporal_ease[0].speed, o.keyframes[1].out_temporal_ease[0].speed))
for nm, cont in (("TC0", False), ("TC1", True)):
    o = opkeys(nm); k = o.keyframes[1]
    k.in_temporal_ease = [KeyframeEase(10, 75)]; k.out_temporal_ease = [KeyframeEase(90, 25)]
    if cont: k.temporal_continuous = True
    log.append((nm, k.temporal_continuous, k.in_temporal_ease[0].speed, k.in_temporal_ease[0].influence, k.out_temporal_ease[0].speed, k.out_temporal_ease[0].influence))
for nm in ("TLIN", "TB0", "TAB"):
    P(f"{nm}: valueAtTime(0.5)", nm, "L.transform.opacity.valueAtTime(0.5)")
    P(f"{nm}: valueAtTime(1.5)", nm, "L.transform.opacity.valueAtTime(1.5)")
for nm in ("TC0", "TC1"):
    P(f"{nm}: velocityAtTime(0.995) in-speed", nm, "L.transform.opacity.velocityAtTime(0.995)")
    P(f"{nm}: velocityAtTime(1.005) out-speed", nm, "L.transform.opacity.velocityAtTime(1.005)")

# --- dropdown menu control
l = mk("DD"); dd = l.effects.add_property("ADBE Dropdown Control"); dd.name = "DDX"
m = next(x for x in dd.properties if x.match_name.endswith("-0001"))
m.property_parameters = ["Alpha", "Bravo", "Charlie", "Delta"]
m.value = 3
log.append(("DD", m.property_parameters, m.value, m.max_value))
P("dropdown: Menu value*10 (30)", "DD", 'L.effect("DDX")(1).value*10')
P("dropdown: propertyParameters.length*10 (40 if readable)", "DD", 'L.effect("DDX")(1).propertyParameters.length*10')
l = mk("DD2"); dd = l.effects.add_property("ADBE Dropdown Control"); dd.name = "DDX"
m2 = next(x for x in dd.properties if x.match_name.endswith("-0001")); m2.value = 3
log.append(("DD2 control", m2.property_parameters, m2.value, m2.max_value))
P("dropdown control (default items): Menu value*10 (3?)", "DD2", 'L.effect("DDX")(1).value*10')

json.dump({"probes": probes, "log": [str(x) for x in log]}, open(out + ".json", "w"), indent=1)
proj.save(out)
for x in log: print(x)
print(len(probes), "probes")
