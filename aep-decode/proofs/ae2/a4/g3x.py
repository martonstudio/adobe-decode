from grid import *
import sys
def S(**kw):
    def f(td):
        for k, v in kw.items(): setattr(td, k, v)
    return f
tests = {
 "lig1": ("office fifth flight", S(ligature=True), "pt"),
 "lig0": ("office fifth flight", S(ligature=False), "pt"),
 "nb1": ("The quick brown fox", S(no_break=True), "box"),
 "nb0": ("The quick brown fox", S(no_break=False), "box"),
}
for k in sys.argv[1:]:
    t, s, kind = tests[k]
    print(k); run("g3x_" + k, [(k, t, s, kind)], size=26)
