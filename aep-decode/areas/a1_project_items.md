# Project, items, sources, import options

Function list: the writable attributes and the methods of the After Effects scripting objects Project, Item, AVItem, FootageItem, FolderItem, ItemCollection, FootageSource, FileSource, SolidSource, PlaceholderSource, ImportOptions (After Effects Scripting Guide; the list is `areas/_checklist.json`). Route: `py_aep` 0.20.0, snake_case names.
Proof: `after-effects.md:N` and `aep-decode/AGENTS.md:N` are line numbers in those files. Several of those proofs were run on 0.17.0 (pin note at the end of after-effects.md).
Inherited members (Layer's name and enabled come from PropertyBase; an AVLayer is also a Layer) are listed once, under the object that defines them in the guide.

PlaceholderSource has no members of its own in the guide.

## Functions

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

## Not done

- `Item.setGuide`: py_aep has add_guide and remove_guide but no set_guide: change a guide by removing and adding it
