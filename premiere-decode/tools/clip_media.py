# usage: clip_media.py IN.prproj ID [ID...]  -> media file path reached from each object id by following refs
import gzip,sys,re
t=gzip.open(sys.argv[1]).read().decode('utf-8')
objs={}
for m in re.finditer(r'<(\w+) ObjectU?ID="([^"]+)"[^>]*>(.*?)</\1>',t,re.S): objs[m.group(2)]=m.group(3)
def walk(i,seen):
    if i in seen or i not in objs: return None
    seen.add(i); b=objs[i]
    p=re.search(r'<ActualMediaFilePath>([^<]+)',b)
    if p: return p.group(1)
    for r in re.findall(r'Object(?:U)?Ref="([^"]+)"',b):
        x=walk(r,seen)
        if x: return x
for i in sys.argv[2:]: print(i, walk(i,set()))
