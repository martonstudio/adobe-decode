from grid import *
def S(**kw):
    def f(td):
        for k, v in kw.items(): setattr(td, k, v)
    return f
T = "The quick brown fox jumps over lazy dogs"
V = [
 ("control box", T, None, "box"),
 ("end indent 40", T, S(end_indent=40), "box"),
 ("start indent 40", T, S(start_indent=40), "box"),
 ("first line indent 40", T, S(first_line_indent=40), "box"),
 ("inset spacing 20", T, S(box_inset_spacing=20), "box"),
 ("box size 100x60", T, S(box_text_size=[100, 60]), "box"),
 ("first baseline min 40", T, S(box_first_baseline_alignment=BoxFirstBaselineAlignment.MINIMUM_VALUE_ROMAN, box_first_baseline_alignment_minimum=40), "box"),
 ("hyphenate long word", "Supercalifragilisticexpialidocious wrap", S(auto_hyphenate=True), "box"),
 ("hyph ctrl long word", "Supercalifragilisticexpialidocious wrap", None, "box"),
 ("every line composer", "Lorem ipsum dolor sit amet consectetur adipiscing elit sed do", S(every_line_composer=True), "box"),
 ("ELC control", "Lorem ipsum dolor sit amet consectetur adipiscing elit sed do", None, "box"),
 ("hanging roman", "\"Hello there\" he said to them all today", S(hanging_roman=True), "box"),
 ("hanging control", "\"Hello there\" he said to them all today", None, "box"),
 ("direction rtl", "Hag Hag", S(direction=ParagraphDirection.DIRECTION_RIGHT_TO_LEFT), "box"),
 ("digit arabic", "123 456", S(digit_set=DigitSet.ARABIC_DIGITS), "box"),
 ("digit hindi", "123 456", S(digit_set=DigitSet.HINDI_DIGITS), "box"),
]
run("g2", V, size=20)
