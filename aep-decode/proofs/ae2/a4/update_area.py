import shutil
f = r"C:\adobe_decode\repo\aep-decode\areas\a4_masks_text_markers.md"
shutil.copy(f, r"C:\adobe_decode\run\ae2\a4\a4_before.md")
L = open(f, encoding="utf8").read().split("\n")
UI = "not done: needs a look in the After Effects UI (left for the user)"
P = "run/ae2/a4/"
R = {}
def r(fn, status, proof): R[fn] = (status, proof)
r("MaskPropertyGroup.color", UI, f"{P}uirows.aep rendered by aerender (Finished composition); py_aep re-reads [1.0, 0.502, 0.0] after save; the mask outline colour has no render or expression read")
r("MaskPropertyGroup.inverted", "render", f"{P}masks.aep, frame 1: control mask centre 255 / corner 0; inverted centre 0 / corner 255")
r("MaskPropertyGroup.locked", UI, f"{P}uirows.aep rendered by aerender (Finished composition); py_aep re-reads True; no render or expression read")
r("MaskPropertyGroup.maskFeatherFalloff", UI, f"{P}masks4.aep: smooth, linear and unset falloff rendered the identical feather profile (253,252,250,244,231 ... 3,0 at x=0..120 step 8); py_aep re-reads 7213 (linear), also in {P}uirows.aep; no visible effect to measure")
r("MaskPropertyGroup.maskMode", "render", f"{P}masks.aep, frame 1: SUBTRACT centre 0 / corner 255; NONE all 255; INTERSECT only the overlap 255; DIFFERENCE overlap 0; DARKEN overlap 128; LIGHTEN of two 50% masks overlap 128 vs ADD 192")
r("MaskPropertyGroup.maskMotionBlur", "render", f"{P}masks.aep, frame 1, moving mask path, row y=32: OFF sharp (0,0,0,0,0,255,255 ...); ON blurred (0,0,0,0,0,22,122,224,255 ...); SAME_AS_LAYER with layer motion blur on equals ON; layer blur off + mask ON still blurred")
r("MaskPropertyGroup.rotoBezier", "render", f"{P}masks3.aep: same handled diamond, roto off vs on: pixel (52,32) 175 vs 255, (10,32) 216 vs 255 (py_aep replaces the handles with the derived ones); a zero-handle diamond ({P}masks2.aep) renders the same either way")
r("TextDocument.applyStroke", "render", f"{P}g1.aep cell 1: stroke on gives mean bright colour (227,0,1) vs control grey (192,192,192); {P}readt.aep expression style.applyStroke 100 vs 20")
r("TextDocument.autoHyphenate", UI, f"{P}g3b.aep and {P}g3h.aep: hyphenation on/off rendered identical line breaks (sums 322325/322292, same bbox) in narrow justified boxes; {P}uirows.aep py_aep re-reads True; not readable by expression")
r("TextDocument.autoLeading", "render", f"{P}g1.aep: leading 60 bottom edge y=111 (cell 7); leading 60 then auto_leading True y=87 = control (cell 8); {P}readt.aep style.autoLeading 20 (off) vs 100 (control)")
r("TextDocument.autoKernType", "render", f"{P}g3_8.aep, g3_12.aep: AVAVAWAT width max x 137 (NO_AUTO_KERN) vs 126 (METRIC_KERN and OPTICAL_KERN); bright pixels 919 / 913 / 906")
r("TextDocument.baselineDirection", "render", f"{P}g3_8.aep: vertical text, default 431 bright px bbox x 93-106; VERTICAL_ROTATED 656 px x 86-108; CROSS_STREAM bbox x 55-144")
r("TextDocument.boxFirstBaselineAlignmentMinimum", "render", f"{P}g4.aep (MINIMUM_VALUE_ROMAN): minimum 40 first text row at y=35, minimum 80 at y=75")
r("TextDocument.boxInsetSpacing", "render", f"{P}g2.aep cell 4: inset 20 moves the text to x 30-113, y 30-68 (control 10-147, y 10-76)")
r("TextDocument.boxTextSize", "render", f"{P}g2.aep cell 5: box 100x60 wraps the text at x=93 (control 147)")
r("TextDocument.digitSet", "render", f"{P}g4.aep: '123 456' default/ARABIC bright px 321/322, bbox x 12; HINDI and FARSI 317, bbox x 10; {P}readt.aep expression style.digitSet differs between ARABIC and default")
r("TextDocument.direction", "render", f"{P}g2.aep cell 13: RIGHT_TO_LEFT paragraph puts the text at x 79-148 in the box (control starts at x 10)")
r("TextDocument.endIndent", "render", f"{P}g2.aep cell 1: end indent 40 wraps at x=102 (control 147), 4 lines instead of 3")
r("TextDocument.everyLineComposer", "render", f"{P}g3b.aep cells 2-3: every-line composer on breaks 'Lorem ipsum / dolor sit amet', off 'Lorem ipsum dolor / sit amet' (bright px 2012 vs 2023)")
r("TextDocument.fauxBold", "render", f"{P}g1.aep cell 5: 774 bright px vs 614 control; {P}readt.aep style.isFauxBold 100 vs 20")
r("TextDocument.fauxItalic", "render", f"{P}g1.aep cell 6: bbox right edge x=45 vs 42; {P}readt.aep style.isFauxItalic 100 vs 20")
r("TextDocument.firstLineIndent", "render", f"{P}g1.aep cell 14: text starts at x=41 vs 11; {P}readt.aep style.firstLineIndent 17 vs 0")
r("TextDocument.fontBaselineOption", "render", f"{P}g1.aep cell 11: FONT_FAUXED_SUPERSCRIPT 228 bright px vs 614, bbox y 23-74 vs 24-87")
r("TextDocument.fontCapsOption", "render", f"{P}readt.aep expression style.isAllCaps 100 (ALL_CAPS) vs 20; {P}g1.aep cell 10 renders the lowercase text as capitals (bbox bottom 80 vs 87)")
r("TextDocument.hangingRoman", "render", f"{P}g2.aep cells 11-12: opening quote hangs outside the box, text bbox x starts at 4 vs 10")
r("TextDocument.leading", "render", f"{P}g1.aep cell 7: leading 60 second line bottom at y=111 vs 87; {P}readt.aep style.leading 63 vs auto")
r("TextDocument.leadingType", "render", f"{P}readt.aep expression style.leadingType: JAPANESE gives a different string than the default (length 10 vs 16)")
r("TextDocument.ligature", "render", f"{P}g5.aep 'fi fl ffi' size 34: ligature on 140260 vs off 139521 vs unset 139514 (fi, fl, ffi drawn joined in the frame)")
r("TextDocument.lineJoinType", "render", f"{P}g3_4.aep, stroke 14 'WZX': miter 1988 bright px, round 1841, bevel 1703")
r("TextDocument.lineOrientation", "render", f"{P}g3_4.aep cell 3: VERTICAL_RIGHT_TO_LEFT point text 'Hag Hag' bbox 13 wide x 70 tall")
r("TextDocument.noBreak", UI, f"{P}g3x_nb1.aep: True on box text that has to wrap made aerender report 'An unexpected error occurred while exporting a composition' (internal verification failure, unexpected match name searched for in group), no output; True on text that needs no wrap ({P}g3x_nbshort.aep) renders unchanged; {P}uirows.aep py_aep re-reads True; not readable by expression")
r("TextDocument.spaceAfter", "render", f"{P}g1.aep cell 13: space after 20 puts the second line's bottom at y=107 vs 87; {P}readt.aep style.spaceAfter 13 vs 0")
r("TextDocument.spaceBefore", "render", f"{P}g1.aep cell 12: space before 20 puts the second line's bottom at y=107 vs 87; {P}readt.aep style.spaceBefore 11 vs 0")
r("TextDocument.startIndent", "render", f"{P}g1.aep cell 15 and {P}g2.aep cell 2: start indent 30 starts at x=41 vs 11, box text at x=49 vs 10")
r("TextDocument.strokeColor", "render", f"{P}g1.aep cells 1-2: red stroke mean bright colour (227,0,1), green stroke (23,249,13)")
r("TextDocument.strokeOverFill", "render", f"{P}g1.aep cells 1 and 4: stroke over fill mean colour (227,0,1); stroke under fill (221,71,79) (white fill shows through)")
r("TextDocument.strokeWidth", "render", f"{P}g1.aep cells 1 and 3: width 6 bbox x 7-45, 1554 bright px; width 12 bbox x 4-48, 2454 px; {P}readt.aep style.strokeWidth 7 vs 1")
r("TextDocument.resetCharStyle", "render", f"{P}g3_12.aep: bold + red stroke 8 + tracking 200 then reset renders sum 122523 = the plain default 'Hag' ({P}g3c.aep, sum 122523)")
r("TextDocument.resetParagraphStyle", "render", f"{P}g3_12.aep: start indent 40 + space before 30 + right justify then reset renders sum 64687, bbox 12,11-52,33 = the unstyled box text ({P}g3x_nbshort.aep, same sum)")
r("TextDocument.fontObject", "not possible", "py_aep 0.20.0 has no way to write it: `td.font_object = 1` raises AttributeError (property has no setter); set the font through TextDocument.font")
r("TextDocument.kerning", "not possible", "py_aep 0.20.0 has no way to write it: `td.kerning = 1` raises AttributeError (property has no setter); set the kerning type through TextDocument.auto_kern_type")
mk = "markers.aep"
r("MarkerValue.chapter", "render", f"{P}{mk}, expression marker.key(n).chapter length: 'xyz' 29.8 % (expect 30), 'x' 9.8 % (10)")
r("MarkerValue.comment", "render", f"{P}{mk}, expression key(n).comment length x 10: 'ABCDE' 50.2 % (expect 50), 'AB' 20.0 % (20)")
r("MarkerValue.cuePointName", "render", f"{P}{mk}, expression key(n).cuePointName length x 10: 'cuep' 40.0 % (40), 'c' 9.8 % (10)")
r("MarkerValue.duration", "render", f"{P}{mk}, expression key(n).duration x 100: 0.4 s 40.0 %, 0.2 s 20.0 %")
r("MarkerValue.eventCuePoint", "render", f"py_aep has no setter; it is the inverse of MarkerValue.navigation (set that). {P}{mk}, expression key(n).eventCuePoint: navigation True gives 20 % (false), navigation False gives 100 % (true)")
r("MarkerValue.frameTarget", "render", f"{P}{mk}, expression key(n).frameTarget length x 10: 'frm' 29.8 % (30), 'f' 9.8 % (10)")
r("MarkerValue.url", "render", f"{P}{mk}, expression key(n).url length x 5: 'http://a.b/cd' 65.1 % (65), 'u' 4.7 % (5)")
r("MarkerValue.label", UI, f"{P}markers2.aep: expression key(n).label is a number but reads 0 for both BLUE (8) and RED (1); file re-parsed gives 8 and 1; no render effect")
r("MarkerValue.protectedRegion", "render", f"{P}{mk}, expression key(n).protectedRegion on a layer marker: True 100 %, False 20 %")
r("MarkerValue.setParameters", UI, f"{P}{mk} and {P}uirows.aep rendered by aerender; py_aep re-parse gives {{'zz': 'q'}} / {{'a': 'b'}}; expression key(n).getParameters and .params are undefined")
out = []; n = 0
for line in L:
    if line.startswith("| "):
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if cells[0] in R and cells[3] in ("unverified", "not done"):
            cells[3], cells[4] = R[cells[0]]; n += 1
            line = "| " + " | ".join(cells) + " |"
    out.append(line)
txt = "\n".join(out)
i = txt.index("## Not done")
sec = "## Not done\n\n"
for l in out:
    if l.startswith("| ") and ("| not done" in l or "| not possible" in l):
        c = [x.strip() for x in l.strip().strip("|").split(" | ")]
        sec += f"- `{c[0]}`: {c[3]}\n"
open(f, "w", encoding="utf8").write(txt[:i] + sec)
print(n, len(R))
