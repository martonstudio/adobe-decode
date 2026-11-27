from e2 import *
B=E.BitsPerChannel
for ws in ["Rec.709 HLG Scene W100","Rec.709 PQ W203"]:
  for comp in (True, False):
    for bpc in (B.SIXTEEN,B.EIGHT):
        n="g_"+ws[-4:].strip()+("_c1" if comp else "_c0")+str(int(bpc))
        run(n, bits_per_channel=bpc, working_space=ws, compensate_for_scene_referred_profiles=comp, linear_blending=True)
