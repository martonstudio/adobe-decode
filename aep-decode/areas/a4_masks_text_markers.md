# Masks, text, markers

Function list: the writable attributes and the methods of the After Effects scripting objects MaskPropertyGroup, TextDocument, MarkerValue (After Effects Scripting Guide; the list is `areas/_checklist.json`). Route: `py_aep` 0.20.0, snake_case names.
Proof: `after-effects.md:N` and `aep-decode/AGENTS.md:N` are line numbers in those files. Several of those proofs were run on 0.17.0 (pin note at the end of after-effects.md).
Inherited members (Layer's name and enabled come from PropertyBase; an AVLayer is also a Layer) are listed once, under the object that defines them in the guide.

## Functions

| function | object | py_aep route | status | proof |
|---|---|---|---|---|
| MaskPropertyGroup.color | MaskPropertyGroup | `MaskPropertyGroup.color` (set) | not done: needs a look in the After Effects UI (left for the user) | aep-decode/proofs/ae2/a4/uirows.aep rendered by aerender (Finished composition); py_aep re-reads [1.0, 0.502, 0.0] after save; the mask outline colour has no render or expression read |
| MaskPropertyGroup.inverted | MaskPropertyGroup | `MaskPropertyGroup.inverted` (set) | render | aep-decode/proofs/ae2/a4/masks.aep, frame 1: control mask centre 255 / corner 0; inverted centre 0 / corner 255 |
| MaskPropertyGroup.locked | MaskPropertyGroup | `MaskPropertyGroup.locked` (set) | not done: needs a look in the After Effects UI (left for the user) | aep-decode/proofs/ae2/a4/uirows.aep rendered by aerender (Finished composition); py_aep re-reads True; no render or expression read |
| MaskPropertyGroup.maskFeatherFalloff | MaskPropertyGroup | `MaskPropertyGroup.mask_feather_falloff` (set) | not done: needs a look in the After Effects UI (left for the user) | aep-decode/proofs/ae2/a4/masks4.aep: smooth, linear and unset falloff rendered the identical feather profile (253,252,250,244,231 ... 3,0 at x=0..120 step 8); py_aep re-reads 7213 (linear), also in aep-decode/proofs/ae2/a4/uirows.aep; no visible effect to measure |
| MaskPropertyGroup.maskMode | MaskPropertyGroup | `MaskPropertyGroup.mask_mode` (set) | render | aep-decode/proofs/ae2/a4/masks.aep, frame 1: SUBTRACT centre 0 / corner 255; NONE all 255; INTERSECT only the overlap 255; DIFFERENCE overlap 0; DARKEN overlap 128; LIGHTEN of two 50% masks overlap 128 vs ADD 192 |
| MaskPropertyGroup.maskMotionBlur | MaskPropertyGroup | `MaskPropertyGroup.mask_motion_blur` (set) | render | aep-decode/proofs/ae2/a4/masks.aep, frame 1, moving mask path, row y=32: OFF sharp (0,0,0,0,0,255,255 ...); ON blurred (0,0,0,0,0,22,122,224,255 ...); SAME_AS_LAYER with layer motion blur on equals ON; layer blur off + mask ON still blurred |
| MaskPropertyGroup.rotoBezier | MaskPropertyGroup | `MaskPropertyGroup.roto_bezier` (set) | render | aep-decode/proofs/ae2/a4/masks3.aep: same handled diamond, roto off vs on: pixel (52,32) 175 vs 255, (10,32) 216 vs 255 (py_aep replaces the handles with the derived ones); a zero-handle diamond (aep-decode/proofs/ae2/a4/masks2.aep) renders the same either way |
| TextDocument.applyFill | TextDocument | `TextDocument.apply_fill` (set) | render | after-effects.md:82,Text style |
| TextDocument.applyStroke | TextDocument | `TextDocument.apply_stroke` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cell 1: stroke on gives mean bright colour (227,0,1) vs control grey (192,192,192); aep-decode/proofs/ae2/a4/readt.aep expression style.applyStroke 100 vs 20 |
| TextDocument.autoHyphenate | TextDocument | `TextDocument.auto_hyphenate` (set) | not done: needs a look in the After Effects UI (left for the user) | aep-decode/proofs/ae2/a4/g3b.aep and aep-decode/proofs/ae2/a4/g3h.aep: hyphenation on/off rendered identical line breaks (sums 322325/322292, same bbox) in narrow justified boxes; aep-decode/proofs/ae2/a4/uirows.aep py_aep re-reads True; not readable by expression |
| TextDocument.autoLeading | TextDocument | `TextDocument.auto_leading` (set) | render | aep-decode/proofs/ae2/a4/g1.aep: leading 60 bottom edge y=111 (cell 7); leading 60 then auto_leading True y=87 = control (cell 8); aep-decode/proofs/ae2/a4/readt.aep style.autoLeading 20 (off) vs 100 (control) |
| TextDocument.autoKernType | TextDocument | `TextDocument.auto_kern_type` (set) | render | aep-decode/proofs/ae2/a4/g3_8.aep, g3_12.aep: AVAVAWAT width max x 137 (NO_AUTO_KERN) vs 126 (METRIC_KERN and OPTICAL_KERN); bright pixels 919 / 913 / 906 |
| TextDocument.baselineDirection | TextDocument | `TextDocument.baseline_direction` (set) | render | aep-decode/proofs/ae2/a4/g3_8.aep: vertical text, default 431 bright px bbox x 93-106; VERTICAL_ROTATED 656 px x 86-108; CROSS_STREAM bbox x 55-144 |
| TextDocument.boxFirstBaselineAlignmentMinimum | TextDocument | `TextDocument.box_first_baseline_alignment_minimum` (set) | render | aep-decode/proofs/ae2/a4/g4.aep (MINIMUM_VALUE_ROMAN): minimum 40 first text row at y=35, minimum 80 at y=75 |
| TextDocument.boxInsetSpacing | TextDocument | `TextDocument.box_inset_spacing` (set) | render | aep-decode/proofs/ae2/a4/g2.aep cell 4: inset 20 moves the text to x 30-113, y 30-68 (control 10-147, y 10-76) |
| TextDocument.boxTextPos | TextDocument | `TextDocument.box_text_pos` (set) | render | aep-decode/AGENTS.md:277,add_box_text with box_text_pos, verified in AE 2027 |
| TextDocument.boxTextSize | TextDocument | `TextDocument.box_text_size` (set) | render | aep-decode/proofs/ae2/a4/g2.aep cell 5: box 100x60 wraps the text at x=93 (control 147) |
| TextDocument.digitSet | TextDocument | `TextDocument.digit_set` (set) | render | aep-decode/proofs/ae2/a4/g4.aep: '123 456' default/ARABIC bright px 321/322, bbox x 12; HINDI and FARSI 317, bbox x 10; aep-decode/proofs/ae2/a4/readt.aep expression style.digitSet differs between ARABIC and default |
| TextDocument.direction | TextDocument | `TextDocument.direction` (set) | render | aep-decode/proofs/ae2/a4/g2.aep cell 13: RIGHT_TO_LEFT paragraph puts the text at x 79-148 in the box (control starts at x 10) |
| TextDocument.endIndent | TextDocument | `TextDocument.end_indent` (set) | render | aep-decode/proofs/ae2/a4/g2.aep cell 1: end indent 40 wraps at x=102 (control 147), 4 lines instead of 3 |
| TextDocument.everyLineComposer | TextDocument | `TextDocument.every_line_composer` (set) | render | aep-decode/proofs/ae2/a4/g3b.aep cells 2-3: every-line composer on breaks 'Lorem ipsum / dolor sit amet', off 'Lorem ipsum dolor / sit amet' (bright px 2012 vs 2023) |
| TextDocument.fauxBold | TextDocument | `TextDocument.faux_bold` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cell 5: 774 bright px vs 614 control; aep-decode/proofs/ae2/a4/readt.aep style.isFauxBold 100 vs 20 |
| TextDocument.fauxItalic | TextDocument | `TextDocument.faux_italic` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cell 6: bbox right edge x=45 vs 42; aep-decode/proofs/ae2/a4/readt.aep style.isFauxItalic 100 vs 20 |
| TextDocument.fillColor | TextDocument | `TextDocument.fill_color` (set) | render | after-effects.md:82,Text style |
| TextDocument.firstLineIndent | TextDocument | `TextDocument.first_line_indent` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cell 14: text starts at x=41 vs 11; aep-decode/proofs/ae2/a4/readt.aep style.firstLineIndent 17 vs 0 |
| TextDocument.font | TextDocument | `TextDocument.font` (set) | render | after-effects.md:82,Text style |
| TextDocument.fontBaselineOption | TextDocument | `TextDocument.font_baseline_option` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cell 11: FONT_FAUXED_SUPERSCRIPT 228 bright px vs 614, bbox y 23-74 vs 24-87 |
| TextDocument.fontCapsOption | TextDocument | `TextDocument.font_caps_option` (set) | render | aep-decode/proofs/ae2/a4/readt.aep expression style.isAllCaps 100 (ALL_CAPS) vs 20; aep-decode/proofs/ae2/a4/g1.aep cell 10 renders the lowercase text as capitals (bbox bottom 80 vs 87) |
| TextDocument.fontObject | TextDocument | `TextDocument.font_object` (read only) | not possible | py_aep 0.20.0 has no way to write it: `td.font_object = 1` raises AttributeError (property has no setter); set the font through TextDocument.font |
| TextDocument.fontSize | TextDocument | `TextDocument.font_size` (set) | render | after-effects.md:82,Text style |
| TextDocument.hangingRoman | TextDocument | `TextDocument.hanging_roman` (set) | render | aep-decode/proofs/ae2/a4/g2.aep cells 11-12: opening quote hangs outside the box, text bbox x starts at 4 vs 10 |
| TextDocument.justification | TextDocument | `TextDocument.justification` (set) | render | after-effects.md:82,Text style |
| TextDocument.kerning | TextDocument | `TextDocument.kerning` (read only) | not possible | py_aep 0.20.0 has no way to write it: `td.kerning = 1` raises AttributeError (property has no setter); set the kerning type through TextDocument.auto_kern_type |
| TextDocument.leading | TextDocument | `TextDocument.leading` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cell 7: leading 60 second line bottom at y=111 vs 87; aep-decode/proofs/ae2/a4/readt.aep style.leading 63 vs auto |
| TextDocument.leadingType | TextDocument | `TextDocument.leading_type` (set) | render | aep-decode/proofs/ae2/a4/readt.aep expression style.leadingType: JAPANESE gives a different string than the default (length 10 vs 16) |
| TextDocument.ligature | TextDocument | `TextDocument.ligature` (set) | render | aep-decode/proofs/ae2/a4/g5.aep 'fi fl ffi' size 34: ligature on 140260 vs off 139521 vs unset 139514 (fi, fl, ffi drawn joined in the frame) |
| TextDocument.lineJoinType | TextDocument | `TextDocument.line_join_type` (set) | render | aep-decode/proofs/ae2/a4/g3_4.aep, stroke 14 'WZX': miter 1988 bright px, round 1841, bevel 1703 |
| TextDocument.lineOrientation | TextDocument | `TextDocument.line_orientation` (set) | render | aep-decode/proofs/ae2/a4/g3_4.aep cell 3: VERTICAL_RIGHT_TO_LEFT point text 'Hag Hag' bbox 13 wide x 70 tall |
| TextDocument.noBreak | TextDocument | `TextDocument.no_break` (set) | not done: needs a look in the After Effects UI (left for the user) | aep-decode/proofs/ae2/a4/g3x_nb1.aep: True on box text that has to wrap made aerender report 'An unexpected error occurred while exporting a composition' (internal verification failure, unexpected match name searched for in group), no output; True on text that needs no wrap (aep-decode/proofs/ae2/a4/g3x_nbshort.aep) renders unchanged; aep-decode/proofs/ae2/a4/uirows.aep py_aep re-reads True; not readable by expression |
| TextDocument.spaceAfter | TextDocument | `TextDocument.space_after` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cell 13: space after 20 puts the second line's bottom at y=107 vs 87; aep-decode/proofs/ae2/a4/readt.aep style.spaceAfter 13 vs 0 |
| TextDocument.spaceBefore | TextDocument | `TextDocument.space_before` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cell 12: space before 20 puts the second line's bottom at y=107 vs 87; aep-decode/proofs/ae2/a4/readt.aep style.spaceBefore 11 vs 0 |
| TextDocument.startIndent | TextDocument | `TextDocument.start_indent` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cell 15 and aep-decode/proofs/ae2/a4/g2.aep cell 2: start indent 30 starts at x=41 vs 11, box text at x=49 vs 10 |
| TextDocument.strokeColor | TextDocument | `TextDocument.stroke_color` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cells 1-2: red stroke mean bright colour (227,0,1), green stroke (23,249,13) |
| TextDocument.strokeOverFill | TextDocument | `TextDocument.stroke_over_fill` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cells 1 and 4: stroke over fill mean colour (227,0,1); stroke under fill (221,71,79) (white fill shows through) |
| TextDocument.strokeWidth | TextDocument | `TextDocument.stroke_width` (set) | render | aep-decode/proofs/ae2/a4/g1.aep cells 1 and 3: width 6 bbox x 7-45, 1554 bright px; width 12 bbox x 4-48, 2454 px; aep-decode/proofs/ae2/a4/readt.aep style.strokeWidth 7 vs 1 |
| TextDocument.text | TextDocument | `TextDocument.text` (set) | render | after-effects.md:60; aep-decode/AGENTS.md:204,text changed in place (2025, 2026, 2027 files) |
| TextDocument.tracking | TextDocument | `TextDocument.tracking` (set) | render | after-effects.md:82,Text style |
| TextDocument.characterRange | TextDocument | `TextDocument.character_range` (method) | changes nothing | returns a range object or indexes; no file change |
| TextDocument.composedLineCharacterIndexesAt | TextDocument | `TextDocument.composed_line_character_indexes_at` (method) | changes nothing | returns a range object or indexes; no file change |
| TextDocument.composedLineRange | TextDocument | `TextDocument.composed_line_range` (method) | changes nothing | returns a range object or indexes; no file change |
| TextDocument.paragraphCharacterIndexesAt | TextDocument | `TextDocument.paragraph_character_indexes_at` (method) | changes nothing | returns a range object or indexes; no file change |
| TextDocument.paragraphRange | TextDocument | `TextDocument.paragraph_range` (method) | changes nothing | returns a range object or indexes; no file change |
| TextDocument.resetCharStyle | TextDocument | `TextDocument.reset_char_style` (method) | render | aep-decode/proofs/ae2/a4/g3_12.aep: bold + red stroke 8 + tracking 200 then reset renders sum 122523 = the plain default 'Hag' (aep-decode/proofs/ae2/a4/g3c.aep, sum 122523) |
| TextDocument.resetParagraphStyle | TextDocument | `TextDocument.reset_paragraph_style` (method) | render | aep-decode/proofs/ae2/a4/g3_12.aep: start indent 40 + space before 30 + right justify then reset renders sum 64687, bbox 12,11-52,33 = the unstyled box text (aep-decode/proofs/ae2/a4/g3x_nbshort.aep, same sum) |
| MarkerValue.chapter | MarkerValue | `MarkerValue.chapter` (set) | render | aep-decode/proofs/ae2/a4/markers.aep, expression marker.key(n).chapter length: 'xyz' 29.8 % (expect 30), 'x' 9.8 % (10) |
| MarkerValue.comment | MarkerValue | `MarkerValue.comment` (set) | render | aep-decode/proofs/ae2/a4/markers.aep, expression key(n).comment length x 10: 'ABCDE' 50.2 % (expect 50), 'AB' 20.0 % (20) |
| MarkerValue.cuePointName | MarkerValue | `MarkerValue.cue_point_name` (set) | render | aep-decode/proofs/ae2/a4/markers.aep, expression key(n).cuePointName length x 10: 'cuep' 40.0 % (40), 'c' 9.8 % (10) |
| MarkerValue.duration | MarkerValue | `MarkerValue.duration` (set) | render | aep-decode/proofs/ae2/a4/markers.aep, expression key(n).duration x 100: 0.4 s 40.0 %, 0.2 s 20.0 % |
| MarkerValue.eventCuePoint | MarkerValue | `MarkerValue.event_cue_point` (read only) | render | py_aep has no setter; it is the inverse of MarkerValue.navigation (set that). aep-decode/proofs/ae2/a4/markers.aep, expression key(n).eventCuePoint: navigation True gives 20 % (false), navigation False gives 100 % (true) |
| MarkerValue.frameTarget | MarkerValue | `MarkerValue.frame_target` (set) | render | aep-decode/proofs/ae2/a4/markers.aep, expression key(n).frameTarget length x 10: 'frm' 29.8 % (30), 'f' 9.8 % (10) |
| MarkerValue.url | MarkerValue | `MarkerValue.url` (set) | render | aep-decode/proofs/ae2/a4/markers.aep, expression key(n).url length x 5: 'http://a.b/cd' 65.1 % (65), 'u' 4.7 % (5) |
| MarkerValue.label | MarkerValue | `MarkerValue.label` (set) | not done: needs a look in the After Effects UI (left for the user) | aep-decode/proofs/ae2/a4/markers2.aep: expression key(n).label is a number but reads 0 for both BLUE (8) and RED (1); file re-parsed gives 8 and 1; no render effect |
| MarkerValue.protectedRegion | MarkerValue | `MarkerValue.protected_region` (set) | render | aep-decode/proofs/ae2/a4/markers.aep, expression key(n).protectedRegion on a layer marker: True 100 %, False 20 % |
| MarkerValue.getParameters | MarkerValue | `MarkerValue.params` (read) | changes nothing | read; no file change |
| MarkerValue.setParameters | MarkerValue | `MarkerValue.params` (set) | not done: needs a look in the After Effects UI (left for the user) | aep-decode/proofs/ae2/a4/markers.aep and aep-decode/proofs/ae2/a4/uirows.aep rendered by aerender; py_aep re-parse gives {'zz': 'q'} / {'a': 'b'}; expression key(n).getParameters and .params are undefined |

## Not done

- `MaskPropertyGroup.color`: not done: needs a look in the After Effects UI (left for the user)
- `MaskPropertyGroup.locked`: not done: needs a look in the After Effects UI (left for the user)
- `MaskPropertyGroup.maskFeatherFalloff`: not done: needs a look in the After Effects UI (left for the user)
- `TextDocument.autoHyphenate`: not done: needs a look in the After Effects UI (left for the user)
- `TextDocument.fontObject`: not possible
- `TextDocument.kerning`: not possible
- `TextDocument.noBreak`: not done: needs a look in the After Effects UI (left for the user)
- `MarkerValue.label`: not done: needs a look in the After Effects UI (left for the user)
- `MarkerValue.setParameters`: not done: needs a look in the After Effects UI (left for the user)
