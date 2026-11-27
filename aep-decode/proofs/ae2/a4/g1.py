from grid import *
R = [255,0,0]; G = [0,255,0]
def stroke(w, col, over=True, join=None):
    def f(td):
        td.apply_stroke = True; td.stroke_width = w; td.stroke_color = [c/255 for c in col]; td.stroke_over_fill = over
        if join is not None: td.line_join_type = join
    return f
def setattr_(**kw):
    def f(td):
        for k, v in kw.items(): setattr(td, k, v)
    return f
V = [
 ("control", None, None, "pt"),
 ("stroke red w6", None, stroke(6, R), "pt"),
 ("stroke green w6", None, stroke(6, G), "pt"),
 ("stroke red w12", None, stroke(12, R), "pt"),
 ("stroke red w6 under", None, stroke(6, R, over=False), "pt"),
 ("faux bold", None, setattr_(faux_bold=True), "pt"),
 ("faux italic", None, setattr_(faux_italic=True), "pt"),
 ("leading 60", None, setattr_(auto_leading=False, leading=60), "pt"),
 ("leading60 then autoleading", None, setattr_(auto_leading=False, leading=60) , "pt"),
 ("leading60 japanese", None, setattr_(auto_leading=False, leading=60, leading_type=LeadingType.JAPANESE_LEADING_TYPE), "pt"),
 ("all caps", "ag\rag", setattr_(font_caps_option=FontCapsOption.FONT_ALL_CAPS), "pt"),
 ("superscript", None, setattr_(font_baseline_option=FontBaselineOption.FONT_FAUXED_SUPERSCRIPT), "pt"),
 ("space before 20", None, setattr_(space_before=20), "pt"),
 ("space after 20", None, setattr_(space_after=20), "pt"),
 ("first line indent 30", None, setattr_(first_line_indent=30), "pt"),
 ("start indent 30", None, setattr_(start_indent=30), "pt"),
]
# variant 8: set leading then auto_leading True
def v8(td):
    td.auto_leading = False; td.leading = 60; td.auto_leading = True
V[8] = ("leading60 then autoleading", None, v8, "pt")
run("g1", V)
