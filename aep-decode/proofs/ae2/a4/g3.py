from grid import *
def S(**kw):
    def f(td):
        for k, v in kw.items(): setattr(td, k, v)
    return f
FJ = ParagraphJustification.FULL_JUSTIFY_LASTLINE_LEFT
LT = "Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore"
HY = "Internationalization characterization responsibilities misunderstanding"
def reset_c(td):
    td.faux_bold = True; td.apply_stroke = True; td.stroke_width = 8; td.stroke_color = [1,0,0]; td.tracking = 200
    td.reset_char_style()
def reset_p(td):
    td.start_indent = 40; td.space_before = 30; td.justification = ParagraphJustification.RIGHT_JUSTIFY
    td.reset_paragraph_style()
V = [
 ("ligature True fi", "office fifth flight", S(ligature=True), "pt"),
 ("ligature False fi", "office fifth flight", S(ligature=False), "pt"),
 ("no_break True", "The quick brown fox", S(no_break=True), "box"),
 ("no_break False", "The quick brown fox", S(no_break=False), "box"),
 ("join miter", "WZX", S(apply_stroke=True, stroke_width=14, stroke_color=[1,0,0], line_join_type=LineJoinType.LINE_JOIN_MITER), "pt"),
 ("join round", "WZX", S(apply_stroke=True, stroke_width=14, stroke_color=[1,0,0], line_join_type=LineJoinType.LINE_JOIN_ROUND), "pt"),
 ("join bevel", "WZX", S(apply_stroke=True, stroke_width=14, stroke_color=[1,0,0], line_join_type=LineJoinType.LINE_JOIN_BEVEL), "pt"),
 ("vertical orient", "Hag Hag", S(line_orientation=LineOrientation.VERTICAL_RIGHT_TO_LEFT), "pt"),
 ("vert default", "Hag Hag", None, "vert"),
 ("vert baseline rotated", "Hag Hag", S(baseline_direction=BaselineDirection.BASELINE_VERTICAL_ROTATED), "vert"),
 ("vert baseline cross", "Hag Hag", S(baseline_direction=BaselineDirection.BASELINE_VERTICAL_CROSS_STREAM), "vert"),
 ("kern none", "AVAVAWAT", S(auto_kern_type=AutoKernType.NO_AUTO_KERN), "pt"),
 ("kern metric", "AVAVAWAT", S(auto_kern_type=AutoKernType.METRIC_KERN), "pt"),
 ("kern optical", "AVAVAWAT", S(auto_kern_type=AutoKernType.OPTICAL_KERN), "pt"),
 ("reset char", "Hag", reset_c, "pt"),
 ("reset para", "Hag", reset_p, "box"),
]
import sys
a=int(sys.argv[1]) if len(sys.argv)>1 else 0
for k in range(0,16,4):
    print("---",k)
    run("g3_%d"%k, V[k:k+4], size=26)
sys.exit()
V2 = [
 ("hyph on", HY, S(auto_hyphenate=True, justification=FJ, box_text_size=[90,100]), "box"),
 ("hyph off", HY, S(auto_hyphenate=False, justification=FJ, box_text_size=[90,100]), "box"),
 ("ELC on", LT, S(every_line_composer=True, justification=FJ, box_text_size=[110,100]), "box"),
 ("ELC off", LT, S(every_line_composer=False, justification=FJ, box_text_size=[110,100]), "box"),
 ("digits default", "123 456", None, "box"),
 ("control Hag", "Hag", None, "pt"),
 ("control box para", "Hag", None, "box"),
]
run("g3b", V2, size=14)
