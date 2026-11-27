import re
F = r"C:\adobe_decode\repo\aep-decode\areas\a3_properties_keyframes.md"
UI = "not done: needs a look in the After Effects UI (left for the user)"
R = "run/ae2/a3/"
U = {
"PropertyBase.duplicate": ("render", R + "t1.aep (build_a3.py, probes 0-2): Invert effect duplicated and renamed Dup2; an expression read effect(2).name.length*10 and rendered 40 (control layer with one effect: error sentinel 100); effect(1) 60"),
"PropertyBase.moveTo": ("render", R + "t1.aep (probes 3-5): Tint named BBBBBB moved to index 0; expression effect(1).name.length*10 rendered 60, effect(2) 30; control layer without the move rendered 30 for effect(1)"),
"PropertyGroup.addVariableFontAxis": ("render", R + "vf1.aep: Bahnschrift wght axis added to a text animator, value 300 / default (none) / 700; aerender white-pixel sum of 'HHH' was 1366 / 1862 / 2422, so After Effects read the axis. Needs fontTools and the font file (font_file argument)"),
"Property.dimensionsSeparated": ("render", R + "t1.aep (probes 6-11): flag set, X and Y follower values 40 and 70; expressions xPosition 40, yPosition 70, position[0] 40; flag only gave xPosition 30; unseparated control xPosition gave the error sentinel 100"),
"Property.essentialPropertySource": ("not possible: py_aep 0.20.0 has no way to write essential_property_source (tried: assigning it raises AttributeError, property has no setter; it reads None on a property that is not an essential property)", R + "explore.py"),
"Property.expressionEnabled": ("render", R + "t1.aep (probes 12-13): static 20 with expression 55; enabled False rendered 20, enabled True rendered 55"),
"Property.addKey": ("render", R + "t1.aep (probes 14-18): add_key(1.0) then add_key(3.0) on Opacity; numKeys 2, key(1).time 1.0, valueAtTime(2) 50"),
"Property.addToMotionGraphicsTemplate": (UI, R + "t4.aep: aerender opened and rendered it; py_aep re-reads comp.motion_graphics_template_controller_names ['Opacity'] after save and parse; Position returns False from can_add; no expression reads the Essential Graphics panel and no render changes"),
"Property.addToMotionGraphicsTemplateAs": (UI, R + "t5.aep: aerender opened and rendered it; py_aep re-reads controller names ['MyOp'] after save and parse; no expression reads the Essential Graphics panel and no render changes"),
"Property.removeKey": ("render", R + "t1.aep (probes 19-23): keys 10/90/70 at 0/1/2 s, remove_key(1); numKeys 2, valueAtTime(1) 40 (control without removal: 3 keys, 90)"),
"Property.setAlternateSource": ("not possible: py_aep 0.20.0 can set alternate_source only on an existing Media Replacement slot and has no way to create one (tried: can_set_alternate_source is False on Opacity and the setter raises ValueError)", R + "build2.py"),
"Property.setInputLayerAndStage": ("not possible: py_aep 0.20.0 has no way to write the input layer and stage (tried: no input-stage name in the py_aep source)", R + "explore.py"),
"Property.setLayerInputStage": ("not possible: py_aep 0.20.0 has no way to write the layer input stage (tried: no input-stage name in the py_aep source)", R + "explore.py"),
"Property.setLabelAtKey": (UI, R + "t4.aep: aerender opened and rendered it; py_aep re-reads key labels LAVENDER (5) and GREEN (9) after save and parse; no expression reads a key label and no render changes"),
"Property.setPropertyParameters": ("render", R + "t3.aep: Dropdown Menu Control set to 5 items, value 5 rendered 5 (expression value*10 = 50); control with the default 3 items and value 5 forced rendered 3 (After Effects clamps), 2 items gave 2. Item names are not readable by an expression"),
"Property.setRovingAtKey": ("render", R + "t1.aep (probes 43-46): 4 keys at 0/1/2/4 s, keys 2 and 3 roving; key(2).time 0.45 s and key(3).time 3.53 s (py_aep wrote 0.444 and 3.556); control without roving 1.0 and 2.0"),
"Property.setSpatialAutoBezierAtKey": ("render", R + "t1.aep (probes 27-34): middle key spatial_auto_bezier True; valueAtTime(0.5) gave x 26.7, y 47.8 against 29.8, 45.1 for the same keys with zero tangents"),
"Property.setSpatialContinuousAtKey": (UI, R + "t1.aep (probes 35-42): aerender opened and rendered it; py_aep re-reads False and True; the rendered path was identical for False and True (valueAtTime 0.75 and 1.25 both x 34.1, y 67.5 / x 67.8, y 77.3), so After Effects draws no difference and no expression reads the flag"),
"Property.setSpatialTangentsAtKey": ("render", R + "t1.aep (probes 27-32): key 0 out tangent [0,40,0], key 1 in tangent [-40,0,0]; valueAtTime(0.5) gave x 13.7, y 56.5 against 29.8, 45.1 for zero tangents"),
"Property.setTemporalAutoBezierAtKey": ("render", R + "t1.aep (probes 47-52): middle key temporal_auto_bezier True on 0/30/100; valueAtTime(0.5) 13.7 and (1.5) 63.5 against 14.9 and 65.5 for the default keys"),
"Property.setTemporalContinuousAtKey": ("render", R + "t1.aep (probes 53-56): key ease in (10, 75) out (90, 25); without the flag velocityAtTime 0.995 gave 10 and 1.005 gave 89; with temporal_continuous True 10 and 12.9 (py_aep wrote out speed 10). The flag byte itself is not readable by an expression; what After Effects rendered is the ease the setter wrote"),
"Property.setValueAtKey": ("render", R + "t1.aep (probes 14-18): keyframes[0].value = 20 and keyframes[1].value = 80 after add_key; key(1).value 20, key(2).value 80"),
"Property.setValuesAtTimes": ("render", R + "t1.aep (probes 24-26): set_values_at_times([0,1,2], [10,60,30]); numKeys 3, key(2).value 60, valueAtTime(1.5) 45"),
}
lines = open(F, encoding="utf-8").read().split("\n")
done = set()
for i, ln in enumerate(lines):
    m = re.match(r"\| (\S+) \| (\S+) \| (.*?) \| (unverified|not done) \| (.*) \|$", ln)
    if m and m.group(1) in U:
        st, pf = U[m.group(1)]
        lines[i] = f"| {m.group(1)} | {m.group(2)} | {m.group(3)} | {st} | {pf} |"
        done.add(m.group(1))
print("missing", set(U) - done)
txt = "\n".join(lines)
head, _ = txt.split("## Not done")
ui = [k for k, (s, _) in U.items() if s == UI]
notes = {
 "Property.addToMotionGraphicsTemplate": "Essential Graphics panel; no expression reads it",
 "Property.addToMotionGraphicsTemplateAs": "Essential Graphics panel; no expression reads it",
 "Property.setLabelAtKey": "key label colour; no expression reads it",
 "Property.setSpatialContinuousAtKey": "flag has no rendered difference; check in the Graph Editor",
}
tail = "## Not done\n\n" + "\n".join(f"- `{k}`: {notes[k]}" for k in ui) + "\n"
open(F, "w", encoding="utf-8").write(head + tail)
