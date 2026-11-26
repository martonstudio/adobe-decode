import sys, os, xml.etree.ElementTree as ET
root=ET.parse(sys.argv[1]).getroot(); top=list(root); out=sys.argv[3]
byid={el.attrib['ObjectID']:el for el in top if 'ObjectID' in el.attrib}
byuid={el.attrib['ObjectUID']:el for el in top if 'ObjectUID' in el.attrib}
def key(el): return el.attrib.get('ObjectID') or el.attrib.get('ObjectUID')
def refs(el):
    for e in el.iter():
        if 'ObjectRef' in e.attrib: yield byid.get(e.attrib['ObjectRef'])
        if 'ObjectURef' in e.attrib: yield byuid.get(e.attrib['ObjectURef'])
rev={}
for el in top:
    for t in refs(el):
        if t is not None: rev.setdefault(key(t),[]).append(el)
seq=byuid[sys.argv[2]]
def save(el,label):
    fn=f'{out}/{label}_{el.tag}_{key(el)[:8]}.xml'
    open(fn,'w').write(ET.tostring(el,encoding='unicode'))
save(seq,'00seq')
print('who refs Sequence:',[(p.tag,key(p)) for p in rev.get(key(seq),[])])
for p in rev.get(key(seq),[]):
    save(p,'01')
    for pp in rev.get(key(p),[]):
        print('  ',p.tag,'<-',pp.tag,key(pp)); save(pp,'02')
        for ppp in rev.get(key(pp),[]):
            print('     ',pp.tag,'<-',ppp.tag,key(ppp))
            if ppp.tag!='Project':
                save(ppp,'03')
                for q in rev.get(key(ppp),[]): print('        ',ppp.tag,'<-',q.tag,key(q))
for tg in seq.iter('TrackGroup'):
    s=tg.find('Second')
    if s is None: continue
    g=byid[s.attrib['ObjectRef']]; save(g,'10grp')
    tracks=[byid.get(t.attrib.get('ObjectRef')) or byuid.get(t.attrib.get('ObjectURef')) for t in g.iter('Track')]
    print(g.tag,'tracks:',[(t.tag,key(t)[:8]) for t in tracks if t is not None])
    for t in tracks[:1]:
        save(t,'11trk')
        items=[byid.get(i.attrib.get('ObjectRef')) for i in t.iter('TrackItem')]
        items=[i for i in items if i is not None]
        print('  first track items:',[(i.tag,key(i)) for i in items])
        if items:
            it=items[0]; save(it,'12item')
            for r in refs(it):
                if r is None: continue
                save(r,'13')
                for r2 in refs(r):
                    if r2 is None: continue
                    save(r2,'14')
                    if r2.tag.endswith('Component') or r2.tag.endswith('ComponentChain'):
                        for r3 in refs(r2):
                            if r3 is not None: save(r3,'15')
                if r.tag.endswith('ComponentChain'):
                    pass
