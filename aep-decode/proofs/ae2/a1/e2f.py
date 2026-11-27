from e2 import *
B=E.BitsPerChannel
import py_aep
for ws in ["Rec.709 HLG Scene W100","ACES Academy Color Encoding Specification SMPTE ST 2065-1","Rec.709 PQ"]:
  for comp in (True, False):
    for bpc in (B.THIRTY_TWO,):
        n="f_"+ws[:8].replace(' ','_').replace('.','')+("_c1" if comp else "_c0")
        run(n, bits_per_channel=bpc, working_space=ws, compensate_for_scene_referred_profiles=comp, linearize_working_space=True)
p=py_aep.parse(os.path.join(W,"e2_b32_acescg.aep")).project
print(p.working_space, p.compensate_for_scene_referred_profiles)
