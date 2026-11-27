# After Effects functions: what can be done by editing the .aep

Built by `tools/build_docs.py` from the area files; do not edit by hand.
The function list is the writable attributes and the methods of the After Effects scripting objects for the project, items, sources, layers, properties, keyframes, effects, masks, text, markers, import options and the render queue (After Effects Scripting Guide, `areas/_checklist.json`). The route is `py_aep` 0.20.0. No After Effects was run to make this table: each status comes from what `after-effects.md` and `AGENTS.md` record.

Status words, as each area used them:
- render: a file written by the route was rendered by `aerender` (After Effects opened it) and the result was checked.
- readback: After Effects opened a file written by the route and reported the value.
- unverified: `py_aep` can write it, but no run is recorded, or only a `py_aep` re-parse.
- not possible: the value does not live in the .aep (application state, UI state, a runtime action), or After Effects itself must do it; the row says why.
- changes nothing: a method that only reads or acts at runtime and does not change the saved file.
- not done: `py_aep` has no way to write it.

## Rows per status

| area | render | readback | unverified | not possible | changes nothing | not done | other |
|---|---|---|---|---|---|---|---|
| Project, items, sources, import options | 16 | 0 | 49 | 11 | 9 | 1 | 0 |
| Comps and layers | 26 | 0 | 48 | 6 | 8 | 10 | 0 |
| Properties, keyframes, expressions, effects by match name | 12 | 0 | 20 | 4 | 24 | 3 | 0 |
| Masks, text, markers | 8 | 0 | 48 | 0 | 6 | 3 | 0 |
| Render queue and output modules | 0 | 0 | 19 | 9 | 6 | 0 | 0 |

## Project, items, sources, import options

Source: `areas/a1_project_items.md`.

| function | object | py_aep route | status | proof |
|---|---|---|---|---|
| Project.bitsPerChannel | Project | `Project.bits_per_channel` (set) | unverified | py_aep writes it; no run recorded |
| Project.compensateForSceneReferredProfiles | Project | `Project.compensate_for_scene_referred_profiles` (set) | unverified | py_aep writes it; no run recorded |
| Project.displayStartFrame | Project | `Project.display_start_frame` (set) | unverified | py_aep writes it; no run recorded |
| Project.expressionEngine | Project | `Project.expression_engine` (set) | unverified | py_aep writes it; no run recorded |
| Project.feetFramesFilmType | Project | `Project.feet_frames_film_type` (set) | unverified | py_aep writes it; no run recorded |
| Project.footageTimecodeDisplayStartType | Project | `Project.footage_timecode_display_start_type` (set) | unverified | py_aep writes it; no run recorded |
| Project.framesCountType | Project | `Project.frames_count_type` (set) | unverified | py_aep writes it; no run recorded |
| Project.framesUseFeetFrames | Project | `Project.frames_use_feet_frames` (set) | unverified | py_aep writes it; no run recorded |
| Project.gpuAccelType | Project | `Project.gpu_accel_type` (set) | unverified | py_aep writes it; no run recorded |
| Project.linearBlending | Project | `Project.linear_blending` (set) | unverified | py_aep writes it; no run recorded |
| Project.linearizeWorkingSpace | Project | `Project.linearize_working_space` (set) | unverified | py_aep writes it; no run recorded |
| Project.timeDisplayType | Project | `Project.time_display_type` (set) | unverified | py_aep writes it; no run recorded |
| Project.toolType | Project | none | not possible | the selected tool of the application window is UI state, not saved in the project |
| Project.transparencyGridThumbnails | Project | `Project.transparency_grid_thumbnails` (set) | unverified | py_aep writes it; no run recorded |
| Project.workingGamma | Project | `Project.working_gamma` (set) | unverified | py_aep writes it; no run recorded |
| Project.workingSpace | Project | `Project.working_space` (set) | unverified | py_aep writes it; no run recorded |
| Project.xmpPacket | Project | `Project.xmp_packet` (set) | unverified | py_aep writes it; no run recorded |
| Project.autoFixExpressions | Project | `Project.auto_fix_expressions` (method) | unverified | py_aep writes it; no run recorded |
| Project.close | Project | none | not possible | app or dialog action; nothing in the .aep (dialogs, windows and the default import folder are application state) |
| Project.consolidateFootage | Project | `Project.consolidate_footage` (method) | unverified | aep-decode/AGENTS.md:301,untested list |
| Project.importFile | Project | `Project.import_file` (method) | render | after-effects.md:66,import_file + ImportOptions; PNG import rendered in AE 2026 and 2027 (aep-decode/AGENTS.md:PNG footage section) |
| Project.importFileWithDialog | Project | none | not possible | app or dialog action; nothing in the .aep (dialogs, windows and the default import folder are application state) |
| Project.importPlaceholder | Project | `Project.import_placeholder` (method) | unverified | py_aep writes it; no run recorded |
| Project.item | Project | `project.items` (read) | changes nothing | lookup by index; no file change |
| Project.itemByID | Project | `project.items[id]` (read) | changes nothing | lookup by id; no file change |
| Project.layerByID | Project | `Project.layer_by_id` (method) | changes nothing | lookup by id; no file change |
| Project.listColorProfiles | Project | `Project.list_color_profiles` (method) | changes nothing | reads the colour profile list; no file change |
| Project.reduceProject | Project | `Project.reduce_project` (method) | render | aep-decode/AGENTS.md:180,Verified edits |
| Project.removeUnusedFootage | Project | `Project.remove_unused_footage` (method) | render | aep-decode/AGENTS.md:179,Verified edits |
| Project.replaceFont | Project | `Project.replace_font` (method) | unverified | aep-decode/AGENTS.md:301,untested list |
| Project.save | Project | `Project.save` (method) | render | after-effects.md:70; aep-decode/AGENTS.md:188,189 (every verified edit is saved by project.save and then rendered) |
| Project.saveWithDialog | Project | none | not possible | app or dialog action; nothing in the .aep (dialogs, windows and the default import folder are application state) |
| Project.setDefaultImportFolder | Project | none | not possible | app or dialog action; nothing in the .aep (dialogs, windows and the default import folder are application state) |
| Project.showWindow | Project | none | not possible | app or dialog action; nothing in the .aep (dialogs, windows and the default import folder are application state) |
| Item.comment | Item | `Item.comment` (set) | unverified | py_aep writes it; no run recorded |
| Item.label | Item | `Item.label` (set) | unverified | py_aep writes it; no run recorded |
| Item.name | Item | `Item.name` (set) | render | aep-decode/AGENTS.md:173,Verified edits: rename any item |
| Item.parentFolder | Item | `Item.parent_folder` (set) | render | aep-decode/AGENTS.md:176,Verified edits: move an item into a folder |
| Item.selected | Item | `Item.selected` (read only) | not possible | selection in the Project panel is UI state; py_aep reads it only |
| Item.addGuide | Item | `Item.add_guide` (method) | unverified | py_aep writes it; no run recorded |
| Item.getGuideAsObject | Item | `item.guides` (read) | changes nothing | reads one guide; no file change |
| Item.remove | Item | `Item.remove` (method) | render | aep-decode/AGENTS.md:178,Verified edits: delete an item |
| Item.removeGuide | Item | `Item.remove_guide` (method) | unverified | py_aep writes it; no run recorded |
| Item.setGuide | Item | none | not done | py_aep has add_guide and remove_guide but no set_guide: change a guide by removing and adding it |
| AVItem.duration | AVItem | `CompItem.duration` (set) | render | after-effects.md:69; aep-decode/AGENTS.md:184,copy.duration = 2.0 (comp only; a footage duration is read-only in the guide) |
| AVItem.frameDuration | AVItem | `CompItem.frame_duration` (set) | unverified | py_aep writes it; no run recorded |
| AVItem.frameRate | AVItem | `CompItem.frame_rate` (set) | render | aep-decode/AGENTS.md:185,copy.frame_rate = 25 (comp only; a footage item's rate is its source's conform_frame_rate, after-effects.md:79) |
| AVItem.height | AVItem | `CompItem.height` (set) | unverified | py_aep writes it; no run recorded (comp only; footage size is read-only) |
| AVItem.name | AVItem | `AVItem.name` (set) | render | aep-decode/AGENTS.md:173,Verified edits: rename any item |
| AVItem.pixelAspect | AVItem | `CompItem.pixel_aspect`, `FootageItem.pixel_aspect` (set) | unverified | py_aep writes it; no run recorded |
| AVItem.time | AVItem | `AVItem.time` (read only) | not possible | the current time of the item in the viewer is UI state; py_aep reads it only |
| AVItem.useProxy | AVItem | `AVItem.use_proxy` (set) | unverified | py_aep writes it; no run recorded |
| AVItem.width | AVItem | `CompItem.width` (set) | unverified | py_aep writes it; no run recorded (comp only; footage size is read-only) |
| AVItem.setProxy | AVItem | `AVItem.set_proxy` (method) | unverified | py_aep writes it; no run recorded |
| AVItem.setProxyToNone | AVItem | `AVItem.set_proxy_to_none` (method) | unverified | py_aep writes it; no run recorded |
| AVItem.setProxyWithPlaceholder | AVItem | `AVItem.set_proxy_with_placeholder` (method) | unverified | py_aep writes it; no run recorded |
| AVItem.setProxyWithSequence | AVItem | `AVItem.set_proxy_with_sequence` (method) | unverified | py_aep writes it; no run recorded |
| AVItem.setProxyWithSolid | AVItem | `AVItem.set_proxy_with_solid` (method) | unverified | py_aep writes it; no run recorded |
| FootageItem.openInViewer | FootageItem | none | not possible | opens a window of the application; nothing in the .aep |
| FootageItem.replace | FootageItem | `FootageItem.replace` (method) | render | aep-decode/AGENTS.md:177,Verified edits: relink; after-effects.md:101 (.mov, .mp4, .wav, .aif, .jpg; PNG in aep-decode/AGENTS.md:PNG footage section) |
| FootageItem.replaceWithPlaceholder | FootageItem | `FootageItem.replace_with_placeholder` (method) | unverified | py_aep writes it; no run recorded |
| FootageItem.replaceWithSequence | FootageItem | `FootageItem.replace_with_sequence` (method) | unverified | py_aep writes it; no run recorded |
| FootageItem.replaceWithSolid | FootageItem | `FootageItem.replace_with_solid` (method) | unverified | py_aep writes it; no run recorded |
| FolderItem.item | FolderItem | `folder.compositions`, `footages`, `folders` (read) | changes nothing | lookup of a child; no file change |
| ItemCollection.addComp | ItemCollection | `FolderItem.add_comp` | render | after-effects.md:63,folder.add_comp(...) plus comp.add(item) |
| ItemCollection.addFolder | ItemCollection | `FolderItem.add_folder` | render | aep-decode/AGENTS.md:174,175,Verified edits: new folder |
| FootageSource.alphaMode | FootageSource | `FootageSource.alpha_mode` (set) | unverified | py_aep writes it; no run recorded |
| FootageSource.conformFrameRate | FootageSource | `FootageSource.conform_frame_rate` (set) | render | after-effects.md:79,Interpret footage: item.main_source.conform_frame_rate = 30 |
| FootageSource.fieldSeparationType | FootageSource | `FootageSource.field_separation_type` (set) | unverified | py_aep writes it; no run recorded |
| FootageSource.highQualityFieldSeparation | FootageSource | `FootageSource.high_quality_field_separation` (set) | unverified | py_aep writes it; no run recorded |
| FootageSource.invertAlpha | FootageSource | `FootageSource.invert_alpha` (set) | unverified | py_aep writes it; no run recorded |
| FootageSource.loop | FootageSource | `FootageSource.loop` (set) | unverified | py_aep writes it; no run recorded |
| FootageSource.premulColor | FootageSource | `FootageSource.premul_color` (set) | unverified | py_aep writes it; no run recorded |
| FootageSource.removePulldown | FootageSource | `FootageSource.remove_pulldown` (set) | unverified | py_aep writes it; no run recorded |
| FootageSource.guessAlphaMode | FootageSource | none | not possible | AE inspects the footage file and sets the value; py_aep cannot analyse a media file the way AE does |
| FootageSource.guessPulldown | FootageSource | none | not possible | AE inspects the footage file and sets the value; py_aep cannot analyse a media file the way AE does |
| FileSource.reload | FileSource | none | changes nothing | re-reads the file at runtime; no file change |
| SolidSource.color | SolidSource | `SolidSource.color` (set) | unverified | py_aep writes it; the colour given at add_solid is rendered (aep-decode/AGENTS.md:190), a later write to the source is not recorded |
| ImportOptions.file | ImportOptions | `ImportOptions.file` (set) | render | after-effects.md:66,ImportOptions(path) |
| ImportOptions.forceAlphabetical | ImportOptions | `ImportOptions.force_alphabetical` (set) | unverified | py_aep writes it; no run recorded (PNG sequences: aep-decode/AGENTS.md:PNG footage section says unverified) |
| ImportOptions.importAs | ImportOptions | `ImportOptions.import_as` (set) | render | after-effects.md:78,80,ImportAsType.COMP, COMP_CROPPED_LAYERS |
| ImportOptions.rangeEnd | ImportOptions | `ImportOptions.range_end` (set) | unverified | py_aep writes it; no run recorded (PNG sequences: aep-decode/AGENTS.md:PNG footage section says unverified) |
| ImportOptions.rangeStart | ImportOptions | `ImportOptions.range_start` (set) | unverified | py_aep writes it; no run recorded (PNG sequences: aep-decode/AGENTS.md:PNG footage section says unverified) |
| ImportOptions.sequence | ImportOptions | `ImportOptions.sequence` (set) | unverified | py_aep writes it; no run recorded (PNG sequences: aep-decode/AGENTS.md:PNG footage section says unverified) |
| ImportOptions.canImportAs | ImportOptions | `ImportOptions.can_import_as` (method) | changes nothing | query; no file change |
| ImportOptions.isFileNameNumbered | ImportOptions | `ImportOptions.is_file_name_numbered` (method) | changes nothing | query; no file change |

### Not done

- `Item.setGuide`: py_aep has add_guide and remove_guide but no set_guide: change a guide by removing and adding it

## Comps and layers

Source: `areas/a2_comps_layers.md`.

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

### Not done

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

## Properties, keyframes, expressions, effects by match name

Source: `areas/a3_properties_keyframes.md`.

| function | object | py_aep route | status | proof |
|---|---|---|---|---|
| PropertyBase.enabled | PropertyBase | `PropertyBase.enabled` (set) | render | after-effects.md:65,switching layers ... on or off; after-effects.md:88,layer style enabled flag, rendered |
| PropertyBase.name | PropertyBase | `PropertyBase.name` (set) | render | aep-decode/AGENTS.md:188,dup.name = "copy"; aep-decode/AGENTS.md:183,copy.name |
| PropertyBase.propertyType | PropertyBase | `PropertyBase.property_type` (read only) | not possible | fixed by what the property is (property, group, layer), not a setting; py_aep reads it |
| PropertyBase.selected | PropertyBase | `PropertyBase.selected` (read only) | not possible | selection is UI state; py_aep reads it only |
| PropertyBase.duplicate | PropertyBase | `PropertyBase.duplicate` (method) | unverified | py_aep writes it; no run recorded |
| PropertyBase.moveTo | PropertyBase | `PropertyBase.move_to` (method) | unverified | py_aep writes it; no run recorded |
| PropertyBase.propertyGroup | PropertyBase | `prop.parent_property` (read) | changes nothing | returns an ancestor group; no file change |
| PropertyBase.remove | PropertyBase | `PropertyBase.remove` (method) | render | aep-decode/AGENTS.md:209,Verified edits: effects removed; after-effects.md:65 |
| PropertyGroup.addProperty | PropertyGroup | `PropertyGroup.add_property` (method) | render | aep-decode/AGENTS.md:211,effects.add_property(match name); after-effects.md:59,64,effects, shape groups |
| PropertyGroup.canAddProperty | PropertyGroup | `PropertyGroup.can_add_property` (method) | changes nothing | query; no file change (aep-decode/AGENTS.md:210 calls it before add_property) |
| PropertyGroup.addVariableFontAxis | PropertyGroup | `PropertyGroup.add_variable_font_axis` (method) | unverified | py_aep writes it; no run recorded |
| PropertyGroup.property | PropertyGroup | `group[match_name]` or `group.property(...)` (read) | changes nothing | lookup by name or index; no file change |
| Property.dimensionsSeparated | Property | `Property.dimensions_separated` (set) | unverified | after-effects.md:62,the file already had separated position; setting the flag itself is not recorded |
| Property.essentialPropertySource | Property | `Property.essential_property_source` (read only) | not done | py_aep reads it only |
| Property.expression | Property | `Property.expression` (set) | render | after-effects.md:64,Writing .expression works; after-effects.md:84 |
| Property.expressionEnabled | Property | `Property.expression_enabled` (set) | unverified | py_aep writes it; no run recorded |
| Property.propertyValueType | Property | `Property.property_value_type` (read only) | not possible | fixed by the property's definition (number, colour, shape ...), not a setting; py_aep reads it |
| Property.addKey | Property | `Property.add_key` (method) | unverified | py_aep add_key; the proven route is set_value_at_time (aep-decode/AGENTS.md:198) |
| Property.addToMotionGraphicsTemplate | Property | `Property.add_to_motion_graphics_template` (method) | unverified | py_aep writes it; no run recorded |
| Property.addToMotionGraphicsTemplateAs | Property | `Property.add_to_motion_graphics_template_as` (method) | unverified | py_aep writes it; no run recorded |
| Property.canAddToMotionGraphicsTemplate | Property | `Property.can_add_to_motion_graphics_template` (method) | changes nothing | read or query; no file change |
| Property.getInputStageCycleSafeLimit | Property | none | changes nothing | reads a limit; no file change |
| Property.getSeparationFollower | Property | `Property.get_separation_follower` (method) | changes nothing | read; no file change |
| Property.isInterpolationTypeValid | Property | `Property.is_interpolation_type_valid` (method) | changes nothing | read or query; no file change |
| Property.keyInInterpolationType | Property | `prop.keyframes[i].in_interpolation_type` (read) | changes nothing | read; no file change |
| Property.keyInSpatialTangent | Property | `prop.keyframes[i].in_spatial_tangent` (read) | changes nothing | read; no file change |
| Property.keyInTemporalEase | Property | `prop.keyframes[i].in_temporal_ease` (read) | changes nothing | read; no file change |
| Property.keyLabel | Property | `prop.keyframes[i].label` (read) | changes nothing | read; no file change |
| Property.keyOutInterpolationType | Property | `prop.keyframes[i].out_interpolation_type` (read) | changes nothing | read; no file change |
| Property.keyOutSpatialTangent | Property | `prop.keyframes[i].out_spatial_tangent` (read) | changes nothing | read; no file change |
| Property.keyOutTemporalEase | Property | `prop.keyframes[i].out_temporal_ease` (read) | changes nothing | read; no file change |
| Property.keyRoving | Property | `prop.keyframes[i].roving` (read) | changes nothing | read; no file change |
| Property.keySelected | Property | none | changes nothing | read; no file change (selection is UI state) |
| Property.keySpatialAutoBezier | Property | `prop.keyframes[i].spatial_auto_bezier` (read) | changes nothing | read; no file change |
| Property.keySpatialContinuous | Property | `prop.keyframes[i].spatial_continuous` (read) | changes nothing | read; no file change |
| Property.keyTemporalAutoBezier | Property | `prop.keyframes[i].temporal_auto_bezier` (read) | changes nothing | read; no file change |
| Property.keyTemporalContinuous | Property | `prop.keyframes[i].temporal_continuous` (read) | changes nothing | read; no file change |
| Property.keyTime | Property | `prop.keyframes[i].time` (read) | changes nothing | read; no file change |
| Property.keyValue | Property | `prop.keyframes[i].value` (read) | changes nothing | read; no file change |
| Property.nearestKeyIndex | Property | `Property.nearest_key_index` (method) | changes nothing | read or query; no file change |
| Property.removeKey | Property | `Property.remove_key` (method) | unverified | py_aep remove_key; remove_all_keys is a known trap (after-effects.md:114) |
| Property.setAlternateSource | Property | `Property.alternate_source` (set) | unverified | aep-decode/AGENTS.md:285,writing a layer id into a layer parameter: untested |
| Property.setInputLayerAndStage | Property | none | not done | py_aep has no input-stage method |
| Property.setInterpolationTypeAtKey | Property | `Keyframe.in_interpolation_type`, `out_interpolation_type` (set) | render | after-effects.md:68,key.in_interpolation_type / out_interpolation_type = BEZIER |
| Property.setLabelAtKey | Property | `Keyframe.label` (set) | unverified | py_aep writes it; no run recorded |
| Property.setLayerInputStage | Property | none | not done | py_aep has no input-stage method |
| Property.setPropertyParameters | Property | `Property.property_parameters` (set) | unverified | py_aep writes it; no run recorded |
| Property.setRovingAtKey | Property | `Keyframe.roving` (set) | unverified | py_aep writes it; no run recorded |
| Property.setSelectedAtKey | Property | none | not possible | key selection is UI state; py_aep has no selected field |
| Property.setSpatialAutoBezierAtKey | Property | `Keyframe.spatial_auto_bezier` (set) | unverified | py_aep writes it; no run recorded |
| Property.setSpatialContinuousAtKey | Property | `Keyframe.spatial_continuous` (set) | unverified | py_aep writes it; no run recorded |
| Property.setSpatialTangentsAtKey | Property | `Keyframe.in_spatial_tangent`, `out_spatial_tangent` (set) | unverified | after-effects.md:121,advice to zero spatial tangents, not recorded as run |
| Property.setTemporalAutoBezierAtKey | Property | `Keyframe.temporal_auto_bezier` (set) | unverified | py_aep writes it; no run recorded |
| Property.setTemporalContinuousAtKey | Property | `Keyframe.temporal_continuous` (set) | unverified | py_aep writes it; no run recorded |
| Property.setTemporalEaseAtKey | Property | `Keyframe.in_temporal_ease`, `out_temporal_ease` (set) | render | after-effects.md:68,in_temporal_ease / out_temporal_ease = [KeyframeEase(0, influence)] |
| Property.setValue | Property | none | render | aep-decode/AGENTS.md:196,prop.value = [50, 50, 100]; aep-decode/AGENTS.md:150 |
| Property.setValueAtKey | Property | `prop.keyframes[i].value` (set) | unverified | py_aep Keyframe.value; no run recorded |
| Property.setValueAtTime | Property | `Property.set_value_at_time` (method) | render | aep-decode/AGENTS.md:198,199,set_value_at_time; after-effects.md:68 |
| Property.setValuesAtTimes | Property | `Property.set_values_at_times` (method) | unverified | py_aep writes it; no run recorded |
| Property.valueAtTime | Property | `Property.value_at_time` (method) | changes nothing | read or query; no file change |
| effect add by match name | PropertyGroup | `layer.effects.add_property(match)` | render | after-effects.md:59,344 AE effects, no seed on 0.20.0; Invert, Tint, Gaussian Blur, CC Toner rendered; aep-decode/AGENTS.md:215,Adding any effect |
| effect add from the seed | PropertyGroup | `effects_seed.load_seed`, then `add_property` | render | after-effects.md:59,CC Toner in 2026 and 2027, CC Page Turn in 2026 |
| effect parameter value | Property | `effect.property(match).value = x` | render | aep-decode/AGENTS.md:212,Gaussian Blur Blurriness = 25, rendered |

### Not done

- `Property.essentialPropertySource`: py_aep reads it only
- `Property.setInputLayerAndStage`: py_aep has no input-stage method
- `Property.setLayerInputStage`: py_aep has no input-stage method

## Masks, text, markers

Source: `areas/a4_masks_text_markers.md`.

| function | object | py_aep route | status | proof |
|---|---|---|---|---|
| MaskPropertyGroup.color | MaskPropertyGroup | `MaskPropertyGroup.color` (set) | unverified | aep-decode/AGENTS.md:301,masks are in the untested list |
| MaskPropertyGroup.inverted | MaskPropertyGroup | `MaskPropertyGroup.inverted` (set) | unverified | aep-decode/AGENTS.md:301,masks are in the untested list |
| MaskPropertyGroup.locked | MaskPropertyGroup | `MaskPropertyGroup.locked` (set) | unverified | aep-decode/AGENTS.md:301,masks are in the untested list |
| MaskPropertyGroup.maskFeatherFalloff | MaskPropertyGroup | `MaskPropertyGroup.mask_feather_falloff` (set) | unverified | aep-decode/AGENTS.md:301,masks are in the untested list |
| MaskPropertyGroup.maskMode | MaskPropertyGroup | `MaskPropertyGroup.mask_mode` (set) | unverified | aep-decode/AGENTS.md:301,masks are in the untested list |
| MaskPropertyGroup.maskMotionBlur | MaskPropertyGroup | `MaskPropertyGroup.mask_motion_blur` (set) | unverified | aep-decode/AGENTS.md:301,masks are in the untested list |
| MaskPropertyGroup.rotoBezier | MaskPropertyGroup | `MaskPropertyGroup.roto_bezier` (set) | unverified | aep-decode/AGENTS.md:301,masks are in the untested list |
| TextDocument.applyFill | TextDocument | `TextDocument.apply_fill` (set) | render | after-effects.md:82,Text style |
| TextDocument.applyStroke | TextDocument | `TextDocument.apply_stroke` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.autoHyphenate | TextDocument | `TextDocument.auto_hyphenate` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.autoLeading | TextDocument | `TextDocument.auto_leading` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.autoKernType | TextDocument | `TextDocument.auto_kern_type` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.baselineDirection | TextDocument | `TextDocument.baseline_direction` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.boxFirstBaselineAlignmentMinimum | TextDocument | `TextDocument.box_first_baseline_alignment_minimum` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.boxInsetSpacing | TextDocument | `TextDocument.box_inset_spacing` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.boxTextPos | TextDocument | `TextDocument.box_text_pos` (set) | render | aep-decode/AGENTS.md:277,add_box_text with box_text_pos, verified in AE 2027 |
| TextDocument.boxTextSize | TextDocument | `TextDocument.box_text_size` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.digitSet | TextDocument | `TextDocument.digit_set` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.direction | TextDocument | `TextDocument.direction` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.endIndent | TextDocument | `TextDocument.end_indent` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.everyLineComposer | TextDocument | `TextDocument.every_line_composer` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.fauxBold | TextDocument | `TextDocument.faux_bold` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.fauxItalic | TextDocument | `TextDocument.faux_italic` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.fillColor | TextDocument | `TextDocument.fill_color` (set) | render | after-effects.md:82,Text style |
| TextDocument.firstLineIndent | TextDocument | `TextDocument.first_line_indent` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.font | TextDocument | `TextDocument.font` (set) | render | after-effects.md:82,Text style |
| TextDocument.fontBaselineOption | TextDocument | `TextDocument.font_baseline_option` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.fontCapsOption | TextDocument | `TextDocument.font_caps_option` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.fontObject | TextDocument | `TextDocument.font_object` (read only) | not done | py_aep reads it only (set the font, or the kerning type, through the other attributes) |
| TextDocument.fontSize | TextDocument | `TextDocument.font_size` (set) | render | after-effects.md:82,Text style |
| TextDocument.hangingRoman | TextDocument | `TextDocument.hanging_roman` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.justification | TextDocument | `TextDocument.justification` (set) | render | after-effects.md:82,Text style |
| TextDocument.kerning | TextDocument | `TextDocument.kerning` (read only) | not done | py_aep reads it only (set the font, or the kerning type, through the other attributes) |
| TextDocument.leading | TextDocument | `TextDocument.leading` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.leadingType | TextDocument | `TextDocument.leading_type` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.ligature | TextDocument | `TextDocument.ligature` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.lineJoinType | TextDocument | `TextDocument.line_join_type` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.lineOrientation | TextDocument | `TextDocument.line_orientation` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.noBreak | TextDocument | `TextDocument.no_break` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.spaceAfter | TextDocument | `TextDocument.space_after` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.spaceBefore | TextDocument | `TextDocument.space_before` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.startIndent | TextDocument | `TextDocument.start_indent` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.strokeColor | TextDocument | `TextDocument.stroke_color` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.strokeOverFill | TextDocument | `TextDocument.stroke_over_fill` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.strokeWidth | TextDocument | `TextDocument.stroke_width` (set) | unverified | py_aep writes it; no run recorded |
| TextDocument.text | TextDocument | `TextDocument.text` (set) | render | after-effects.md:60; aep-decode/AGENTS.md:204,text changed in place (2025, 2026, 2027 files) |
| TextDocument.tracking | TextDocument | `TextDocument.tracking` (set) | render | after-effects.md:82,Text style |
| TextDocument.characterRange | TextDocument | `TextDocument.character_range` (method) | changes nothing | returns a range object or indexes; no file change |
| TextDocument.composedLineCharacterIndexesAt | TextDocument | `TextDocument.composed_line_character_indexes_at` (method) | changes nothing | returns a range object or indexes; no file change |
| TextDocument.composedLineRange | TextDocument | `TextDocument.composed_line_range` (method) | changes nothing | returns a range object or indexes; no file change |
| TextDocument.paragraphCharacterIndexesAt | TextDocument | `TextDocument.paragraph_character_indexes_at` (method) | changes nothing | returns a range object or indexes; no file change |
| TextDocument.paragraphRange | TextDocument | `TextDocument.paragraph_range` (method) | changes nothing | returns a range object or indexes; no file change |
| TextDocument.resetCharStyle | TextDocument | `TextDocument.reset_char_style` (method) | unverified | py_aep writes it; no run recorded |
| TextDocument.resetParagraphStyle | TextDocument | `TextDocument.reset_paragraph_style` (method) | unverified | py_aep writes it; no run recorded |
| MarkerValue.chapter | MarkerValue | `MarkerValue.chapter` (set) | unverified | after-effects.md:106,AE opens and renders the file; the markers were checked by re-parsing only |
| MarkerValue.comment | MarkerValue | `MarkerValue.comment` (set) | unverified | after-effects.md:106,AE opens and renders the file; the markers were checked by re-parsing only |
| MarkerValue.cuePointName | MarkerValue | `MarkerValue.cue_point_name` (set) | unverified | after-effects.md:106,AE opens and renders the file; the markers were checked by re-parsing only |
| MarkerValue.duration | MarkerValue | `MarkerValue.duration` (set) | unverified | after-effects.md:106,AE opens and renders the file; the markers were checked by re-parsing only |
| MarkerValue.eventCuePoint | MarkerValue | `MarkerValue.event_cue_point` (read only) | not done | py_aep reads it only |
| MarkerValue.frameTarget | MarkerValue | `MarkerValue.frame_target` (set) | unverified | after-effects.md:106,AE opens and renders the file; the markers were checked by re-parsing only |
| MarkerValue.url | MarkerValue | `MarkerValue.url` (set) | unverified | after-effects.md:106,AE opens and renders the file; the markers were checked by re-parsing only |
| MarkerValue.label | MarkerValue | `MarkerValue.label` (set) | unverified | after-effects.md:106,AE opens and renders the file; the markers were checked by re-parsing only |
| MarkerValue.protectedRegion | MarkerValue | `MarkerValue.protected_region` (set) | unverified | after-effects.md:106,AE opens and renders the file; the markers were checked by re-parsing only |
| MarkerValue.getParameters | MarkerValue | `MarkerValue.params` (read) | changes nothing | read; no file change |
| MarkerValue.setParameters | MarkerValue | `MarkerValue.params` (set) | unverified | py_aep writes it; no run recorded |

### Not done

- `TextDocument.fontObject`: py_aep reads it only (set the font, or the kerning type, through the other attributes)
- `TextDocument.kerning`: py_aep reads it only (set the font, or the kerning type, through the other attributes)
- `MarkerValue.eventCuePoint`: py_aep reads it only

## Render queue and output modules

Source: `areas/a5_render_queue.md`.

| function | object | py_aep route | status | proof |
|---|---|---|---|---|
| RenderQueue.queueNotify | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueue.item | RenderQueue | `render_queue.items` (read) | changes nothing | lookup; no file change |
| RenderQueue.pauseRendering | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueue.render | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueue.showWindow | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueue.stopRendering | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueue.queueInAME | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueueItem.logType | RenderQueueItem | `RenderQueueItem.log_type` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.queueItemNotify | RenderQueueItem | `RenderQueueItem.queue_item_notify` (set) | not possible | a per-item notification of the running application, not stored in the .aep |
| RenderQueueItem.render | RenderQueueItem | `RenderQueueItem.render` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.skipFrames | RenderQueueItem | `RenderQueueItem.skip_frames` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.timeSpanDuration | RenderQueueItem | `RenderQueueItem.time_span_duration` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.timeSpanStart | RenderQueueItem | `RenderQueueItem.time_span_start` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.applyTemplate | RenderQueueItem | `RenderQueueItem.apply_template` (method) | unverified | py_aep writes it; no run recorded; templates live in the machine's AE preferences, not the .aep (aep-decode/AGENTS.md:28,How a project is put together) |
| RenderQueueItem.duplicate | RenderQueueItem | `RenderQueueItem.duplicate` (method) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.getSetting | RenderQueueItem | `RenderQueueItem.get_setting` (method) | changes nothing | read; no file change |
| RenderQueueItem.getSettings | RenderQueueItem | `RenderQueueItem.get_settings` (method) | changes nothing | read; no file change |
| RenderQueueItem.outputModule | RenderQueueItem | `item.output_modules` (read) | changes nothing | lookup; no file change |
| RenderQueueItem.remove | RenderQueueItem | `RenderQueueItem.remove` (method) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.saveAsTemplate | RenderQueueItem | none | not possible | a template is saved into the machine's AE preferences, not the .aep |
| RenderQueueItem.setSetting | RenderQueueItem | `RenderQueueItem.settings` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.setSettings | RenderQueueItem | `RenderQueueItem.settings` (set) | unverified | py_aep writes it; no run recorded |
| OutputModule.file | OutputModule | `OutputModule.file` (set) | unverified | py_aep writes it; no run recorded |
| OutputModule.includeSourceXMP | OutputModule | `OutputModule.include_source_xmp` (set) | unverified | py_aep writes it; no run recorded |
| OutputModule.postRenderAction | OutputModule | `OutputModule.post_render_action` (set) | unverified | py_aep writes it; no run recorded |
| OutputModule.applyTemplate | OutputModule | `OutputModule.apply_template` (method) | unverified | py_aep writes it; no run recorded; templates live in the machine's AE preferences, not the .aep (aep-decode/AGENTS.md:28,How a project is put together) |
| OutputModule.getSetting | OutputModule | `OutputModule.get_setting` (method) | changes nothing | read; no file change |
| OutputModule.getSettings | OutputModule | `OutputModule.get_settings` (method) | changes nothing | read; no file change |
| OutputModule.remove | OutputModule | `OutputModule.remove` (method) | unverified | py_aep writes it; no run recorded |
| OutputModule.saveAsTemplate | OutputModule | none | not possible | a template is saved into the machine's AE preferences, not the .aep |
| OutputModule.setSetting | OutputModule | `OutputModule.settings` (set) | unverified | py_aep writes it; no run recorded |
| OutputModule.setSettings | OutputModule | `OutputModule.settings` (set) | unverified | py_aep writes it; no run recorded |
| RQItemCollection.add | RQItemCollection | `RenderQueue.add` | unverified | aep-decode/AGENTS.md:301,adding render queue items is in the untested list; after-effects.md:124,py_aep-made items have no output path |
| OMCollection.add | OMCollection | `RenderQueueItem.add` | unverified | py_aep writes it; no run recorded |

### Not done

none

## Functions of the list that no area table names

- Project, items, sources, import options: none
- Comps and layers: none
- Properties, keyframes, expressions, effects by match name: none
- Masks, text, markers: none
- Render queue and output modules: none
