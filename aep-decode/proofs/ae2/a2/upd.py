F = r"C:\adobe_decode\repo\aep-decode\areas\a2_comps_layers.md"
UI = "not done: needs a look in the After Effects UI (left for the user)"
U = {}  # function -> (route or None, status, proof)
def S(f, st, pf, route=None): U[f] = (route, st, pf)
S("CompItem.bgColor", "render", "a2/grid1.aep, cells pr_bgR / pr_bgB: expression `comp().bgColor` read back the written [0.2, 0.4, 0.6]: R gray 51 (20 %), B gray 153 (60 %)")
S("CompItem.displayStartFrame", "render", "a2/grid1.aep, cell pr_dsf: display_start_frame = 50 at 25 fps, expression displayStartTime*10 rendered gray 51 (2.0 s = 20 %)")
S("CompItem.displayStartTime", "render", "a2/grid1.aep, cell pr_dst: display_start_time = 3.0, expression displayStartTime*10 rendered gray 77 (30 %)")
S("CompItem.draft3d", UI, "a2/grid2.aep: aerender opened and rendered it; draft3d re-reads True. Three shadow cells: shadow pixel 0 with draft3d False and True alike (194 with the light's shadow off), so the final render ignores it. Expressions cannot read it (a2/batt.aep)")
S("CompItem.dropFrame", UI, "a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; drop_frame re-reads True. No expression or render effect (a2/batt.aep)")
S("CompItem.frameDuration", "render", "a2/p5.aep: `frame_rate = 10`, expression frameDuration*500 rendered gray 128 (0.1 s). py_aep's `frame_duration` is the comp length in FRAMES (frame_duration = 10 made duration 0.4 s, gray 102; frameDuration stayed 0.04 s, gray 51)", route="`CompItem.frame_rate` (set); py_aep's `CompItem.frame_duration` is the length in frames, not seconds per frame")
S("CompItem.hideShyLayers", UI, "a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; hide_shy_layers re-reads True. No expression or render effect (a2/batt.aep)")
S("CompItem.motionBlur", "render", "a2/grid2.aep rendered with -RStemplate \"Current Settings\": comp switch off gave a sharp bar (255 at x 15,16), on gave a blur (26..47 over x 9..21). With \"Best Settings\" (a2/grid1.aep, cell mbv_off) the switch is ignored: blurred either way")
S("CompItem.motionBlurAdaptiveSampleLimit", "render", "a2/grid1.aep: samples 2 with limit 2 gave two separate bars (cell mbv_s2); samples 2 with limit 128 gave the same smooth blur as 16 samples (mbv_s2l128: 26..47 over x 9..21)")
S("CompItem.motionBlurSamplesPerFrame", "render", "a2/grid1.aep: samples 2 and limit 2 gave two ghost bars (128 at x 9,10 and 15,16, 0 between); 16 samples gave a smooth blur (cell mbv_a360)")
S("CompItem.motionGraphicsTemplateName", UI, "a2/p5.aep: aerender opened and rendered comp MG; motion_graphics_template_name re-reads 'A2 TPL' after save and parse. No expression or render effect")
S("CompItem.preserveNestedFrameRate", "render", "a2/grid1.aep, cells pfrT / pfrC: inner comp at 5 fps, opacity expression min(100, time*500), outer 25 fps frame 1: preserved gray 0 (inner time snapped to 0), not preserved gray 51")
S("CompItem.preserveNestedResolution", "render", "a2/p4.aep, comp PNRP2 rendered with \"Current Settings\": inner comp with its own Half resolution and a solid edge at x 17: preserved gave the edge at x 18 (half-res grid), not preserved at x 17")
S("CompItem.renderer", "render", "a2/p3.aep, comps RND0..3 (3D shadow scene): 'ADBE Calder' pixel (18,18) = 140 against 0 for 'ADBE Advanced 3d'; 'ADBE Ernst' aerender error \"Cinema 4D: Render Failed\"; 'ADBE Picasso' identical to Advanced 3d")
S("CompItem.resolutionFactor", "render", "a2/p3.aep, rendered with \"Current Settings\": resolution_factor [2, 2] on a 64x64 comp gave a 32x32 file (RES), factor [1, 1] gave 64x64 (RES0); \"Best Settings\" ignores it (64x64)")
S("CompItem.shutterAngle", "render", "a2/grid1.aep: cell pr_sa angle 90, expression shutterAngle/2 rendered gray 115 (45 %), default 180 gray 231 (pr_sa0); blur width 7 px at 180 against 12 px at 360 (cells mbv_a180, mbv_a360)")
S("CompItem.shutterPhase", "render", "a2/grid1.aep: cell pr_sp phase -45, expression (shutterPhase+90)/2 rendered gray 57, default 0 gray 115 (pr_sp0); phase 0 moved the blur window 3 px right (cell mbv_ph0)")
S("CompItem.workAreaDuration", "render", "a2/p3.aep, comp WA (25 frames): work_area_start 0.2, work_area_duration 0.4; aerender without -s/-e wrote 10 frames, last frame gray 143 (t = 0.56 s, expression time*100), Best and Current Settings alike")
S("CompItem.workAreaStart", "render", "a2/p3.aep, comp WA: work_area_start 0.2; aerender without -s/-e wrote 10 frames starting at gray 51 (t = 0.2 s, expression time*100)")
S("CompItem.counters", "not possible: py_aep 0.20.0 has no way to write counters (tried hasattr on CompItem and a search of the py_aep source: nothing)", "no py_aep attribute")
S("CompItem.setMotionGraphicsControllerName", UI, "a2/p5b.aep: renamed through the controller (comp.motion_graphics_controllers[0].name = ...); re-reads 'renamed' after save and parse; aerender opened and rendered comp MG of that file. No expression or render effect", route="`EssentialGraphicsController.name` (set), from `CompItem.motion_graphics_controllers`")
S("Layer.autoOrient", "render", "a2/grid1.aep, cells aoT / aoC: ALONG_PATH on a diagonal path turned a 10x2 bar: pixel (8,8) 255 against 0 without")
for f, what in (("comment", "comment 'A2 comment'"), ("label", "label 9"), ("locked", "locked True"), ("shy", "shy True")):
    S("Layer."+f, UI, f"a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; {what} re-reads after save and parse. An expression cannot read it and it does not change a frame (a2/batt.aep)")
S("Layer.solo", "render", "a2/grid1.aep, cells soloT / soloC: soloed white layer under a grey one rendered 255, without solo 77")
S("Layer.moveAfter", "render", "a2/grid1.aep, cells maT / maC: layer C moved after B: top pixel 77 (B) against 153 (C) without")
S("Layer.moveToBeginning", "render", "a2/grid1.aep, cells mbT / mbC: bottom white layer moved to the top: 255 against 77")
S("Layer.setParentWithJump", "render", "a2/grid1.aep, cells pjT / pjC: child at (8,8) under a parent at (4,4): jump drew it at (12,12) (255, and 0 at (8,8)); `parent =` kept it at (8,8)")
S("AVLayer.adjustmentLayer", "render", "a2/grid1.aep, cells adjT / adjC: Invert on an adjustment layer over white: centre 0; as a normal grey layer: 127")
S("AVLayer.blendingMode", "render", "a2/grid1.aep, cells blendT / blendC: grey 0.5 over grey 0.5 with MULTIPLY: 64; NORMAL: 128")
S("AVLayer.collapseTransformation", "render", "a2/grid1.aep, cells colT / colC (4x4 precomp at 800 %): collapsed stays 255 to the right edge (x 31); not collapsed fades 239, 207, 175, 143 at x 28..31, and the left ramp differs (16..255 against 72..255)")
S("AVLayer.effectsActive", "render", "a2/grid1.aep, cells fxT / fxC: Invert on white with effects_active False: 255; True: 0")
S("AVLayer.environmentLayer", UI, "a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; environment_layer re-reads True. No expression or render effect found")
S("AVLayer.motionBlur", "render", "a2/grid1.aep, cell mbv_lyroff: layer switch off gave a sharp bar (255 at x 15,16); on gave a blur (mbv_a360: 26..47 over x 9..21)")
S("AVLayer.preserveTransparency", "render", "a2/grid1.aep, cells ptT / ptC: white layer over a half-frame layer: right half 0 with the switch, 255 without")
S("AVLayer.quality", "render", "a2/grid2.aep rendered with \"Current Settings\": rotated solid, wireframe 97 bright pixels against 256; draft 0 anti-aliased levels against 18 at best")
S("AVLayer.samplingQuality", "render", "a2/grid1.aep, cells sqT / sqC (4x4 precomp at 800 %): bicubic edge 109, 75, 42, 13 against bilinear 112, 80, 48, 16 (steps 34, 33, 29 against a straight 32); a small but systematic difference")
S("AVLayer.threeDPerChar", UI, "a2/grid2.aep: aerender opened and rendered it; three_d_per_char re-reads True. Cells t3dT / t3dC (text rotated 60 degrees about Y) have the same bounding box (3..23, 14..19): no render effect without a text animator")
S("AVLayer.timeRemapEnabled", "render", "a2/grid1.aep, cells trT / trC: remap keys held at 0.8 s, inner opacity expression time*100: 204 (80 %); no remap at frame 1: 10")
S("AVLayer.addToMotionGraphicsTemplate", UI, "a2/p5.aep: can_add True for footage and precomp layers, False for text; the layer was added (controller 'still_1080.png'), re-read after save and parse; aerender opened and rendered comp MG. No render effect")
S("AVLayer.addToMotionGraphicsTemplateAs", UI, "a2/p5.aep: added a precomp layer as 'ctl name'; the controller name re-reads after save and parse; aerender opened and rendered comp MG. No render effect")
S("AVLayer.removeTrackMatte", "render", "a2/grid1.aep, cells tmT / tmC: ALPHA matte on the left half, then removed: right half 255; kept: 0")
S("AVLayer.calculateTransformFromPoints", "changes nothing: computes a transform from three points and leaves the layer as it was; py_aep returns it as a dict", "a2: 40x20 solid at (50,50), scale 200 %: calculate_transform_from_points([10,30,0],[90,30,0],[10,70,0]) gave position [10,30,0], scale [200,200,100], anchor [0,0,0]; transform unchanged afterwards", route="`AVLayer.calculate_transform_from_points` (method)")
S("AVLayer.compPointToSource", "changes nothing: computes a point at run time; no file change", "a2: 40x20 solid at (50,50), scale 200 %: comp_point_to_source([10,30]) gave [0,0], as worked by hand", route="`AVLayer.comp_point_to_source` (method)")
S("AVLayer.sourcePointToComp", "changes nothing: computes a point at run time; no file change", "a2: same solid: source_point_to_comp([0,0]) gave [10,30], as worked by hand", route="`AVLayer.source_point_to_comp` (method)")
for f in ("addGuide", "removeGuide", "setGuide"):
    S("Layer."+f, "not possible: py_aep 0.20.0 has no way to write a layer guide (tried hasattr add_guide, remove_guide, set_guide on a layer: False)", "only CompItem has add_guide and remove_guide in py_aep")
for o in ("TextLayer", "ShapeLayer"):
    S(o+".addAllMaterialOverrides", "not possible: py_aep 0.20.0 has no way to write material overrides (tried hasattr add_all_material_overrides: False; no such name in its source)", "no py_aep attribute")
S("LightLayer.lightType", "render", "a2/grid1.aep, cells lt_*: AMBIENT at 50 % flat 128; PARALLEL uniform 243..255; SPOT centre 90, corner 247..0; POINT gradient 247..116; no light 255")
S("LayerCollection.addCamera", "render", "a2/grid1.aep, cells camT / camC: camera at z -64 with zoom 32 drew a 16 px layer 8 px wide; without a camera 16 px")
S("LayerCollection.addLight", "render", "a2/grid1.aep, cells lt_*: layer lit by the light 128 / 255 / 90 / 200 against 255 unlit")
S("LayerCollection.addVerticalBoxText", "render", "a2/grid1.aep, cells btxV / btxH: 'HHHH' in a 28x28 box: vertical box text bounding box x 15..28, y 3..24; horizontal x 2..22, y 2..7")
S("LayerCollection.addVerticalText", "render", "a2/grid1.aep, cells txtV / txtH: 'HHHH' at 8 px: vertical text 4 px wide, 14 tall; horizontal 15 wide, 6 tall")
S("LayerCollection.addParametricMesh", "not possible: the layer py_aep 0.20.0 writes does not render in After Effects 2026 (tried CUBE and SPHERE, classic and 'ADBE Calder' renderer)", "a2/p3.aep comp MESH and a2/p4.aep comps M_sph, M_cube_calder: aerender error \"internal verification failure, sorry! {invalid index in indexed group}\", no output file")
txt = open(F, encoding="utf-8").read().split("\n")
done = set(); out = []
for ln in txt:
    if ln.startswith("| ") and not ln.startswith("| function") and not ln.startswith("|---"):
        c = [x.strip() for x in ln.strip().strip("|").split(" | ")]
        if len(c) == 5 and c[0] in U:
            route, st, pf = U[c[0]]
            ln = f"| {c[0]} | {c[1]} | {route or c[2]} | {st} | {pf} |"; done.add(c[0])
    out.append(ln)
print("updated", len(done), "missing", set(U) - done)
txt = "\n".join(out)
head, _ = txt.split("## Not done")
rows = [l for l in head.split("\n") if l.startswith("| ") and "| not done" in l]
nd = []
for l in rows:
    c = [x.strip() for x in l.strip().strip("|").split(" | ")]
    nd.append(f"- `{c[0]}`: {c[4]}")
open(F, "w", encoding="utf-8").write(head + "## Not done\n\n" + "\n".join(nd) + "\n")
print(len(nd), "not done rows left")
