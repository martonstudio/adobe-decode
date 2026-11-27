# Masks, text, markers

Function list: the writable attributes and the methods of the After Effects scripting objects MaskPropertyGroup, TextDocument, MarkerValue (After Effects Scripting Guide; the list is `areas/_checklist.json`). Route: `py_aep` 0.20.0, snake_case names.
Proof: `after-effects.md:N` and `aep-decode/AGENTS.md:N` are line numbers in those files. Several of those proofs were run on 0.17.0 (pin note at the end of after-effects.md).
Inherited members (Layer's name and enabled come from PropertyBase; an AVLayer is also a Layer) are listed once, under the object that defines them in the guide.

## Functions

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

## Not done

- `TextDocument.fontObject`: py_aep reads it only (set the font, or the kerning type, through the other attributes)
- `TextDocument.kerning`: py_aep reads it only (set the font, or the kerning type, through the other attributes)
- `MarkerValue.eventCuePoint`: py_aep reads it only
