"""Add Premiere audio effects to timeline clips by patching the .prproj text.

Template: an AudioFilterComponent plus its AudioComponentParam objects, cut from a project
Premiere itself saved (templates/<name>.xml). Values are Premiere's stored 0-1 numbers;
conversions to Hz/dB live in fx_units.py once decoded.

  python3 prproj_fx.py IN OUT --plan plan.json
  plan.json: [{"clip": "6209", "fx": "peq", "set": {"EQ Band 3 Gain": 0.75}}, ...]
Clip = AudioClipTrackItem ObjectID (as printed by prproj_edit.py list).
"""
import gzip, re, sys, json, os, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, 'templates')

def obj(t, oid):
    m = re.search(r'\n\t<(\w+) ObjectU?ID="%s"[^>]*>.*?\n\t</\1>' % re.escape(oid), t, re.S)
    if not m: raise KeyError(oid)
    return m

def cut_template(xml_path, filter_match, out_name):
    """Save the first AudioFilterComponent with FilterMatchName=filter_match and its params."""
    t = gzip.open(xml_path).read().decode() if xml_path.endswith('.prproj') else open(xml_path).read()
    for m in re.finditer(r'\n\t<AudioFilterComponent ObjectID="(\d+)".*?\n\t</AudioFilterComponent>', t, re.S):
        if filter_match in m.group(0):
            parts = [m.group(0)] + [obj(t, r).group(0) for r in re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"', m.group(0))]
            os.makedirs(TPL, exist_ok=True)
            open(os.path.join(TPL, out_name + '.xml'), 'w').write(''.join(parts))
            return len(parts)
    raise SystemExit('filter not found')

def set_param(block, value):
    v = repr(float(value))
    if '<CurrentValue>' in block:
        block = re.sub(r'<CurrentValue>[^<]*', '<CurrentValue>' + v, block)
        block = re.sub(r'(<StartKeyframe>[^,]+,)[^,]*', r'\g<1>' + v, block)
    else:
        block = block.replace('<IsTimeVarying>', '<StartKeyframe>-91445760000000000,%s,0,0,0,0,0,0</StartKeyframe>\n\t\t<CurrentValue>%s</CurrentValue>\n\t\t<IsTimeVarying>' % (v, v), 1)
    return block

def add_fx(t, clip, fx, values, nid):
    parts = re.findall(r'\n\t<\w+ ObjectID="\d+".*?\n\t</\w+>', open(os.path.join(TPL, fx + '.xml')).read(), re.S)
    ids = [re.search(r'ObjectID="(\d+)"', p).group(1) for p in parts]
    remap = {}
    for o in ids: remap[o] = str(nid); nid += 1
    out = []
    for p in parts:
        p = re.sub(r'(Object(?:ID|Ref)=")(\d+)"', lambda m: m.group(1) + remap.get(m.group(2), m.group(2)) + '"', p)
        name = re.search(r'<Name>([^<]*)', p)
        if name and name.group(1) in values and 'AudioComponentParam' in p[:40]:
            p = set_param(p, values[name.group(1)])
        out.append(p)
    missing = set(values) - {re.search(r'<Name>([^<]*)', p).group(1) for p in out[1:] if '<Name>' in p}
    if missing: raise SystemExit('unknown params %s' % missing)
    item = obj(t, clip).group(0)
    chain_id = re.search(r'<Components ObjectRef="(\d+)"', item).group(1)
    cm = obj(t, chain_id); ch = cm.group(0)
    idx = [int(x) for x in re.findall(r'<Component Index="(\d+)"', ch)]
    last = list(re.finditer(r'\n(\t+)<Component Index="\d+" ObjectRef="\d+"/>', ch))[-1]
    line = '\n%s<Component Index="%d" ObjectRef="%s"/>' % (last.group(1), max(idx) + 1, remap[ids[0]])
    ch2 = ch[:last.end()] + line + ch[last.end():]
    t = t[:cm.start()] + ch2 + t[cm.end():]
    t = t.replace('\n</PremiereData>', ''.join(out) + '\n</PremiereData>')
    return t, nid

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out'); ap.add_argument('--plan', required=True)
    a = ap.parse_args()
    if os.path.abspath(a.inp) == os.path.abspath(a.out): raise SystemExit('OUT must be a new file')
    t = gzip.open(a.inp).read().decode()
    nid = max(int(x) for x in re.findall(r'ObjectID="(\d+)"', t)) + 1
    for step in json.load(open(a.plan)):
        t, nid = add_fx(t, step['clip'], step['fx'], step.get('set', {}), nid)
    with gzip.open(a.out, 'wb') as f: f.write(t.encode())
    print('wrote', a.out, 'steps', len(json.load(open(a.plan))))

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'cut':
        print('template objects', cut_template(sys.argv[2], sys.argv[3], sys.argv[4]))
    else:
        main()
