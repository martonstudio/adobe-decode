import sys, os; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a4")
from lib import *
from py_aep.enums import *
app = py_aep.new("26.0x67"); p = app.project
c = p.root_folder.add_comp("READT", 256, 256, 1.0, 1.0, 25.0)
def mk(name, setup):
    t = c.add_text("Hag\rHag"); t.name = name; t.enabled = False
    td = t.text.source_text.value
    setup(td)
    return t
def A(td):
    td.font_size = 41; td.tracking = 27; td.auto_leading = False; td.leading = 63
    td.apply_stroke = True; td.stroke_width = 7; td.stroke_color = [1.0, 0.0, 0.0]
    td.stroke_over_fill = False
    td.faux_bold = True; td.faux_italic = True; td.baseline_shift = 9
    td.space_before = 11; td.space_after = 13; td.first_line_indent = 17
    td.justification = ParagraphJustification.CENTER_JUSTIFY
    td.direction = ParagraphDirection.DIRECTION_RIGHT_TO_LEFT
    td.digit_set = DigitSet.ARABIC_DIGITS
    td.leading_type = LeadingType.JAPANESE_LEADING_TYPE
    td.baseline_direction = BaselineDirection.BASELINE_VERTICAL_ROTATED
    td.font_caps_option = FontCapsOption.FONT_ALL_CAPS
    td.apply_fill = True
    td.fill_color = [0.0, 1.0, 0.0]
mk("TA", A); mk("TB", lambda td: None)
names = "fontSize tracking leading autoLeading applyStroke strokeWidth strokeColor strokeOverFill isFauxBold isFauxItalic baselineShift spaceBefore spaceAfter firstLineIndent startIndent endIndent justification direction digitSet leadingType baselineDirection isAllCaps applyFill kerning tsume lineJoinType ligature noBreak hangingRoman autoHyphenate everyLineComposer".split()
enc = lambda x: f"(function(v){{ if (typeof v==='undefined') return 0; if (typeof v==='boolean') return v?100:20; if (typeof v==='number') return Math.max(1,Math.min(100, v)); if (typeof v==='string') return Math.min(100, v.length*3); if (v.length) return Math.min(100, v[0]*100); return 90; }})({x})"
probes = []
for n in names:
    probes.append((n, "A", f"thisComp.layer('TA').text.sourceText.style.{n}"))
    probes.append((n, "B", f"thisComp.layer('TB').text.sourceText.style.{n}"))
    probes.append((n, "T", f"(function(v){{ return typeof v==='undefined'?0:typeof v==='boolean'?20:typeof v==='number'?40:typeof v==='string'?60:80; }})(thisComp.layer('TA').text.sourceText.style.{n})"))
for i, (n, w, ex) in enumerate(probes):
    s = c.add_solid([1,1,1], f"p{i}", 8, 8, 1.0)
    prop(s, "ADBE Position").value = [4 + (i % 32) * 8, 4 + (i // 32) * 8, 0]
    body = ex if w == "T" else enc(ex)
    prop(s, "ADBE Opacity").expression = f"var r = 0; try {{ r = {body}; }} catch(e) {{ r = 0; }} r"
f = W + r"\readt.aep"
if os.path.exists(f): os.remove(f)
p.save(f)
mp4 = render(f, "READT", "readt")
d = frame(mp4, 256, 256)
import collections
res = collections.defaultdict(dict)
for i, (n, w, ex) in enumerate(probes):
    tot, *_ = cell(d, 256, (i % 32) * 8 + 2, (i // 32) * 8 + 2, 4, 4, 0)
    res[n][w] = round(tot / 16 / 2.55)
for n in names: print(n, res[n])
