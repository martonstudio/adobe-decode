from e2 import *
B=E.BitsPerChannel; S="sRGB IEC61966-2.1"
run("lws_pp", linearize_working_space=True, working_space="ProPhoto RGB")
run("lws_g24_comp0", linearize_working_space=True, compensate_for_scene_referred_profiles=False)
run("b32_lws", linearize_working_space=True, bits_per_channel=B.THIRTY_TWO)
run("b32_acescg", bits_per_channel=B.THIRTY_TWO, working_space="ACEScg ACES Working Space AMPAS S-2014-004")
run("b32_acescg_comp0", bits_per_channel=B.THIRTY_TWO, working_space="ACEScg ACES Working Space AMPAS S-2014-004", compensate_for_scene_referred_profiles=False)
run("b32_acescg_lb", bits_per_channel=B.THIRTY_TWO, working_space="ACEScg ACES Working Space AMPAS S-2014-004", linear_blending=True)
run("b32_acescg_lb_comp0", bits_per_channel=B.THIRTY_TWO, working_space="ACEScg ACES Working Space AMPAS S-2014-004", linear_blending=True, compensate_for_scene_referred_profiles=False)
