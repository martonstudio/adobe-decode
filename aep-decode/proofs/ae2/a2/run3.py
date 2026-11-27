import sys; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a2")
from lib import *
P = W + "/p3.aep"
jobs = [("RES", "Current Settings", None), ("RES0", "Current Settings", None), ("RES", "Best Settings", None),
        ("WA", "Best Settings", None), ("WA", "Current Settings", None), ("PNRP", "Current Settings", 1),
        ("MESH", "Best Settings", 1), ("RND0", "Best Settings", 1), ("RND1", "Best Settings", 1), ("RND2", "Best Settings", 1), ("RND3", "Best Settings", 1)]
for comp, tpl, fr in jobs:
    out = f"{W}/p3_{comp}_{tpl.split()[0]}.mp4"
    ok, errs = render(P, comp, out, s=fr, e=fr, template=tpl)
    print(comp, tpl, ok, errs, flush=True)
