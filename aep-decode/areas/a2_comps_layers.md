# Comps and layers

Function list: the writable attributes and the methods of the After Effects scripting objects CompItem, Layer, AVLayer, TextLayer, ShapeLayer, CameraLayer, LightLayer, LayerCollection (After Effects Scripting Guide; the list is `areas/_checklist.json`). Route: `py_aep` 0.20.0, snake_case names.
Proof: `after-effects.md:N` and `aep-decode/AGENTS.md:N` are line numbers in those files. Several of those proofs were run on 0.17.0 (pin note at the end of after-effects.md).
Inherited members (Layer's name and enabled come from PropertyBase; an AVLayer is also a Layer) are listed once, under the object that defines them in the guide.

CameraLayer has no members of its own in the guide.

## Functions

| function | object | py_aep route | status | proof |
|---|---|---|---|---|
| CompItem.bgColor | CompItem | `CompItem.bg_color` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.counters | CompItem | none | not done | no py_aep attribute |
| CompItem.displayStartFrame | CompItem | `CompItem.display_start_frame` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.displayStartTime | CompItem | `CompItem.display_start_time` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.draft3d | CompItem | `CompItem.draft3d` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.dropFrame | CompItem | `CompItem.drop_frame` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.frameBlending | CompItem | `CompItem.frame_blending` (set) | render | after-effects.md:100,wrapper comp frame_blending = True |
| CompItem.frameDuration | CompItem | `CompItem.frame_duration` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.hideShyLayers | CompItem | `CompItem.hide_shy_layers` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.motionBlur | CompItem | `CompItem.motion_blur` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.motionBlurAdaptiveSampleLimit | CompItem | `CompItem.motion_blur_adaptive_sample_limit` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.motionBlurSamplesPerFrame | CompItem | `CompItem.motion_blur_samples_per_frame` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.motionGraphicsTemplateName | CompItem | `CompItem.motion_graphics_template_name` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.preserveNestedFrameRate | CompItem | `CompItem.preserve_nested_frame_rate` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.preserveNestedResolution | CompItem | `CompItem.preserve_nested_resolution` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.renderer | CompItem | `CompItem.renderer` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.resolutionFactor | CompItem | `CompItem.resolution_factor` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.shutterAngle | CompItem | `CompItem.shutter_angle` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.shutterPhase | CompItem | `CompItem.shutter_phase` (set) | unverified | py_aep writes it; no run recorded |
| CompItem.workAreaDuration | CompItem | `CompItem.work_area_duration` (set) | unverified | after-effects.md:41,the work area follows comp.duration on its own: read, not written |
| CompItem.workAreaStart | CompItem | `CompItem.work_area_start` (set) | unverified | after-effects.md:41,the work area follows comp.duration on its own: read, not written |
| CompItem.duplicate | CompItem | `CompItem.duplicate` (method) | render | aep-decode/AGENTS.md:183,Verified edits: comp.duplicate(); after-effects.md:92 |
| CompItem.exportAsMotionGraphicsTemplate | CompItem | none | not possible | writes a separate .mogrt file with AE's own packager; py_aep has no route |
| CompItem.getMotionGraphicsTemplateControllerName | CompItem | `CompItem.motion_graphics_template_controller_names` (read) | changes nothing | reads a name; no file change |
| CompItem.setMotionGraphicsControllerName | CompItem | none | not done | py_aep exposes controller names read-only |
| CompItem.layer | CompItem | `comp.layers[i]` (read) | changes nothing | lookup; no file change |
| CompItem.openInEssentialGraphics | CompItem | none | not possible | opens a window of the application; nothing in the .aep |
| CompItem.openInViewer | CompItem | none | not possible | opens a window of the application; nothing in the .aep |
| Layer.autoOrient | Layer | `Layer.auto_orient` (set) | unverified | py_aep writes it; no run recorded |
| Layer.comment | Layer | `Layer.comment` (set) | unverified | written by py_aep; the file rendered (after-effects.md:83, listed under Works), but this switch does not change a rendered frame and no After Effects read of it is recorded |
| Layer.inPoint | Layer | `Layer.in_point` (set) | render | after-effects.md:61,Timing: start_time, in_point, out_point; aep-decode/AGENTS.md:189 |
| Layer.label | Layer | `Layer.label` (set) | unverified | after-effects.md:55,read back fine, not yet seen in AE's UI: re-parse only |
| Layer.locked | Layer | `Layer.locked` (set) | unverified | written by py_aep; the file rendered (after-effects.md:83, listed under Works), but this switch does not change a rendered frame and no After Effects read of it is recorded |
| Layer.outPoint | Layer | `Layer.out_point` (set) | render | after-effects.md:61,Timing: start_time, in_point, out_point; aep-decode/AGENTS.md:189 |
| Layer.parent | Layer | `Layer.parent` (set) | render | after-effects.md:76,Parenting: child.parent = p |
| Layer.shy | Layer | `Layer.shy` (set) | unverified | written by py_aep; the file rendered (after-effects.md:83, listed under Works), but this switch does not change a rendered frame and no After Effects read of it is recorded |
| Layer.solo | Layer | `Layer.solo` (set) | unverified | py_aep writes it; no run recorded |
| Layer.startTime | Layer | `Layer.start_time` (set) | render | after-effects.md:61,Timing: start_time, in_point, out_point; aep-decode/AGENTS.md:189 |
| Layer.stretch | Layer | `Layer.stretch` (set) | render | after-effects.md:115; aep-decode/AGENTS.md:289,Gotchas, verified by render |
| Layer.activeAtTime | Layer | `Layer.active_at_time` (method) | changes nothing | reads a flag at a time; no file change |
| Layer.addGuide | Layer | none | not done | py_aep has guide methods on items (add_guide, remove_guide), none on layers |
| Layer.applyPreset | Layer | none | not possible | an .ffx preset is applied by AE's own code; py_aep has no preset reader. Replay the preset's effects by match name instead (after-effects.md:59) |
| Layer.copyToComp | Layer | `Layer.copy_to_comp` (method) | render | after-effects.md:63; aep-decode/AGENTS.md:284 |
| Layer.doSceneEditDetection | Layer | none | not possible | AE analyses the footage frames and splits the layer; py_aep cannot analyse media |
| Layer.duplicate | Layer | `Layer.duplicate` (method) | render | aep-decode/AGENTS.md:188,Verified edits: layer.duplicate(); after-effects.md:63 |
| Layer.getGuideAsObject | Layer | none | changes nothing | reads a guide; no file change |
| Layer.moveAfter | Layer | `Layer.move_after` (method) | unverified | py_aep writes it; no run recorded |
| Layer.moveBefore | Layer | `Layer.move_before` (method) | render | after-effects.md:66,layer.move_before(other) |
| Layer.moveToBeginning | Layer | `Layer.move_to_beginning` (method) | unverified | py_aep writes it; no run recorded |
| Layer.moveToEnd | Layer | `Layer.move_to_end` (method) | render | aep-decode/AGENTS.md:191,solid.move_to_end() |
| Layer.remove | Layer | `Layer.remove` (method) | render | aep-decode/AGENTS.md:193,comp.layers[0].remove(); after-effects.md:65 |
| Layer.removeGuide | Layer | none | not done | py_aep has guide methods on items (add_guide, remove_guide), none on layers |
| Layer.setGuide | Layer | none | not done | py_aep has guide methods on items (add_guide, remove_guide), none on layers |
| Layer.setParentWithJump | Layer | `Layer.set_parent_with_jump` (method) | unverified | py_aep writes it; no run recorded |
| AVLayer.adjustmentLayer | AVLayer | `AVLayer.adjustment_layer` (set) | unverified | py_aep writes it; no run recorded |
| AVLayer.audioEnabled | AVLayer | `AVLayer.audio_enabled` (set) | render | after-effects.md:65,switching layers and audio on or off |
| AVLayer.blendingMode | AVLayer | `AVLayer.blending_mode` (set) | unverified | py_aep writes it; no run recorded |
| AVLayer.collapseTransformation | AVLayer | `AVLayer.collapse_transformation` (set) | unverified | py_aep writes it; no run recorded |
| AVLayer.effectsActive | AVLayer | `AVLayer.effects_active` (set) | unverified | py_aep writes it; no run recorded |
| AVLayer.environmentLayer | AVLayer | `AVLayer.environment_layer` (set) | unverified | py_aep writes it; no run recorded |
| AVLayer.frameBlendingType | AVLayer | `AVLayer.frame_blending_type` (set) | render | after-effects.md:100,inner layer's frame_blending_type |
| AVLayer.guideLayer | AVLayer | `AVLayer.guide_layer` (set) | render | after-effects.md:83,Layer switches: guide_layer, three_d_layer (under Works, tested by rendering) |
| AVLayer.motionBlur | AVLayer | `AVLayer.motion_blur` (set) | unverified | py_aep writes it; no run recorded |
| AVLayer.preserveTransparency | AVLayer | `AVLayer.preserve_transparency` (set) | unverified | py_aep writes it; no run recorded |
| AVLayer.quality | AVLayer | `AVLayer.quality` (set) | unverified | py_aep writes it; no run recorded |
| AVLayer.samplingQuality | AVLayer | `AVLayer.sampling_quality` (set) | unverified | py_aep writes it; no run recorded |
| AVLayer.threeDLayer | AVLayer | `AVLayer.three_d_layer` (set) | render | after-effects.md:83,Layer switches: guide_layer, three_d_layer (under Works, tested by rendering) |
| AVLayer.threeDPerChar | AVLayer | `AVLayer.three_d_per_char` (set) | unverified | py_aep writes it; no run recorded |
| AVLayer.timeRemapEnabled | AVLayer | `AVLayer.time_remap_enabled` (set) | unverified | aep-decode/AGENTS.md:301,time remap is in the untested list; after-effects.md:137 only reads remap values |
| AVLayer.trackMatteType | AVLayer | `AVLayer.track_matte_type` (set) | render | after-effects.md:77,layer.set_track_matte(matte, TrackMatteType.LUMA/ALPHA) |
| AVLayer.addToMotionGraphicsTemplate | AVLayer | `AVLayer.add_to_motion_graphics_template` (method) | unverified | py_aep writes it; no run recorded |
| AVLayer.addToMotionGraphicsTemplateAs | AVLayer | `AVLayer.add_to_motion_graphics_template_as` (method) | unverified | py_aep writes it; no run recorded |
| AVLayer.audioActiveAtTime | AVLayer | `AVLayer.audio_active_at_time` (method) | changes nothing | query; no file change |
| AVLayer.calculateTransformFromPoints | AVLayer | none | not done | py_aep has no such method; the maths could be done by hand from the transform |
| AVLayer.canAddToMotionGraphicsTemplate | AVLayer | `AVLayer.can_add_to_motion_graphics_template` (method) | changes nothing | query; no file change |
| AVLayer.compPointToSource | AVLayer | none | not done | py_aep has no such method; the maths could be done by hand from the transform |
| AVLayer.openInViewer | AVLayer | none | not possible | opens a window of the application; nothing in the .aep |
| AVLayer.removeTrackMatte | AVLayer | `AVLayer.remove_track_matte` (method) | unverified | py_aep writes it; no run recorded |
| AVLayer.replaceSource | AVLayer | `AVLayer.replace_source` (method) | render | after-effects.md:63; after-effects.md:99,replace_source(comp), 92 layers rendered |
| AVLayer.setTrackMatte | AVLayer | `AVLayer.set_track_matte` (method) | render | after-effects.md:77,layer.set_track_matte(matte, TrackMatteType.LUMA/ALPHA) |
| AVLayer.sourcePointToComp | AVLayer | none | not done | py_aep has no such method; the maths could be done by hand from the transform |
| AVLayer.sourceRectAtTime | AVLayer | `layer.source_rect_at_time` (read) | changes nothing | computes a rectangle; no file change (AE:64 uses it inside an expression that AE evaluates) |
| TextLayer.addAllMaterialOverrides | TextLayer | none | not done | py_aep has no material overrides writer (3D materials) |
| ShapeLayer.addAllMaterialOverrides | ShapeLayer | none | not done | py_aep has no material overrides writer (3D materials) |
| LightLayer.lightType | LightLayer | `LightLayer.light_type` (set) | unverified | py_aep writes it; no run recorded |
| LayerCollection.add | LayerCollection | `CompItem.add` | render | after-effects.md:66,comp.add(item) |
| LayerCollection.addBoxText | LayerCollection | `CompItem.add_box_text` | render | aep-decode/AGENTS.md:277,add_box_text with box_text_pos, verified in AE 2027 |
| LayerCollection.addCamera | LayerCollection | `CompItem.add_camera` | unverified | py_aep writes it; no run recorded |
| LayerCollection.addLight | LayerCollection | `CompItem.add_light` | unverified | py_aep writes it; no run recorded |
| LayerCollection.addNull | LayerCollection | `CompItem.add_null` | render | aep-decode/AGENTS.md:192,comp.add_null() |
| LayerCollection.addShape | LayerCollection | `CompItem.add_shape` | render | after-effects.md:64,comp.add_shape() |
| LayerCollection.addSolid | LayerCollection | `CompItem.add_solid` | render | aep-decode/AGENTS.md:190,comp.add_solid(...) |
| LayerCollection.addText | LayerCollection | `CompItem.add_text` | render | aep-decode/AGENTS.md:203,comp.add_text("Hello") |
| LayerCollection.addVerticalBoxText | LayerCollection | `CompItem.add_vertical_box_text` | unverified | py_aep writes it; no run recorded |
| LayerCollection.addVerticalText | LayerCollection | `CompItem.add_vertical_text` | unverified | py_aep writes it; no run recorded |
| LayerCollection.addParametricMesh | LayerCollection | `CompItem.add_parametric_mesh` | unverified | py_aep writes it; no run recorded |
| LayerCollection.byName | LayerCollection | `comp.layers` filtered by name (read) | changes nothing | lookup; no file change |
| LayerCollection.precompose | LayerCollection | `CompItem.precompose` | render | after-effects.md:63,precompose(indices, name) |

## Not done

- `CompItem.counters`: no py_aep attribute
- `CompItem.setMotionGraphicsControllerName`: py_aep exposes controller names read-only
- `Layer.addGuide`: py_aep has guide methods on items (add_guide, remove_guide), none on layers
- `Layer.removeGuide`: py_aep has guide methods on items (add_guide, remove_guide), none on layers
- `Layer.setGuide`: py_aep has guide methods on items (add_guide, remove_guide), none on layers
- `AVLayer.calculateTransformFromPoints`: py_aep has no such method; the maths could be done by hand from the transform
- `AVLayer.compPointToSource`: py_aep has no such method; the maths could be done by hand from the transform
- `AVLayer.sourcePointToComp`: py_aep has no such method; the maths could be done by hand from the transform
- `TextLayer.addAllMaterialOverrides`: py_aep has no material overrides writer (3D materials)
- `ShapeLayer.addAllMaterialOverrides`: py_aep has no material overrides writer (3D materials)
