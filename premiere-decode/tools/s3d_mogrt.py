#!/usr/bin/env python3
"""By-file edits of After Effects-made .mogrt clips (AE.ADBE Capsule "Graphic Parameters") in a .prproj.
  s3d_mogrt.py list IN
  s3d_mogrt.py set-text  IN OUT --clip ID --control NAME --text T [--runlen keep|update]
  s3d_mogrt.py set-color IN OUT --clip ID --control NAME --rgb RRGGBB
  s3d_mogrt.py set-check IN OUT --clip ID --control NAME --value true|false
ID = ObjectID of the track item's Capsule component, or of the VideoClipTrackItem holding it (see `list`).
Only track-item instances (private data is an empty reference) are edited, never the master clip's defaults.
Never writes IN, refuses if OUT exists. Standard library only."""
import sys, os, re, gzip, json, base64, random, argparse

def load(p): return gzip.open(p).read().decode('utf-8')
def save(t, p): open(p, 'wb').write(gzip.compress(t.encode('utf-8'), mtime=0))

def objm(t, oid):
    m = re.search(r'\n\t<(\w+) ObjectID="%s"[^>]*>.*?\n\t</\1>' % re.escape(str(oid)), t, re.S)
    if not m: raise SystemExit('object %s not found' % oid)
    return m

def check_refs(t):
    ids = set(re.findall(r'ObjectID="(\d+)"', t)); uids = set(re.findall(r'ObjectUID="([^"]+)"', t))
    bad = [r for r in re.findall(r'ObjectRef="(\d+)"', t) if r not in ids] + [r for r in re.findall(r'ObjectURef="([^"]+)"', t) if r not in uids]
    car = set(re.findall(r'BinaryHash="([^"]+)"[^>/]*>[^<]*\S', t))
    ref = set(re.findall(r'BinaryHash="([^"]+)"', t))
    return len(bad), len(ref - car)

def capsules(t):
    """[(comp_id, is_instance, {ParameterID: (oid, name)}, capParams or None, track_item_id)]"""
    out = []
    for m in re.finditer(r'<VideoFilterComponent ObjectID="(\d+)"[^>]*>.*?</VideoFilterComponent>', t, re.S):
        c = m.group(0)
        if '<MatchName>AE.ADBE Capsule</MatchName>' not in c: continue
        cid = m.group(1)
        pd = re.search(r'<PremiereFilterPrivateData[^>]*BinaryHash="([^"]*)"(/>|[^>]*>)', c)
        inst = bool(pd and pd.group(2) == '/>')
        caps = None
        if not inst:
            b = re.search(r'<PremiereFilterPrivateData[^>]*>([^<]*)<', c)
            caps = json.loads(base64.b64decode(b.group(1)).decode('utf-16-le'))['capsuleparams']['capParams']
        else:  # the master carrier with the same hash
            h = pd.group(1)
            mm = re.search(r'<PremiereFilterPrivateData Encoding="base64" BinaryHash="%s">([^<]+)<' % re.escape(h), t)
            if mm: caps = json.loads(base64.b64decode(mm.group(1)).decode('utf-16-le'))['capsuleparams']['capParams']
        params = {}
        for idx, pid in re.findall(r'<Param Index="(\d+)" ObjectRef="(\d+)"', c):
            x = objm(t, pid).group(0)
            params[int(idx)] = (pid, x)
        # owner chain / track item
        item = None
        ch = re.search(r'<Component Index="\d+" ObjectRef="%s"/>' % cid, t)
        if ch:
            chain_id = re.search(r'ObjectID="(\d+)"', t[:ch.start()][t[:ch.start()].rfind('\n\t<'):]).group(1)
            it = re.search(r'\n\t<VideoClipTrackItem ObjectID="(\d+)"(?:(?!\n\t</VideoClipTrackItem>).)*?<Components ObjectRef="%s"/>' % chain_id, t, re.S)
            if it: item = it.group(1)
        out.append((cid, inst, params, caps, item))
    return out

TYPES = {0: 'text', 2: 'checkbox', 3: 'colour', 4: 'group'}

def find(t, clip, control):
    for cid, inst, params, caps, item in capsules(t):
        if str(clip) in (cid, item):
            if not inst: raise SystemExit('%s is a master-clip component (defaults); use the track-item component' % cid)
            for i, cp in enumerate(caps):
                if cp.get('capPropUIName') == control:
                    pid, x = params[i]
                    return cp, pid, x
            raise SystemExit('control %r not found; have %s' % (control, [c.get('capPropUIName') for c in caps]))
    raise SystemExit('clip/component %s not found' % clip)

def put(t, pid, old, new):
    m = objm(t, pid); s = m.group(0)
    assert s == old
    return t[:m.start()] + new + t[m.end():]

def new_hash(nbytes):
    return ''.join('%02x' % random.randrange(256) for _ in range(12)).__str__()[:8] + '-' + '-'.join(
        ''.join('%02x' % random.randrange(256) for _ in range(2)) for _ in range(3)) + '-' + ''.join('%02x' % random.randrange(256) for _ in range(2)) + '%08x' % (nbytes + 12)

def do_text(t, a):
    cp, pid, x = find(t, a.clip, a.control)
    if cp['capPropType'] != 0: raise SystemExit('control is not text')
    m = re.search(r'<StartKeyframeValue Encoding="base64" BinaryHash="([^"]+)"(/>|>([^<]*)</StartKeyframeValue>)', x)
    h = m.group(1)
    raw = m.group(3) and base64.b64decode(m.group(3))
    if not raw:  # reference: find the carrier
        mm = re.search(r'<StartKeyframeValue Encoding="base64" BinaryHash="%s">([^<]+)<' % re.escape(h), t)
        if not mm: raise SystemExit('no carrier for %s' % h)
        raw = base64.b64decode(mm.group(1))
    elif len(re.findall(r'BinaryHash="%s"' % re.escape(h), t)) > 1:
        raise SystemExit('param carries a shared blob; refusing')
    s = raw.decode('utf-16-le'); j = json.loads(s)
    assert json.dumps(j, separators=(',', ':'), ensure_ascii=False) == s, 'unexpected JSON layout'
    j['textEditValue'] = a.text
    if a.runlen == 'update':
        j['fontTextRunLength'] = [len(a.text.encode('utf-16-le')) // 2]
    ns = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode('utf-16-le')
    nh = new_hash(len(ns))
    b64 = base64.b64encode(ns).decode()
    new = x.replace(m.group(0), '<StartKeyframeValue Encoding="base64" BinaryHash="%s">%s</StartKeyframeValue>' % (nh, b64))
    return put(t, pid, x, new), 'text %r of param %s -> %r (hash %s, runlen %s)' % (a.control, pid, a.text, nh, j['fontTextRunLength'])

def do_color(t, a):
    cp, pid, x = find(t, a.clip, a.control)
    if cp['capPropType'] != 3: raise SystemExit('control is not a colour')
    rgb = a.rgb.lstrip('#'); assert re.fullmatch(r'[0-9a-fA-F]{6}', rgb)
    r, g, b = (int(rgb[i:i+2], 16) for i in (0, 2, 4))
    v = (256 << 48) | ((r * 256) << 32) | ((g * 256) << 16) | (b * 256)   # A=1.0, then R,G,B, each 8.8 fixed point
    new = re.sub(r'(<StartKeyframe>-?\d+,)\d+(,)', lambda m: m.group(1) + str(v) + m.group(2), x, count=1)
    if new == x: raise SystemExit('colour value unchanged or not found')
    return put(t, pid, x, new), 'colour %r of param %s -> #%s (value %d)' % (a.control, pid, rgb, v)

def do_check(t, a):
    cp, pid, x = find(t, a.clip, a.control)
    if cp['capPropType'] != 2: raise SystemExit('control is not a checkbox')
    new = re.sub(r'(<StartKeyframe>-?\d+,)(?:true|false)(,)', lambda m: m.group(1) + a.value + m.group(2), x, count=1)
    return put(t, pid, x, new), 'checkbox %r of param %s -> %s' % (a.control, pid, a.value)

def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='op', required=True)
    p = sp.add_parser('list'); p.add_argument('inp')
    for n in ('set-text', 'set-color', 'set-check'):
        p = sp.add_parser(n); p.add_argument('inp'); p.add_argument('out')
        p.add_argument('--clip', required=True); p.add_argument('--control', required=True)
        if n == 'set-text': p.add_argument('--text', required=True); p.add_argument('--runlen', choices=['keep', 'update'], default='update')
        if n == 'set-color': p.add_argument('--rgb', required=True)
        if n == 'set-check': p.add_argument('--value', required=True, choices=['true', 'false'])
    a = ap.parse_args(); t = load(a.inp)
    if a.op == 'list':
        for cid, inst, params, caps, item in capsules(t):
            print('component %s %s trackitem %s' % (cid, 'instance' if inst else 'master-defaults', item))
            if not inst: continue
            for i, cp in enumerate(caps):
                ty = cp.get('capPropType'); x = params[i][1]; val = ''
                if ty == 0:
                    mm = re.search(r'BinaryHash="([^"]+)"[^>]*?(/>|>([^<]*)<)', x[x.find('<StartKeyframeValue'):])
                    h = mm.group(1)
                    c = mm.group(3) or re.search(r'<StartKeyframeValue Encoding="base64" BinaryHash="%s">([^<]+)<' % re.escape(h), t).group(1)
                    val = json.loads(base64.b64decode(c).decode('utf-16-le'))['textEditValue']
                elif ty in (2, 3):
                    v = re.search(r'<StartKeyframe>-?\d+,([^,]+),', x).group(1)
                    if ty == 3:
                        n = int(v)
                        val = '#%02x%02x%02x' % tuple(min(255, round(((n >> s) & 0xffff) / 256)) for s in (32, 16, 0))
                    else: val = v
                if ty != 4: print('  %-14s %-9s %s' % (cp.get('capPropUIName'), TYPES.get(ty, ty), val))
        return
    if os.path.exists(a.out): raise SystemExit('OUT exists')
    t2, msg = {'set-text': do_text, 'set-color': do_color, 'set-check': do_check}[a.op](t, a)
    d, nc = check_refs(t2)
    if d or nc: raise SystemExit('refusing: dangling %d, hashes without carrier %d' % (d, nc))
    save(t2, a.out); print(msg)
main()
