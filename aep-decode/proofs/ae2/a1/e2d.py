from e2 import *
B=E.BitsPerChannel; S="sRGB IEC61966-2.1"
run("base")
run("lb", linear_blending=True)
run("lb_sRGB", working_space=S, linear_blending=True)
run("sRGB", working_space=S)
run("sRGB_lws", working_space=S, linearize_working_space=True)
run("lws_only", linearize_working_space=True)
run("pp", working_space="ProPhoto RGB")
run("rec709g24", working_space="Rec.709 Gamma 2.4")
run("p3", working_space="P3 D65 Gamma 2.4")
