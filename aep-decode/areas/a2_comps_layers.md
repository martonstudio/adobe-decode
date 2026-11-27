# Comps and layers

Function list: the writable attributes and the methods of the After Effects scripting objects CompItem, Layer, AVLayer, TextLayer, ShapeLayer, CameraLayer, LightLayer, LayerCollection (After Effects Scripting Guide; the list is `areas/_checklist.json`). Route: `py_aep` 0.20.0, snake_case names.
Proof: `after-effects.md:N` and `aep-decode/AGENTS.md:N` are line numbers in those files. Several of those proofs were run on 0.17.0 (pin note at the end of after-effects.md).
Inherited members (Layer's name and enabled come from PropertyBase; an AVLayer is also a Layer) are listed once, under the object that defines them in the guide.

CameraLayer has no members of its own in the guide.

## Functions

| function | object | py_aep route | status | proof |
|---|---|---|---|---|
| CompItem.bgColor | CompItem | `CompItem.bg_color` (set) | render | a2/grid1.aep, cells pr_bgR / pr_bgB: expression `comp().bgColor` read back the written [0.2, 0.4, 0.6]: R gray 51 (20 %), B gray 153 (60 %) |
| CompItem.counters | CompItem | none | not possible: py_aep 0.20.0 has no way to write counters (tried hasattr on CompItem and a search of the py_aep source: nothing) | no py_aep attribute |
| CompItem.displayStartFrame | CompItem | `CompItem.display_start_frame` (set) | render | a2/grid1.aep, cell pr_dsf: display_start_frame = 50 at 25 fps, expression displayStartTime*10 rendered gray 51 (2.0 s = 20 %) |
| CompItem.displayStartTime | CompItem | `CompItem.display_start_time` (set) | render | a2/grid1.aep, cell pr_dst: display_start_time = 3.0, expression displayStartTime*10 rendered gray 77 (30 %) |
| CompItem.draft3d | CompItem | `CompItem.draft3d` (set) | not done: needs a look in the After Effects UI (left for the user) | a2/grid2.aep: aerender opened and rendered it; draft3d re-reads True. Three shadow cells: shadow pixel 0 with draft3d False and True alike (194 with the light's shadow off), so the final render ignores it. Expressions cannot read it (a2/batt.aep) |
| CompItem.dropFrame | CompItem | `CompItem.drop_frame` (set) | not done: needs a look in the After Effects UI (left for the user) | a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; drop_frame re-reads True. No expression or render effect (a2/batt.aep) |
| CompItem.frameBlending | CompItem | `CompItem.frame_blending` (set) | render | after-effects.md:100,wrapper comp frame_blending = True |
| CompItem.frameDuration | CompItem | `CompItem.frame_rate` (set); py_aep's `CompItem.frame_duration` is the length in frames, not seconds per frame | render | a2/p5.aep: `frame_rate = 10`, expression frameDuration*500 rendered gray 128 (0.1 s). py_aep's `frame_duration` is the comp length in FRAMES (frame_duration = 10 made duration 0.4 s, gray 102; frameDuration stayed 0.04 s, gray 51) |
| CompItem.hideShyLayers | CompItem | `CompItem.hide_shy_layers` (set) | not done: needs a look in the After Effects UI (left for the user) | a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; hide_shy_layers re-reads True. No expression or render effect (a2/batt.aep) |
| CompItem.motionBlur | CompItem | `CompItem.motion_blur` (set) | render | a2/grid2.aep rendered with -RStemplate "Current Settings": comp switch off gave a sharp bar (255 at x 15,16), on gave a blur (26..47 over x 9..21). With "Best Settings" (a2/grid1.aep, cell mbv_off) the switch is ignored: blurred either way |
| CompItem.motionBlurAdaptiveSampleLimit | CompItem | `CompItem.motion_blur_adaptive_sample_limit` (set) | render | a2/grid1.aep: samples 2 with limit 2 gave two separate bars (cell mbv_s2); samples 2 with limit 128 gave the same smooth blur as 16 samples (mbv_s2l128: 26..47 over x 9..21) |
| CompItem.motionBlurSamplesPerFrame | CompItem | `CompItem.motion_blur_samples_per_frame` (set) | render | a2/grid1.aep: samples 2 and limit 2 gave two ghost bars (128 at x 9,10 and 15,16, 0 between); 16 samples gave a smooth blur (cell mbv_a360) |
| CompItem.motionGraphicsTemplateName | CompItem | `CompItem.motion_graphics_template_name` (set) | not done: needs a look in the After Effects UI (left for the user) | a2/p5.aep: aerender opened and rendered comp MG; motion_graphics_template_name re-reads 'A2 TPL' after save and parse. No expression or render effect |
| CompItem.preserveNestedFrameRate | CompItem | `CompItem.preserve_nested_frame_rate` (set) | render | a2/grid1.aep, cells pfrT / pfrC: inner comp at 5 fps, opacity expression min(100, time*500), outer 25 fps frame 1: preserved gray 0 (inner time snapped to 0), not preserved gray 51 |
| CompItem.preserveNestedResolution | CompItem | `CompItem.preserve_nested_resolution` (set) | render | a2/p4.aep, comp PNRP2 rendered with "Current Settings": inner comp with its own Half resolution and a solid edge at x 17: preserved gave the edge at x 18 (half-res grid), not preserved at x 17 |
| CompItem.renderer | CompItem | `CompItem.renderer` (set) | render | a2/p3.aep, comps RND0..3 (3D shadow scene): 'ADBE Calder' pixel (18,18) = 140 against 0 for 'ADBE Advanced 3d'; 'ADBE Ernst' aerender error "Cinema 4D: Render Failed"; 'ADBE Picasso' identical to Advanced 3d |
| CompItem.resolutionFactor | CompItem | `CompItem.resolution_factor` (set) | render | a2/p3.aep, rendered with "Current Settings": resolution_factor [2, 2] on a 64x64 comp gave a 32x32 file (RES), factor [1, 1] gave 64x64 (RES0); "Best Settings" ignores it (64x64) |
| CompItem.shutterAngle | CompItem | `CompItem.shutter_angle` (set) | render | a2/grid1.aep: cell pr_sa angle 90, expression shutterAngle/2 rendered gray 115 (45 %), default 180 gray 231 (pr_sa0); blur width 7 px at 180 against 12 px at 360 (cells mbv_a180, mbv_a360) |
| CompItem.shutterPhase | CompItem | `CompItem.shutter_phase` (set) | render | a2/grid1.aep: cell pr_sp phase -45, expression (shutterPhase+90)/2 rendered gray 57, default 0 gray 115 (pr_sp0); phase 0 moved the blur window 3 px right (cell mbv_ph0) |
| CompItem.workAreaDuration | CompItem | `CompItem.work_area_duration` (set) | render | a2/p3.aep, comp WA (25 frames): work_area_start 0.2, work_area_duration 0.4; aerender without -s/-e wrote 10 frames, last frame gray 143 (t = 0.56 s, expression time*100), Best and Current Settings alike |
| CompItem.workAreaStart | CompItem | `CompItem.work_area_start` (set) | render | a2/p3.aep, comp WA: work_area_start 0.2; aerender without -s/-e wrote 10 frames starting at gray 51 (t = 0.2 s, expression time*100) |
| CompItem.duplicate | CompItem | `CompItem.duplicate` (method) | render | aep-decode/AGENTS.md:183,Verified edits: comp.duplicate(); after-effects.md:92 |
| CompItem.exportAsMotionGraphicsTemplate | CompItem | none | not possible | writes a separate .mogrt file with AE's own packager; py_aep has no route |
| CompItem.getMotionGraphicsTemplateControllerName | CompItem | `CompItem.motion_graphics_template_controller_names` (read) | changes nothing | reads a name; no file change |
| CompItem.setMotionGraphicsControllerName | CompItem | `EssentialGraphicsController.name` (set), from `CompItem.motion_graphics_controllers` | not done: needs a look in the After Effects UI (left for the user) | a2/p5b.aep: renamed through the controller (comp.motion_graphics_controllers[0].name = ...); re-reads 'renamed' after save and parse; aerender opened and rendered comp MG of that file. No expression or render effect |
| CompItem.layer | CompItem | `comp.layers[i]` (read) | changes nothing | lookup; no file change |
| CompItem.openInEssentialGraphics | CompItem | none | not possible | opens a window of the application; nothing in the .aep |
| CompItem.openInViewer | CompItem | none | not possible | opens a window of the application; nothing in the .aep |
| Layer.autoOrient | Layer | `Layer.auto_orient` (set) | render | a2/grid1.aep, cells aoT / aoC: ALONG_PATH on a diagonal path turned a 10x2 bar: pixel (8,8) 255 against 0 without |
| Layer.comment | Layer | `Layer.comment` (set) | not done: needs a look in the After Effects UI (left for the user) | a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; comment 'A2 comment' re-reads after save and parse. An expression cannot read it and it does not change a frame (a2/batt.aep) |
| Layer.inPoint | Layer | `Layer.in_point` (set) | render | after-effects.md:61,Timing: start_time, in_point, out_point; aep-decode/AGENTS.md:189 |
| Layer.label | Layer | `Layer.label` (set) | not done: needs a look in the After Effects UI (left for the user) | a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; label 9 re-reads after save and parse. An expression cannot read it and it does not change a frame (a2/batt.aep) |
| Layer.locked | Layer | `Layer.locked` (set) | not done: needs a look in the After Effects UI (left for the user) | a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; locked True re-reads after save and parse. An expression cannot read it and it does not change a frame (a2/batt.aep) |
| Layer.outPoint | Layer | `Layer.out_point` (set) | render | after-effects.md:61,Timing: start_time, in_point, out_point; aep-decode/AGENTS.md:189 |
| Layer.parent | Layer | `Layer.parent` (set) | render | after-effects.md:76,Parenting: child.parent = p |
| Layer.shy | Layer | `Layer.shy` (set) | not done: needs a look in the After Effects UI (left for the user) | a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; shy True re-reads after save and parse. An expression cannot read it and it does not change a frame (a2/batt.aep) |
| Layer.solo | Layer | `Layer.solo` (set) | render | a2/grid1.aep, cells soloT / soloC: soloed white layer under a grey one rendered 255, without solo 77 |
| Layer.startTime | Layer | `Layer.start_time` (set) | render | after-effects.md:61,Timing: start_time, in_point, out_point; aep-decode/AGENTS.md:189 |
| Layer.stretch | Layer | `Layer.stretch` (set) | render | after-effects.md:115; aep-decode/AGENTS.md:289,Gotchas, verified by render |
| Layer.activeAtTime | Layer | `Layer.active_at_time` (method) | changes nothing | reads a flag at a time; no file change |
| Layer.addGuide | Layer | none | not possible: py_aep 0.20.0 has no way to write a layer guide (tried hasattr add_guide, remove_guide, set_guide on a layer: False) | only CompItem has add_guide and remove_guide in py_aep |
| Layer.applyPreset | Layer | none | not possible | an .ffx preset is applied by AE's own code; py_aep has no preset reader. Replay the preset's effects by match name instead (after-effects.md:59) |
| Layer.copyToComp | Layer | `Layer.copy_to_comp` (method) | render | after-effects.md:63; aep-decode/AGENTS.md:284 |
| Layer.doSceneEditDetection | Layer | none | not possible | AE analyses the footage frames and splits the layer; py_aep cannot analyse media |
| Layer.duplicate | Layer | `Layer.duplicate` (method) | render | aep-decode/AGENTS.md:188,Verified edits: layer.duplicate(); after-effects.md:63 |
| Layer.getGuideAsObject | Layer | none | changes nothing | reads a guide; no file change |
| Layer.moveAfter | Layer | `Layer.move_after` (method) | render | a2/grid1.aep, cells maT / maC: layer C moved after B: top pixel 77 (B) against 153 (C) without |
| Layer.moveBefore | Layer | `Layer.move_before` (method) | render | after-effects.md:66,layer.move_before(other) |
| Layer.moveToBeginning | Layer | `Layer.move_to_beginning` (method) | render | a2/grid1.aep, cells mbT / mbC: bottom white layer moved to the top: 255 against 77 |
| Layer.moveToEnd | Layer | `Layer.move_to_end` (method) | render | aep-decode/AGENTS.md:191,solid.move_to_end() |
| Layer.remove | Layer | `Layer.remove` (method) | render | aep-decode/AGENTS.md:193,comp.layers[0].remove(); after-effects.md:65 |
| Layer.removeGuide | Layer | none | not possible: py_aep 0.20.0 has no way to write a layer guide (tried hasattr add_guide, remove_guide, set_guide on a layer: False) | only CompItem has add_guide and remove_guide in py_aep |
| Layer.setGuide | Layer | none | not possible: py_aep 0.20.0 has no way to write a layer guide (tried hasattr add_guide, remove_guide, set_guide on a layer: False) | only CompItem has add_guide and remove_guide in py_aep |
| Layer.setParentWithJump | Layer | `Layer.set_parent_with_jump` (method) | render | a2/grid1.aep, cells pjT / pjC: child at (8,8) under a parent at (4,4): jump drew it at (12,12) (255, and 0 at (8,8)); `parent =` kept it at (8,8) |
| AVLayer.adjustmentLayer | AVLayer | `AVLayer.adjustment_layer` (set) | render | a2/grid1.aep, cells adjT / adjC: Invert on an adjustment layer over white: centre 0; as a normal grey layer: 127 |
| AVLayer.audioEnabled | AVLayer | `AVLayer.audio_enabled` (set) | render | after-effects.md:65,switching layers and audio on or off |
| AVLayer.blendingMode | AVLayer | `AVLayer.blending_mode` (set) | render | a2/grid1.aep, cells blendT / blendC: grey 0.5 over grey 0.5 with MULTIPLY: 64; NORMAL: 128 |
| AVLayer.collapseTransformation | AVLayer | `AVLayer.collapse_transformation` (set) | render | a2/grid1.aep, cells colT / colC (4x4 precomp at 800 %): collapsed stays 255 to the right edge (x 31); not collapsed fades 239, 207, 175, 143 at x 28..31, and the left ramp differs (16..255 against 72..255) |
| AVLayer.effectsActive | AVLayer | `AVLayer.effects_active` (set) | render | a2/grid1.aep, cells fxT / fxC: Invert on white with effects_active False: 255; True: 0 |
| AVLayer.environmentLayer | AVLayer | `AVLayer.environment_layer` (set) | not done: needs a look in the After Effects UI (left for the user) | a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; environment_layer re-reads True. No expression or render effect found |
| AVLayer.frameBlendingType | AVLayer | `AVLayer.frame_blending_type` (set) | render | after-effects.md:100,inner layer's frame_blending_type |
| AVLayer.guideLayer | AVLayer | `AVLayer.guide_layer` (set) | render | after-effects.md:83,Layer switches: guide_layer, three_d_layer (under Works, tested by rendering) |
| AVLayer.motionBlur | AVLayer | `AVLayer.motion_blur` (set) | render | a2/grid1.aep, cell mbv_lyroff: layer switch off gave a sharp bar (255 at x 15,16); on gave a blur (mbv_a360: 26..47 over x 9..21) |
| AVLayer.preserveTransparency | AVLayer | `AVLayer.preserve_transparency` (set) | render | a2/grid1.aep, cells ptT / ptC: white layer over a half-frame layer: right half 0 with the switch, 255 without |
| AVLayer.quality | AVLayer | `AVLayer.quality` (set) | render | a2/grid2.aep rendered with "Current Settings": rotated solid, wireframe 97 bright pixels against 256; draft 0 anti-aliased levels against 18 at best |
| AVLayer.samplingQuality | AVLayer | `AVLayer.sampling_quality` (set) | render | a2/grid1.aep, cells sqT / sqC (4x4 precomp at 800 %): bicubic edge 109, 75, 42, 13 against bilinear 112, 80, 48, 16 (steps 34, 33, 29 against a straight 32); a small but systematic difference |
| AVLayer.threeDLayer | AVLayer | `AVLayer.three_d_layer` (set) | render | after-effects.md:83,Layer switches: guide_layer, three_d_layer (under Works, tested by rendering) |
| AVLayer.threeDPerChar | AVLayer | `AVLayer.three_d_per_char` (set) | not done: needs a look in the After Effects UI (left for the user) | a2/grid2.aep: aerender opened and rendered it; three_d_per_char re-reads True. Cells t3dT / t3dC (text rotated 60 degrees about Y) have the same bounding box (3..23, 14..19): no render effect without a text animator |
| AVLayer.timeRemapEnabled | AVLayer | `AVLayer.time_remap_enabled` (set) | render | a2/grid1.aep, cells trT / trC: remap keys held at 0.8 s, inner opacity expression time*100: 204 (80 %); no remap at frame 1: 10 |
| AVLayer.trackMatteType | AVLayer | `AVLayer.track_matte_type` (set) | render | after-effects.md:77,layer.set_track_matte(matte, TrackMatteType.LUMA/ALPHA) |
| AVLayer.addToMotionGraphicsTemplate | AVLayer | `AVLayer.add_to_motion_graphics_template` (method) | not done: needs a look in the After Effects UI (left for the user) | a2/p5.aep: can_add True for footage and precomp layers, False for text; the layer was added (controller 'still_1080.png'), re-read after save and parse; aerender opened and rendered comp MG. No render effect |
| AVLayer.addToMotionGraphicsTemplateAs | AVLayer | `AVLayer.add_to_motion_graphics_template_as` (method) | not done: needs a look in the After Effects UI (left for the user) | a2/p5.aep: added a precomp layer as 'ctl name'; the controller name re-reads after save and parse; aerender opened and rendered comp MG. No render effect |
| AVLayer.audioActiveAtTime | AVLayer | `AVLayer.audio_active_at_time` (method) | changes nothing | query; no file change |
| AVLayer.calculateTransformFromPoints | AVLayer | `AVLayer.calculate_transform_from_points` (method) | changes nothing: computes a transform from three points and leaves the layer as it was; py_aep returns it as a dict | a2: 40x20 solid at (50,50), scale 200 %: calculate_transform_from_points([10,30,0],[90,30,0],[10,70,0]) gave position [10,30,0], scale [200,200,100], anchor [0,0,0]; transform unchanged afterwards |
| AVLayer.canAddToMotionGraphicsTemplate | AVLayer | `AVLayer.can_add_to_motion_graphics_template` (method) | changes nothing | query; no file change |
| AVLayer.compPointToSource | AVLayer | `AVLayer.comp_point_to_source` (method) | changes nothing: computes a point at run time; no file change | a2: 40x20 solid at (50,50), scale 200 %: comp_point_to_source([10,30]) gave [0,0], as worked by hand |
| AVLayer.openInViewer | AVLayer | none | not possible | opens a window of the application; nothing in the .aep |
| AVLayer.removeTrackMatte | AVLayer | `AVLayer.remove_track_matte` (method) | render | a2/grid1.aep, cells tmT / tmC: ALPHA matte on the left half, then removed: right half 255; kept: 0 |
| AVLayer.replaceSource | AVLayer | `AVLayer.replace_source` (method) | render | after-effects.md:63; after-effects.md:99,replace_source(comp), 92 layers rendered |
| AVLayer.setTrackMatte | AVLayer | `AVLayer.set_track_matte` (method) | render | after-effects.md:77,layer.set_track_matte(matte, TrackMatteType.LUMA/ALPHA) |
| AVLayer.sourcePointToComp | AVLayer | `AVLayer.source_point_to_comp` (method) | changes nothing: computes a point at run time; no file change | a2: same solid: source_point_to_comp([0,0]) gave [10,30], as worked by hand |
| AVLayer.sourceRectAtTime | AVLayer | `layer.source_rect_at_time` (read) | changes nothing | computes a rectangle; no file change (AE:64 uses it inside an expression that AE evaluates) |
| TextLayer.addAllMaterialOverrides | TextLayer | none | not possible: py_aep 0.20.0 has no way to write material overrides (tried hasattr add_all_material_overrides: False; no such name in its source) | no py_aep attribute |
| ShapeLayer.addAllMaterialOverrides | ShapeLayer | none | not possible: py_aep 0.20.0 has no way to write material overrides (tried hasattr add_all_material_overrides: False; no such name in its source) | no py_aep attribute |
| LightLayer.lightType | LightLayer | `LightLayer.light_type` (set) | render | a2/grid1.aep, cells lt_*: AMBIENT at 50 % flat 128; PARALLEL uniform 243..255; SPOT centre 90, corner 247..0; POINT gradient 247..116; no light 255 |
| LayerCollection.add | LayerCollection | `CompItem.add` | render | after-effects.md:66,comp.add(item) |
| LayerCollection.addBoxText | LayerCollection | `CompItem.add_box_text` | render | aep-decode/AGENTS.md:277,add_box_text with box_text_pos, verified in AE 2027 |
| LayerCollection.addCamera | LayerCollection | `CompItem.add_camera` | render | a2/grid1.aep, cells camT / camC: camera at z -64 with zoom 32 drew a 16 px layer 8 px wide; without a camera 16 px |
| LayerCollection.addLight | LayerCollection | `CompItem.add_light` | render | a2/grid1.aep, cells lt_*: layer lit by the light 128 / 255 / 90 / 200 against 255 unlit |
| LayerCollection.addNull | LayerCollection | `CompItem.add_null` | render | aep-decode/AGENTS.md:192,comp.add_null() |
| LayerCollection.addShape | LayerCollection | `CompItem.add_shape` | render | after-effects.md:64,comp.add_shape() |
| LayerCollection.addSolid | LayerCollection | `CompItem.add_solid` | render | aep-decode/AGENTS.md:190,comp.add_solid(...) |
| LayerCollection.addText | LayerCollection | `CompItem.add_text` | render | aep-decode/AGENTS.md:203,comp.add_text("Hello") |
| LayerCollection.addVerticalBoxText | LayerCollection | `CompItem.add_vertical_box_text` | render | a2/grid1.aep, cells btxV / btxH: 'HHHH' in a 28x28 box: vertical box text bounding box x 15..28, y 3..24; horizontal x 2..22, y 2..7 |
| LayerCollection.addVerticalText | LayerCollection | `CompItem.add_vertical_text` | render | a2/grid1.aep, cells txtV / txtH: 'HHHH' at 8 px: vertical text 4 px wide, 14 tall; horizontal 15 wide, 6 tall |
| LayerCollection.addParametricMesh | LayerCollection | `CompItem.add_parametric_mesh` | not possible: the layer py_aep 0.20.0 writes does not render in After Effects 2026 (tried CUBE and SPHERE, classic and 'ADBE Calder' renderer) | a2/p3.aep comp MESH and a2/p4.aep comps M_sph, M_cube_calder: aerender error "internal verification failure, sorry! {invalid index in indexed group}", no output file |
| LayerCollection.byName | LayerCollection | `comp.layers` filtered by name (read) | changes nothing | lookup; no file change |
| LayerCollection.precompose | LayerCollection | `CompItem.precompose` | render | after-effects.md:63,precompose(indices, name) |

## Not done

- `CompItem.draft3d`: a2/grid2.aep: aerender opened and rendered it; draft3d re-reads True. Three shadow cells: shadow pixel 0 with draft3d False and True alike (194 with the light's shadow off), so the final render ignores it. Expressions cannot read it (a2/batt.aep)
- `CompItem.dropFrame`: a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; drop_frame re-reads True. No expression or render effect (a2/batt.aep)
- `CompItem.hideShyLayers`: a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; hide_shy_layers re-reads True. No expression or render effect (a2/batt.aep)
- `CompItem.motionGraphicsTemplateName`: a2/p5.aep: aerender opened and rendered comp MG; motion_graphics_template_name re-reads 'A2 TPL' after save and parse. No expression or render effect
- `CompItem.setMotionGraphicsControllerName`: a2/p5b.aep: renamed through the controller (comp.motion_graphics_controllers[0].name = ...); re-reads 'renamed' after save and parse; aerender opened and rendered comp MG of that file. No expression or render effect
- `Layer.comment`: a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; comment 'A2 comment' re-reads after save and parse. An expression cannot read it and it does not change a frame (a2/batt.aep)
- `Layer.label`: a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; label 9 re-reads after save and parse. An expression cannot read it and it does not change a frame (a2/batt.aep)
- `Layer.locked`: a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; locked True re-reads after save and parse. An expression cannot read it and it does not change a frame (a2/batt.aep)
- `Layer.shy`: a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; shy True re-reads after save and parse. An expression cannot read it and it does not change a frame (a2/batt.aep)
- `AVLayer.environmentLayer`: a2/grid2.aep, comp UIVALS: aerender opened and rendered the file; environment_layer re-reads True. No expression or render effect found
- `AVLayer.threeDPerChar`: a2/grid2.aep: aerender opened and rendered it; three_d_per_char re-reads True. Cells t3dT / t3dC (text rotated 60 degrees about Y) have the same bounding box (3..23, 14..19): no render effect without a text animator
- `AVLayer.addToMotionGraphicsTemplate`: a2/p5.aep: can_add True for footage and precomp layers, False for text; the layer was added (controller 'still_1080.png'), re-read after save and parse; aerender opened and rendered comp MG. No render effect
- `AVLayer.addToMotionGraphicsTemplateAs`: a2/p5.aep: added a precomp layer as 'ctl name'; the controller name re-reads after save and parse; aerender opened and rendered comp MG. No render effect
