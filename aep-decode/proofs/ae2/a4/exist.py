import sys; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a4")
from lib import *
from py_aep.models.properties.marker import MarkerValue
app = py_aep.new("26.0x67"); p = app.project
c = p.root_folder.add_comp("EXIST", 128, 128, 1.0, 1.0, 25.0)
# objects
t = c.add_text("Hag"); t.name = "T"; t.enabled = False
m = c.add_solid([0,0,0], "M", 64, 64, 1.0); m.enabled = False
m.marker.set_value_at_time(0.2, MarkerValue(comment="hello"))
k = c.add_solid([0,0,0], "MK", 64, 64, 1.0); k.enabled = False
k.masks.add_property("ADBE Mask Atom")
groups = {
 "T": "thisComp.layer('T').text.sourceText.style",
 "M": "thisComp.layer('M').marker.key(1)",
 "K": "thisComp.layer('MK').mask('Mask 1')",
}
names = {
 "T": "font fontSize fauxBold fauxItalic isFauxBold isFauxItalic allCaps isAllCaps smallCaps isSmallCaps superscript subscript isSuperscript isSubscript tracking leading autoLeading baselineShift tsume applyFill applyStroke fillColor strokeColor strokeWidth strokeOverFill justification horizontalScale verticalScale ligature noBreak digitSet lineJoinType direction firstLineIndent startIndent endIndent spaceBefore spaceAfter hangingRoman autoHyphenate everyLineComposer fontCapsOption fontBaselineOption leadingType baselineDirection autoKernType kerning fontObject".split(),
 "M": "time comment duration chapter url frameTarget cuePointName eventCuePoint label protectedRegion params navigation".split(),
 "K": "maskOpacity maskPath maskFeather maskExpansion inverted color locked maskMode maskFeatherFalloff maskMotionBlur rotoBezier invert mode name".split(),
}
cells = []
for g in "TMK":
    for n in names[g]: cells.append((g, n))
for i, (g, n) in enumerate(cells):
    s = c.add_solid([1,1,1], f"p{i}", 8, 8, 1.0)
    prop(s, "ADBE Position").value = [4 + (i % 16) * 8, 4 + (i // 16) * 8, 0]
    prop(s, "ADBE Opacity").expression = f"var r = 0; try {{ r = (typeof ({groups[g]}.{n}) === 'undefined') ? 0 : 100; }} catch(e) {{ r = 0; }} r"
f = W + r"\exist.aep"
import os
if os.path.exists(f): os.remove(f)
p.save(f)
mp4 = render(f, "EXIST", "exist")
d = frame(mp4, 128, 128)
for i, (g, n) in enumerate(cells):
    tot, bb, col, cnt = cell(d, 128, (i % 16) * 8 + 2, (i // 16) * 8 + 2, 4, 4, 0)
    print(g, n, tot // 16)
