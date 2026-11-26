import sys, xml.etree.ElementTree as ET
root=ET.parse(sys.argv[1]).getroot(); top=list(root)
byid={el.attrib['ObjectID']:el for el in top if 'ObjectID' in el.attrib}
byuid={el.attrib['ObjectUID']:el for el in top if 'ObjectUID' in el.attrib}
seq=byuid[sys.argv[2]]
STOP={'Project','BinProjectItem','RootProjectItem'}
seen=set()
def key(el): return el.attrib.get('ObjectID') or el.attrib.get('ObjectUID')
def reflist(el):
    out=[]
    def rec(e,path):
        for c in e:
            p=path+'/'+c.tag
            if 'ObjectRef' in c.attrib: out.append((p,byid.get(c.attrib['ObjectRef'])))
            elif 'ObjectURef' in c.attrib: out.append((p,byuid.get(c.attrib['ObjectURef'])))
            else: rec(c,p)
    rec(el,''); return out
def show(el,depth,path,limit):
    k=key(el); nm=el.findtext('.//Name') if el.tag not in('Sequence',) else el.findtext('Name')
    extra=''
    for t in ('Start','End','InPoint','OutPoint','MediaType','ActualMediaFilePath','FilePath','ParameterID','CurrentValue','Title'):
        v=el.find('.//'+t)
        if v is not None and v.text and len(v.text)<120: extra+=f' {t}={v.text}'
    print('  '*depth+f'{path} -> {el.tag}[{k[:8]}] ver={el.attrib.get("Version")} name={nm!r}{extra}' + (' (seen)' if k in seen else ''))
    if k in seen or el.tag in STOP: return
    seen.add(k)
    rl=reflist(el)
    # limit fan-out: show first `limit` children per path group
    groups={}
    for p,t in rl:
        if t is None: continue
        groups.setdefault(p,[]).append(t)
    for p,ts in groups.items():
        for t in ts[:limit]: show(t,depth+1,p,limit)
        if len(ts)>limit: print('  '*(depth+1)+f'{p} ... +{len(ts)-limit} more')
show(seq,0,'',int(sys.argv[3]))
