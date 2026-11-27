import sys, json; sys.path.insert(0, r"C:\adobe_decode\run\ae2\a2")
from lib import *
mp4 = sys.argv[1]; meta = json.load(open(sys.argv[2]))
d = gray(mp4, 256, 256)
def P(k, x, y):
    c, r = meta[k]; return d[(r*32+y)*256 + c*32+x]
def row(k, y=16, x0=0, x1=32):
    c, r = meta[k]; return [d[(r*32+y)*256 + c*32+x] for x in range(x0, x1)]
def bbox(k, th=60):
    c, r = meta[k]; xs=[];ys=[]
    for y in range(32):
        for x in range(32):
            if d[(r*32+y)*256+c*32+x] > th: xs.append(x); ys.append(y)
    return (min(xs),max(xs),min(ys),max(ys)) if xs else None
for k in meta:
    if k.startswith("mbv_") or k.startswith("sq") or k.startswith("col"):
        print(k, row(k))
    elif k.startswith("txt") or k.startswith("btx"):
        print(k, bbox(k))
    elif k.startswith("lt_"):
        print(k, "ctr", P(k,16,16), "tl", P(k,2,2), "br", P(k,29,29), "tr", P(k,29,2))
    elif k.startswith("cam"):
        print(k, "row16 white count", sum(1 for v in row(k) if v>128))
    elif k.startswith("ao") or k.startswith("pj"):
        print(k, "p(8,8)", P(k,8,8), "p(12,12)", P(k,12,12), "p(1,1)", P(k,1,1))
    elif k.startswith("pt") or k.startswith("tm"):
        print(k, "left", P(k,4,16), "right", P(k,28,16))
    else:
        print(k, "ctr", P(k,16,16))
