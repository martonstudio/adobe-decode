import sys, xml.etree.ElementTree as ET
from collections import Counter
root=ET.parse(sys.argv[1]).getroot()
top=list(root)
byid={el.attrib['ObjectID']:el for el in top if 'ObjectID' in el.attrib}
byuid={el.attrib['ObjectUID']:el for el in top if 'ObjectUID' in el.attrib}
def refs(el):
    for e in el.iter():
        if 'ObjectRef' in e.attrib: yield ('id',e.attrib['ObjectRef'])
        if 'ObjectURef' in e.attrib: yield ('uid',e.attrib['ObjectURef'])
def closure(start):
    seen={}; stack=[start]
    while stack:
        el=stack.pop()
        k=el.attrib.get('ObjectID') or el.attrib.get('ObjectUID')
        if k in seen: continue
        seen[k]=el
        for kind,r in refs(el):
            t=(byid if kind=='id' else byuid).get(r)
            if t is not None and t.tag not in ('Project','BinProjectItem','RootProjectItem'): stack.append(t)
    return seen
res=[]
for el in top:
    if el.tag=='Sequence':
        c=closure(el); cnt=Counter(e.tag for e in c.values())
        res.append((len(c),el.findtext('Name'),el.attrib['ObjectUID'],cnt))
res.sort(key=lambda r:r[0])
for n,name,uid,cnt in res[:12]:
    print(n,repr(name),uid,dict(cnt.most_common(8)))
