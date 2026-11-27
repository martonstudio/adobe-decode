#!/usr/bin/env python3
"""c9_video_effects: edit the video effect chain of a clip in a .prproj by file (Premiere closed).

    python3 c9_video_effects.py <operation> IN.prproj OUT.prproj [options]

Never writes IN; refuses when OUT exists. Python 3 standard library only. Edits the decompressed XML as
text: every byte it does not touch stays as it is. New ObjectIDs are above the current maximum.
Facts and status of every operation: ../areas/c9_video_effects.md

Operations (CLIP = ObjectID of a VideoClipTrackItem, see `list`):
  list        IN                       clips with their video effect chain (components and parameter values)
  set         IN OUT --clip C --fx NAME --param P --value V       static value (NAME = display or match name)
  motion      IN OUT --clip C [--position X,Y] [--scale S] [--scale-width W] [--uniform true|false]
                                   [--rotation DEG] [--anchor X,Y] [--antiflicker V]
  opacity     IN OUT --clip C --value PERCENT
  blend       IN OUT --clip C --mode NAME            (Normal, Multiply, Screen ... see BLEND)
  crop        IN OUT --clip C [--left P] [--right P] [--top P] [--bottom P] [--feather F]
  keys        IN OUT --clip C --fx NAME --param P --key SEC:VALUE[:linear|hold|bezier] ...
  add-effect  IN OUT --clip C --fx NAME --seed SEED.prproj [--set PARAM=VALUE ...]
  remove-effect IN OUT --clip C --fx NAME
  remove-keys IN OUT --clip C --fx NAME --param P (--at SEC | --start S --end E)   remove keyframes (static again when none left)
  remove-all-effects IN OUT --clip C       every effect except Motion and Opacity
  copy-effect IN OUT --src SRCCLIP --clip DSTCLIP --fx NAME     clone the effect with its values onto another clip
  copy-values IN OUT --src SRCCLIP --clip DSTCLIP --fx NAME     copy the values onto the same effect of the target
  remove-transition IN OUT --track TRANSITION_OBJECT_ID   (see list-transitions IN)
  reverse     IN OUT --clip TRACKITEM [--speed S]    play backwards (run once per video and per audio track item)
  interp      IN OUT --clip TRACKITEM --mode 0|1|2   time interpolation: 0 frame sampling, 1 frame blending, 2 optical flow
  scale-to-frame IN OUT --clip TRACKITEM [--value 0|1]   Scale to Frame Size flag of the clip's project item (1 default)
  remap       IN OUT --clip TRACKITEM --key TIMELINE_SEC:SOURCE_SEC ...   Time Remapping keyframes (video; audio is not remapped)
  transition  IN OUT --seed SEED.prproj --fx NAME --clip OUTCLIP --track INCLIP [--duration SEC]   (adjacent clips; --track = incoming clip id)
  (see the module docstrings of each function for details)
Values: Position/Anchor are fractions of the sequence frame (0..1) written "x:y"; Scale is percent;
Rotation degrees; Opacity percent; Blend Mode an index (BLEND); Crop percent.
"""
import gzip, re, sys, os, secrets, base64, uuid, html

TICKS = 254016000000
NEG = '-91445760000000000'

BLEND = ['Color', 'Color Burn', 'Color Dodge', 'Darken', 'Darker Color', 'Difference', 'Dissolve', 'Exclusion',
         'Hard Light', 'Hard Mix', 'Hue', 'Lighten', 'Lighter Color', 'Linear Burn', 'Linear Dodge', 'Linear Light',
         'Luminosity', 'Multiply', 'Normal', 'Overlay', 'Pin Light', 'Saturation', 'Screen', 'Soft Light',
         'Vivid Light', 'Subtract', 'Divide']

# parameter index -> default value of the intrinsic effects (Premiere 26.5.3)
DEFAULTS = {
    'AE.ADBE Motion': [(0, (0.5, 0.5)), (1, 100.0), (2, 100.0), (3, True), (4, 0.0), (5, (0.5, 0.5)), (6, 0.0),
                       (7, 0.0), (8, 0.0), (9, 0.0), (10, 0.0)],
    'AE.ADBE Opacity': [(0, 100.0), (1, 18), (2, 0)],
    'AE.ADBE AECrop': [(0, 0.0), (1, 0.0), (2, 0.0), (3, 0.0), (4, False), (5, 0)],
}

OBJ = r'\n\t<(\w+) ObjectID="%s"[^>]*>.*?\n\t</\1>'


def load(path):
    return gzip.open(path).read().decode('utf-8')


def save(text, path):
    if os.path.exists(path):
        raise SystemExit('refusing to overwrite ' + path)
    open(path, 'wb').write(gzip.compress(text.encode('utf-8'), mtime=0))


def obj(text, oid):
    m = re.search(OBJ % re.escape(str(oid)), text, re.S)
    if not m:
        raise KeyError(oid)
    return m


def max_oid(text):
    return max(int(x) for x in re.findall(r'\n\t<\w+ ObjectID="(\d+)"', text))


def check_refs(text):
    ids = set(re.findall(r'ObjectID="(\d+)"', text))
    uids = set(re.findall(r'ObjectUID="([^"]+)"', text))
    bad = [r for r in re.findall(r'ObjectRef="(\d+)"', text) if r not in ids]
    bad += [r for r in re.findall(r'ObjectURef="([^"]+)"', text) if r not in uids]
    car = set(re.findall(r'<\w+ Encoding="base64" BinaryHash="([^"]+)">[^<]*\S', text))
    ref = set(re.findall(r'<\w+ Encoding="base64" BinaryHash="([^"]+)"', text))
    return {'dangling_refs': len(bad), 'hashes_without_carrier': len(ref - car)}


def _append(text, xml):
    i = text.rindex('</PremiereData>')
    return text[:i] + xml + text[i:]


# ---- chain access -----------------------------------------------------------------------------
def video_items(text):
    """ObjectIDs of every VideoClipTrackItem."""
    return re.findall(r'\n\t<VideoClipTrackItem ObjectID="(\d+)"', text)


def chain_id(text, item_id):
    item = obj(text, item_id).group(0)
    return re.search(r'<ComponentOwner[^>]*>\s*<Components ObjectRef="(\d+)"', item).group(1)


def comps(text, cid):
    """[(index, component oid, match name, display name, component ID)] of a chain."""
    ch = obj(text, cid).group(0)
    out = []
    for idx, r in re.findall(r'<Component Index="(\d+)" ObjectRef="(\d+)"', ch):
        b = obj(text, r).group(0)
        mn = re.search(r'<MatchName>([^<]*)', b)
        dn = re.search(r'<DisplayName>([^<]*)', b)
        i = re.search(r'(?:</Params>|<Params[^>]*/>|<Component Version="\d+">)\s*<ID>(\d+)', b) or re.search(r'<ID>(\d+)</ID>', b)
        out.append((int(idx), r, mn.group(1) if mn else None, dn.group(1) if dn else None, int(i.group(1)) if i else None))
    return out


def params(text, comp_oid):
    """[(index, param oid, name)]"""
    cx = obj(text, comp_oid).group(0)
    out = []
    for i, r in re.findall(r'<Param Index="(\d+)" ObjectRef="(\d+)"', cx):
        n = re.search(r'<Name>([^<]*)', obj(text, r).group(0))
        out.append((int(i), r, n.group(1) if n else ''))
    return out


def find_comp(text, item_id, fx):
    """component oid: fx = match name, display name, or 'Name#k' (k-th match, 0-based)."""
    k = 0
    if '#' in fx:
        fx, k = fx.rsplit('#', 1); k = int(k)
    hits = [c for c in comps(text, chain_id(text, item_id)) if fx in (c[2] and html.unescape(c[2]), c[3] and html.unescape(c[3]))]
    if len(hits) <= k:
        raise SystemExit('clip %s has no effect %r (has: %s)' % (item_id, fx, ', '.join('%s/%s' % (c[3], c[2]) for c in comps(text, chain_id(text, item_id)))))
    return hits[k][1]


def find_param(text, comp_oid, name):
    ps = params(text, comp_oid)
    if name.startswith('#'):
        return ps[int(name[1:])][1]
    hit = [p for p in ps if p[2] == name]
    if not hit:
        raise SystemExit('no parameter %r (has: %s)' % (name, ', '.join(repr(p[2]) for p in ps)))
    return hit[0][1]


# ---- parameter text ---------------------------------------------------------------------------
def fnum(v):
    """number as Premiere writes it: 50. for whole floats, 17 significant digits otherwise."""
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, str):
        return v
    if isinstance(v, int):
        return str(v)
    if float(v).is_integer():
        return '%d.' % int(v)
    return '%.17g' % v


def gnum(v):
    """tangent/influence numbers: whole values without a dot (Premiere writes 25, 0.16666666666666666)."""
    return '%.17g' % v


def fval(v):
    if isinstance(v, (tuple, list)):
        return ':'.join(fnum(x) for x in v)
    return fnum(v)


def set_static(text, param_oid, value):
    """Write the value of a parameter that has no keyframes (StartKeyframe); drops IsTimeVarying/Keyframes."""
    m = obj(text, param_oid)
    x = m.group(0)
    sk = re.search(r'<StartKeyframe>([^<]*)</StartKeyframe>', x)
    if not sk:
        raise SystemExit('parameter %s has no StartKeyframe (not a plain value)' % param_oid)
    t = sk.group(1).split(',')
    t[1] = fval(value)
    x = x[:sk.start()] + '<StartKeyframe>' + ','.join(t) + '</StartKeyframe>' + x[sk.end():]
    x = re.sub(r'\s*<IsTimeVarying>[^<]*</IsTimeVarying>', '', x)
    x = re.sub(r'\s*<Keyframes>[^<]*</Keyframes>', '', x)
    return text[:m.start()] + x + text[m.end():]


INTERP = {'linear': 0, 'hold': 4, 'bezier': 5}


def build_keyframes(keys, point=False):
    """keys = [(ticks, value, interp)], value float or (x, y). Returns the <Keyframes> text.
    One key = ticks,value,type,0,inSlope,inInfluence,outSlope,outInfluence;  slopes are value units per
    second of the adjoining segment (as written by Premiere for linear keys), influence 1/6 (linear) or 1/3
    (hold/bezier outgoing). Points add ,5,4,inX,inY,outX,outY (spatial tangents = 1/6 of the segment)."""
    keys = sorted(keys, key=lambda k: k[0])
    n = len(keys)

    def comp(v, i):
        return v[i] if isinstance(v, (tuple, list)) else v

    out = []
    for i, (t, v, it) in enumerate(keys):
        typ = INTERP[it]
        if point:
            # a segment's slope = speed in value units/s; Premiere's own numbers were not reproduced exactly
            def seg(a, b):
                (ta, va, _), (tb, vb, _) = a, b
                dt = (tb - ta) / TICKS
                return (sum((vb[j] - va[j]) ** 2 for j in range(2)) ** 0.5) / dt if dt else 0
            sin = seg(keys[i - 1], keys[i]) if i > 0 else 0
            sout = seg(keys[i], keys[i + 1]) if i < n - 1 and typ == 0 else 0
        else:
            def seg(a, b):
                dt = (b[0] - a[0]) / TICKS
                return (b[1] - a[1]) / dt if dt else 0
            sin = seg(keys[i - 1], keys[i]) if i > 0 and keys[i - 1][2] == 'linear' else 0
            sout = seg(keys[i], keys[i + 1]) if i < n - 1 and typ == 0 else 0
        oinf = 1 / 6 if typ == 0 else 1 / 3
        s = '%d,%s,%d,0,%s,%s,%s,%s' % (t, fval(v), typ, gnum(sin), gnum(1 / 6), gnum(sout), gnum(oinf))
        if point:
            nx = keys[i + 1] if i < n - 1 else None
            pv = keys[i - 1] if i > 0 else None
            # spatial tangents (Premiere: out = +delta/6 to the next key, in = -delta/6 from the previous key)
            s += ',5,4,%s,%s,%s,%s' % (gnum((pv[1][0] - v[0]) / 6 if pv else 0), gnum((pv[1][1] - v[1]) / 6 if pv else 0),
                                       gnum((nx[1][0] - v[0]) / 6 if nx else 0), gnum((nx[1][1] - v[1]) / 6 if nx else 0))
        out.append(s + ';')
    return ''.join(out)


def set_keys(text, param_oid, keys, fps_ticks=None):
    """keys: [(seconds, value, interp)] -> param becomes time varying. Time = seconds from the clip's
    media in point (ticks = seconds * TICKS)."""
    m = obj(text, param_oid)
    x = m.group(0)
    point = x.lstrip().startswith('<PointComponentParam')
    kk = [(int(round(s * TICKS)), v, it) for s, v, it in keys]
    kxml = build_keyframes(kk, point)
    x = re.sub(r'\s*<IsTimeVarying>[^<]*</IsTimeVarying>', '', x)
    x = re.sub(r'\s*<Keyframes>[^<]*</Keyframes>', '', x)
    sk = re.search(r'(\n\t*)<StartKeyframe>[^<]*</StartKeyframe>', x)
    ind = sk.group(1)
    x = x[:sk.start()] + ind + '<IsTimeVarying>true</IsTimeVarying>' + x[sk.start():sk.end()] + ind + '<Keyframes>' + kxml + '</Keyframes>' + x[sk.end():]
    return text[:m.start()] + x + text[m.end():]


# ---- cloning components from a seed project ---------------------------------------------------
def _blobs(text):
    return {m.group(2): m.group(3) for m in re.finditer(r'<(\w+) Encoding="base64" BinaryHash="([^"]+)">([^<]*\S[^<]*)</\1>', text)}


def clone_component(text, seed, comp_oid):
    """Copy component `comp_oid` of the seed text and every object it references into `text` with new
    ObjectIDs. Hashed blobs (OpaqueData, PremiereFilterPrivateData ...) become a carrier when the hash has no carrier
    in `text`, else an empty reference. Returns (text, new component oid)."""
    todo, seen = [comp_oid], []
    while todo:
        o = todo.pop(0)
        if o in seen:
            continue
        seen.append(o)
        for r in re.findall(r'ObjectRef="(\d+)"', obj(seed, o).group(0)):
            todo.append(r)
    nid = max_oid(text) + 1
    remap = {o: str(nid + i) for i, o in enumerate(seen)}
    have = set(_blobs(text))
    sblobs = _blobs(seed)
    xml = []
    for o in seen:
        x = obj(seed, o).group(0)
        x = re.sub(r'(ObjectID=")%s"' % o, r'\g<1>%s"' % remap[o], x, count=1)
        x = re.sub(r'(ObjectRef=")(\d+)"', lambda m: m.group(1) + remap[m.group(2)] + '"', x)
        # a clone must not carry the seed's ObjectUID
        x = re.sub(r' ObjectUID="[^"]+"', lambda m: ' ObjectUID="%s"' % uuid.uuid4(), x)

        def fix(m):
            tag, h = m.group(1), m.group(2)
            if h in have:
                return '<%s Encoding="base64" BinaryHash="%s"/>' % (tag, h)
            if h not in sblobs:
                raise SystemExit('seed has no carrier for hash ' + h)
            have.add(h)
            return '<%s Encoding="base64" BinaryHash="%s">%s</%s>' % (tag, h, sblobs[h], tag)
        x = re.sub(r'<(\w+) Encoding="base64" BinaryHash="([^"]+)"(?:/>|>[^<]*</\1>)', fix, x)
        xml.append(x)
    return _append(text, '\n' + '\n'.join(xml) + '\n'), remap[comp_oid]


def seed_comp(seed, fx):
    """find a component by match or display name in any chain of the seed; returns oid."""
    fx = html.unescape(fx)   # names from the JSON inventories are XML-escaped (&amp;)
    for m in re.finditer(r'\n\t<VideoFilterComponent ObjectID="(\d+)"[^>]*>.*?\n\t</VideoFilterComponent>', seed, re.S):
        x = m.group(0)
        mn = re.search(r'<MatchName>([^<]*)', x); dn = re.search(r'<DisplayName>([^<]*)', x)
        if fx in (mn and html.unescape(mn.group(1)), dn and html.unescape(dn.group(1))):
            return m.group(1)
    raise SystemExit('seed has no video effect ' + fx)


def attach(text, item_id, comp_oid, front=False):
    """Append (or put first) the component in the clip's chain; gives it the next free Component/ID
    unless it is Motion (1) or Opacity (2); drops the chain's Default* flag of an intrinsic that is now present."""
    cid = chain_id(text, item_id)
    cm = obj(text, cid)
    ch = cm.group(0)
    cx = obj(text, comp_oid).group(0)
    mn = re.search(r'<MatchName>([^<]*)', cx).group(1)
    existing = comps(text, cid)
    used = {c[4] for c in existing if c[4]} | {1, 2}
    if mn == 'AE.ADBE Motion':
        newid = 1
        ch = re.sub(r'\s*<DefaultMotion>[^<]*</DefaultMotion>', '', ch)
        ch = re.sub(r'\s*<DefaultMotionComponentID>[^<]*</DefaultMotionComponentID>', '', ch)
        front = True
    elif mn == 'AE.ADBE Opacity':
        newid = 2
        ch = re.sub(r'\s*<DefaultOpacity>[^<]*</DefaultOpacity>', '', ch)
        ch = re.sub(r'\s*<DefaultOpacityComponentID>[^<]*</DefaultOpacityComponentID>', '', ch)
        front = True
    else:
        newid = max(used) + 1
    text = text[:cm.start()] + ch + text[cm.end():]
    cm = obj(text, cid); ch = cm.group(0)
    # reorder: Motion, Opacity first (intrinsics), then the rest in their order
    refs = [r for _, r in re.findall(r'<Component Index="(\d+)" ObjectRef="(\d+)"/>', ch)]
    order = ([comp_oid] + refs) if front else (refs + [comp_oid])
    if mn == 'AE.ADBE Opacity' and any(c[2] == 'AE.ADBE Motion' for c in existing):
        mi = [c[1] for c in existing if c[2] == 'AE.ADBE Motion'][0]
        order = [r for r in refs]; order.insert(order.index(mi) + 1, comp_oid)
    body = ''.join('\n\t\t\t\t<Component Index="%d" ObjectRef="%s"/>' % (i, r) for i, r in enumerate(order))
    if re.search(r'<Components Version="1">', ch):
        ch2 = re.sub(r'(<Components Version="1">)\s*(?:<Component Index="\d+" ObjectRef="\d+"/>\s*)*(</Components>)',
                     lambda m: m.group(1) + body + '\n\t\t\t' + m.group(2), ch)
    else:
        ch2 = re.sub(r'(<ComponentChain Version="3">)', lambda m: m.group(1) + '\n\t\t\t<Components Version="1">' + body + '\n\t\t\t</Components>', ch, count=1)
    text = text[:cm.start()] + ch2 + text[cm.end():]
    xm = obj(text, comp_oid)
    return text[:xm.start()] + re.sub(r'(</Params>\s*|<Params[^>]*/>\s*|<Component Version="\d+">\s*)<ID>\d+</ID>', lambda m: m.group(1) + '<ID>%d</ID>' % newid, xm.group(0), count=1) + text[xm.end():]


def ensure(text, item_id, fx, seed):
    """the clip's component fx, cloned from the seed when the clip does not have it (Motion/Opacity of a
    fresh clip live only as Default* flags until materialised)."""
    try:
        return text, find_comp(text, item_id, fx)
    except SystemExit:
        if fx not in ('AE.ADBE Motion', 'AE.ADBE Opacity', 'AE.ADBE AECrop', 'Motion', 'Opacity', 'Crop'):
            raise
    text, new = clone_component(text, seed, seed_comp(seed, fx))
    # a seed component may carry edited values: put the intrinsic parameters back to Premiere's defaults
    mn = re.search(r'<MatchName>([^<]*)', obj(text, new).group(0)).group(1)
    for k, (pi, v) in enumerate(DEFAULTS.get(mn, [])):
        text = set_static(text, params(text, new)[pi][1], v)
    text = attach(text, item_id, new)
    return text, new


def remove_comp(text, item_id, comp_oid):
    cid = chain_id(text, item_id)
    cm = obj(text, cid); ch = cm.group(0)
    refs = [r for _, r in re.findall(r'<Component Index="(\d+)" ObjectRef="(\d+)"/>', ch) if r != comp_oid]
    body = ''.join('\n\t\t\t\t<Component Index="%d" ObjectRef="%s"/>' % (i, r) for i, r in enumerate(refs))
    ch2 = re.sub(r'(<Components Version="1">)\s*(?:<Component Index="\d+" ObjectRef="\d+"/>\s*)*(</Components>)',
                 lambda m: m.group(1) + body + '\n\t\t\t' + m.group(2), ch)
    text = text[:cm.start()] + ch2 + text[cm.end():]
    for o in [comp_oid] + [p[1] for p in params(text, comp_oid)]:
        mm = obj(text, o)
        text = text[:mm.start()] + text[mm.end():]
    return text


def add_transition(text, seed, fx, out_clip, in_clip, duration=1.0):
    """Put a transition between two adjacent VideoClipTrackItems (out_clip ends where in_clip starts).
    Clones the VideoTransitionTrackItem (and its VideoFilterComponent) of match/display name `fx` from the seed
    project; Start/End = the cut -/+ the duration split 0.48 / 0.52 (what Premiere wrote for 1 s at 25 fps),
    Alignment = cut - Start. Adds TailTransition to out_clip and HeadTransition to in_clip."""
    soid = None
    for m in re.finditer(r'\n\t<VideoTransitionTrackItem ObjectID="(\d+)"[^>]*>.*?\n\t</VideoTransitionTrackItem>', seed, re.S):
        mn = re.search(r'<MatchName>([^<]*)', m.group(0)); dn = re.search(r'<DisplayName>([^<]*)', m.group(0))
        if fx in (html.unescape(mn.group(1)), html.unescape(dn.group(1))):
            soid = m.group(1); break
    if soid is None:
        raise SystemExit('seed has no transition ' + fx)
    cut = int(re.search(r'<End>(\d+)</End>', obj(text, out_clip).group(0)).group(1))
    if '<Start>%d</Start>' % cut not in obj(text, in_clip).group(0):
        raise SystemExit('in_clip does not start where out_clip ends')
    d = int(round(duration * TICKS))
    al = int(round(0.48 * d)) - 2726   # Premiere wrote 121927677274 for 1 s at 25 fps (frame-grid offset; other durations unverified)
    x = obj(seed, soid).group(0)
    nid = max_oid(text) + 1
    comp_ref = re.search(r'<VideoFilterComponent ObjectRef="(\d+)"', x)
    if comp_ref:
        text, newc = clone_component(text, seed, comp_ref.group(1))
        x = re.sub(r'(<VideoFilterComponent ObjectRef=")\d+"', lambda m: m.group(1) + newc + '"', x)
    nid = max_oid(text) + 1
    x = re.sub(r'ObjectID="%s"' % soid, 'ObjectID="%d"' % nid, x, count=1)
    x = re.sub(r'<Start>\d+</Start>', '<Start>%d</Start>' % (cut - al), x)
    x = re.sub(r'<End>\d+</End>', '<End>%d</End>' % (cut - al + d), x)
    x = re.sub(r'<Alignment>\d+</Alignment>', '<Alignment>%d</Alignment>' % al, x)
    text = _append(text, '\n' + x + '\n')
    for clip, tag in ((out_clip, 'TailTransition'), (in_clip, 'HeadTransition')):
        m = obj(text, clip); c = m.group(0)
        sub = re.search(r'(\n\t*)<SubClip ObjectRef="\d+"/>(?:\n\t*<HeadTransition ObjectRef="\d+"/>)?', c)
        ind = re.match(r'\n\t*', sub.group(0)).group(0)
        c = c[:sub.end()] + ind + '<%s ObjectRef="%d"/>' % (tag, nid) + c[sub.end():]
        text = text[:m.start()] + c + text[m.end():]
    text = _list_in_track(text, out_clip, nid)
    return text, nid


def _list_in_track(text, out_clip, nid):
    """Add the transition to the TransitionItems list of the VideoClipTrack that holds out_clip. Without this
    entry Premiere opens the file but ignores the transition (no effect in the render)."""
    for m in re.finditer(r'\n\t<VideoClipTrack ObjectUID=.*?\n\t</VideoClipTrack>', text, re.S):
        tr = m.group(0)
        if not re.search(r'<TrackItem Index="\d+" ObjectRef="%s"/>' % out_clip, tr):
            continue
        ti = re.search(r'(<TransitionItems Version="\d+">)(\n\t*)(<TrackItems Version="1">.*?</TrackItems>)?', tr, re.S)
        if ti is None:
            raise SystemExit('track has no TransitionItems')
        if ti.group(3):
            ind = re.search(r'\n(\t*)<TrackItem ', ti.group(3)).group(1)
            ids = re.findall(r'ObjectRef="(\d+)"', ti.group(3))
            ids.append(str(nid))
            start = lambda o: int(re.search(r'<Start>(\d+)</Start>', obj(text, o).group(0)).group(1))
            ids.sort(key=start)
            body = ''.join('\n%s<TrackItem Index="%d" ObjectRef="%s"/>' % (ind, i, o) for i, o in enumerate(ids))
            new_items = '<TrackItems Version="1">' + body + '\n' + ind[:-1] + '</TrackItems>'
            tr2 = tr[:ti.start(3)] + new_items + tr[ti.end(3):]
        else:
            ind = ti.group(2)[1:]
            new_items = '\n%s<TrackItems Version="1">\n%s\t<TrackItem Index="0" ObjectRef="%d"/>\n%s</TrackItems>' % (ind, ind, nid, ind)
            tr2 = tr[:ti.end(1)] + new_items + tr[ti.end(1):]
        return text[:m.start()] + tr2 + text[m.end():]
    raise SystemExit('out_clip %s is not on a video track' % out_clip)


def reverse_clip(text, item_id, speed=1.0):
    """Play a clip backwards (video or audio track item). Premiere's layout (render-verified): the per-use
    VideoClip/AudioClip gets <PlaybackSpeed>+speed</PlaybackSpeed> and <PlayBackwards>true</PlayBackwards>
    (NEGATIVE speed freezes on the last frame, a missing PlayBackwards renders black), and InPoint/OutPoint
    are positions on the REVERSED media: In' = D - Out, Out' = D - In with D = OriginalDuration of the source.
    The track item Start/End are not changed (length = |Out - In| / speed)."""
    it = obj(text, item_id)
    if it is None:
        raise SystemExit('no track item ' + item_id)
    sub = re.search(r'<SubClip ObjectRef="(\d+)"', it.group(0)).group(1)
    clip = re.search(r'<Clip ObjectRef="(\d+)"', obj(text, sub).group(0)).group(1)
    m = obj(text, clip); c = m.group(0)
    src = re.search(r'<Source ObjectRef="(\d+)"', c).group(1)
    d = int(re.search(r'<OriginalDuration>(\d+)', obj(text, src).group(0)).group(1))
    i_in = re.search(r'<InPoint>(-?\d+)</InPoint>', c); i_out = re.search(r'<OutPoint>(-?\d+)</OutPoint>', c)
    if not (i_in and i_out) or 'PlayBackwards' in c:
        raise SystemExit('clip has no In/Out or is already reversed')
    a, b = int(i_in.group(1)), int(i_out.group(1))
    c = c.replace(i_in.group(0), '<InPoint>%d</InPoint>' % (d - b)).replace(i_out.group(0), '<OutPoint>%d</OutPoint>' % (d - a))
    c = re.sub(r'\s*<PlaybackSpeed>[^<]*</PlaybackSpeed>', '', c)
    ind = re.search(r'\n(\t*)<ClipID>', c).group(1)
    c = re.sub(r'(</ClipID>)', lambda mm: mm.group(1) + '\n%s<PlaybackSpeed>%s</PlaybackSpeed>\n%s<PlayBackwards>true</PlayBackwards>' % (ind, '%g' % abs(speed), ind), c, count=1)
    return text[:m.start()] + c + text[m.end():]


def set_time_interpolation(text, item_id, mode):
    """Time interpolation of a clip (Frame Sampling 0, Frame Blending 1, Optical Flow 2): the per-use VideoClip gets
    <TimeInterpolationType>N</TimeInterpolationType> after </Clip> (captured: set_frame_blend / set_time_interpolation,
    absent = Frame Sampling)."""
    it = obj(text, item_id)
    sub = re.search(r'<SubClip ObjectRef="(\d+)"', it.group(0)).group(1)
    clip = re.search(r'<Clip ObjectRef="(\d+)"', obj(text, sub).group(0)).group(1)
    m = obj(text, clip); c = m.group(0)
    if not c.startswith('\n\t<VideoClip '):
        raise SystemExit('track item %s is not a video clip' % item_id)
    c = re.sub(r'\n\t\t<TimeInterpolationType>\d+</TimeInterpolationType>', '', c)
    if mode:
        c = c.replace('\n\t\t</Clip>' if False else '\t\t</Clip>\n', '\t\t</Clip>\n\t\t<TimeInterpolationType>%d</TimeInterpolationType>\n' % mode, 1)
    return text[:m.start()] + c + text[m.end():]


def time_remap(text, item_id, keys):
    """Time Remapping by keyframes. keys = [(timeline_seconds_in_clip, source_seconds)] (type 6 = linear). Captured
    from an FCP XML import (Time Remap, graphdict): the per-use VideoClip gets <TimeRemapping ObjectRef> (after Source)
    -> TimeRemapping (ace5148e v2) -> Keyframes -> TimeComponentParam (278ae1f9 v9, Name Speed; the VALUE is the
    SOURCE time in seconds, the key time is ticks from the clip start; UpperBound = source duration in seconds).
    The track item End is set to Start + last key time, In = 0, Out = source duration (as Premiere wrote it)."""
    it = obj(text, item_id)
    sub = re.search(r'<SubClip ObjectRef="(\d+)"', it.group(0)).group(1)
    clip = re.search(r'<Clip ObjectRef="(\d+)"', obj(text, sub).group(0)).group(1)
    m = obj(text, clip); c = m.group(0)
    if not c.startswith('\n\t<VideoClip ') or '<TimeRemapping ' in c:
        raise SystemExit('not a video clip, or it already has Time Remapping')
    src = re.search(r'<Source ObjectRef="(\d+)"', c).group(1)
    d = int(re.search(r'<OriginalDuration>(\d+)', obj(text, src).group(0)).group(1))
    keys = sorted(keys)
    tr = max_oid(text) + 1; kp = tr + 1
    kf = ''.join('%d,%.24f,6,0,0,0,0,0;' % (int(round(t * TICKS)), v) for t, v in keys)
    xml = ('\n\t<TimeRemapping ObjectID="%d" ClassID="ace5148e-9c9b-40ed-9f82-64cb67308464" Version="2">\n\t\t<Keyframes ObjectRef="%d"/>\n\t</TimeRemapping>\n'
           '\n\t<TimeComponentParam ObjectID="%d" ClassID="278ae1f9-ab7b-4dff-a53c-21029a399a9d" Version="9">\n\t\t<Name>Speed</Name>\n'
           '\t\t<LowerBound>0</LowerBound>\n\t\t<UpperBound>%s</UpperBound>\n'
           '\t\t<StartKeyframe>%s,%.24f,0,0,0,0,0,0</StartKeyframe>\n\t\t<Keyframes>%s</Keyframes>\n\t\t<CurrentValue>0</CurrentValue>\n'
           '\t\t<ParameterID>-1</ParameterID>\n\t</TimeComponentParam>\n') % (tr, kp, kp, '%g' % (d / TICKS), NEG, keys[0][1], kf)
    c = re.sub(r'(<Source ObjectRef="\d+"/>)', lambda mm: mm.group(1) + '\n\t\t\t<TimeRemapping ObjectRef="%d"/>' % tr, c, count=1)
    c = re.sub(r'<InPoint>-?\d+</InPoint>', '<InPoint>0</InPoint>', c)
    c = re.sub(r'<OutPoint>-?\d+</OutPoint>', '<OutPoint>%d</OutPoint>' % d, c)
    text = text[:m.start()] + c + text[m.end():]
    text = _append(text, xml)
    it = obj(text, item_id); x = it.group(0)
    st = re.search(r'<Start>(\d+)</Start>', x)
    end = (int(st.group(1)) if st else 0) + int(round(keys[-1][0] * TICKS))
    x = re.sub(r'<End>\d+</End>', '<End>%d</End>' % end, x, count=1)
    return text[:it.start()] + x + text[it.end():]


def remove_keys(text, param_oid, at=None, start=None, end=None):
    """Remove keyframes of a parameter: the key at time `at` (seconds, +-1 ms), or every key with start <= time <= end.
    When no key is left, IsTimeVarying and Keyframes are removed (the param is static again; StartKeyframe stays).
    Returns (text, number of keys removed)."""
    m = obj(text, param_oid)
    x = m.group(0)
    kf = re.search(r'<Keyframes>([^<]*)</Keyframes>', x)
    if not kf:
        raise SystemExit('parameter %s has no keyframes' % param_oid)
    ents = [e for e in kf.group(1).split(';') if e]
    lo, hi = (at - 0.001, at + 0.001) if at is not None else (start, end)
    keep = [e for e in ents if not (lo <= int(e.split(',')[0]) / TICKS <= hi)]
    n = len(ents) - len(keep)
    if keep:
        x = x[:kf.start()] + '<Keyframes>' + ''.join(e + ';' for e in keep) + '</Keyframes>' + x[kf.end():]
    else:
        x = re.sub(r'\s*<IsTimeVarying>[^<]*</IsTimeVarying>', '', x)
        x = re.sub(r'\s*<Keyframes>[^<]*</Keyframes>', '', x)
    return text[:m.start()] + x + text[m.end():], n


def remove_all_comps(text, item_id):
    """Remove every component of the clip's chain except Motion and Opacity (Premiere's remove_all_effects keeps them)."""
    n = 0
    for idx, c, mn, dn, i in comps(text, chain_id(text, item_id)):
        if mn in ('AE.ADBE Motion', 'AE.ADBE Opacity'):
            continue
        text = remove_comp(text, item_id, c); n += 1
    return text, n


def copy_effect(text, src_item, dst_item, fx):
    """Copy the effect `fx` of clip src_item to clip dst_item (a clone of the component with its values, appended to the chain)."""
    c = find_comp(text, src_item, fx)
    text, new = clone_component(text, text, c)
    return attach(text, dst_item, new), new


def copy_values(text, src_item, dst_item, fx):
    """Copy the static values (StartKeyframe value field) of the effect `fx` on src_item onto the same-named parameters
    of the effect `fx` on dst_item (which must already have it)."""
    sc, dc = find_comp(text, src_item, fx), find_comp(text, dst_item, fx)
    n = 0
    for (i, so, nm), (j, do, nm2) in zip(params(text, sc), params(text, dc)):
        sv = re.search(r'<StartKeyframe>([^<]*)', obj(text, so).group(0))
        if not sv:
            continue
        dm = obj(text, do); dx = dm.group(0)
        dk = re.search(r'<StartKeyframe>([^<]*)</StartKeyframe>', dx)
        if not dk:
            continue
        t = dk.group(1).split(','); t[1] = sv.group(1).split(',')[1]
        dx = dx[:dk.start()] + '<StartKeyframe>' + ','.join(t) + '</StartKeyframe>' + dx[dk.end():]
        text = text[:dm.start()] + dx + text[dm.end():]; n += 1
    return text, n


def remove_transition(text, tid):
    """Remove a VideoTransitionTrackItem: its object (and own VideoFilterComponent + params), the Head/TailTransition refs
    on the clips, and the entry in the track's TransitionItems (the TrackItems element goes when the list is empty)."""
    tid = str(tid)
    m = obj(text, tid); x = m.group(0)
    if not x.lstrip().startswith('<VideoTransitionTrackItem'):
        raise SystemExit('%s is not a VideoTransitionTrackItem' % tid)
    comp = re.search(r'<VideoFilterComponent ObjectRef="(\d+)"', x)
    text = text[:m.start()] + text[m.end():]
    text = re.sub(r'\n\t*<(?:Head|Tail)Transition ObjectRef="%s"/>' % tid, '', text)
    for tm in re.finditer(r'<TransitionItems Version="\d+">\s*(<TrackItems Version="1">.*?</TrackItems>)', text, re.S):
        blk = tm.group(1)
        if not re.search(r'ObjectRef="%s"' % tid, blk):
            continue
        ids = [r for r in re.findall(r'ObjectRef="(\d+)"', blk) if r != tid]
        ind = re.search(r'\n(\t*)<TrackItem ', blk).group(1)
        if ids:
            new = '<TrackItems Version="1">' + ''.join('\n%s<TrackItem Index="%d" ObjectRef="%s"/>' % (ind, i, o) for i, o in enumerate(ids)) + '\n' + ind[:-1] + '</TrackItems>'
            text = text[:tm.start(1)] + new + text[tm.end(1):]
        else:
            text = text[:tm.start(1)] + text[tm.end(1):]
        break
    if comp:
        for o in [comp.group(1)] + [p[1] for p in params(text, comp.group(1))]:
            mm = obj(text, o)
            text = text[:mm.start()] + text[mm.end():]
    return text


def list_transitions(text):
    for m in re.finditer(r'\n\t<VideoTransitionTrackItem ObjectID="(\d+)"[^>]*>.*?\n\t</VideoTransitionTrackItem>', text, re.S):
        x = m.group(0)
        g = lambda t: (re.search(r'<%s>([^<]*)' % t, x) or [None, ''])[1]
        print('transition %s %s start=%s end=%s' % (m.group(1), g('DisplayName'), g('Start'), g('End')))


# ---- operations -------------------------------------------------------------------------------
def pval(s):
    s = s.strip()
    if ':' in s and not s.startswith('#'):
        return tuple(float(x) for x in s.split(':'))
    if s.lower() in ('true', 'false'):
        return s.lower() == 'true'
    try:
        return int(s)
    except ValueError:
        return float(s)


def pair(s):
    return tuple(float(x) for x in s.replace(':', ',').split(','))


def set_param_by_name(text, item_id, fx, pname, value, seed=None):
    if seed is not None:
        text, c = ensure(text, item_id, fx, seed)
    else:
        c = find_comp(text, item_id, fx)
    return set_static(text, find_param(text, c, pname), value), c


def list_clips(text):
    for it in video_items(text):
        cid = chain_id(text, it)
        ch = obj(text, cid).group(0)
        flags = ','.join(f for f in ('DefaultMotion', 'DefaultOpacity') if '<%s>true' % f in ch)
        print('clip %s chain %s defaults[%s]' % (it, cid, flags))
        for idx, c, mn, dn, i in comps(text, cid):
            print('  [%d] %s (%s) id=%s comp=%s' % (idx, dn, mn, i, c))
            for pi, p, pn in params(text, c):
                x = obj(text, p).group(0)
                sk = re.search(r'<StartKeyframe>([^<]*)', x)
                v = sk.group(1).split(',')[1] if sk else '?'
                kf = re.search(r'<Keyframes>([^<]*)', x)
                print('      %d %r = %s%s' % (pi, pn, v, ('  keys=%d' % kf.group(1).count(';')) if kf else ''))


# seed used when --seed is not given: the 126-effect inventory project, and a project whose Motion was edited once
DEFAULT_SEEDS = {'add-effect': 'c9_effects_seed.prproj', 'motion': 'c9_motion_seed.prproj'}
TRANSITION_SEEDS = ['c9_transitions_seed_a.prproj', 'c9_transitions_seed_b.prproj', 'c9_transitions_seed_c.prproj']

def set_scale_to_frame(text, item_id, on=True):
    """Scale to Frame Size (server set_scale_to_frame_size): the flag lives on the project item, not the timeline clip.
    The MASTER clip's VideoClip (MasterClip/Clips, the one whose Source is the media) gets <ScaleToFramePolicy>1</ScaleToFramePolicy>
    as its last child (captured: pr2c9_st0 -> st1; absent = off). Applies to every use of that master clip."""
    it = obj(text, item_id)
    if it is None:
        raise SystemExit('no track item ' + item_id)
    sub = re.search(r'<SubClip ObjectRef="(\d+)"', it.group(0)).group(1)
    mc = re.search(r'<MasterClip ObjectU?Ref="([^"]+)"', obj(text, sub).group(0)).group(1)
    mm = re.search(r'\n\t<MasterClip ObjectUID="%s".*?\n\t</MasterClip>' % re.escape(mc), text, re.S)
    vids = [r for r in re.findall(r'<Clip Index="\d+" ObjectRef="(\d+)"', mm.group(0)) if obj(text, r).group(0).startswith('\n\t<VideoClip ')]
    if not vids:
        raise SystemExit('master clip has no VideoClip')
    m = obj(text, vids[0]); c = m.group(0)
    c = re.sub(r'\n\t\t<ScaleToFramePolicy>\d+</ScaleToFramePolicy>', '', c)
    if on:
        c = c.replace('\n\t</VideoClip>', '\n\t\t<ScaleToFramePolicy>1</ScaleToFramePolicy>\n\t</VideoClip>', 1)
    return text[:m.start()] + c + text[m.end():]


def cli(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='c9_video_effects.py')
    ap.add_argument('op')
    ap.add_argument('inp')
    ap.add_argument('out', nargs='?')
    ap.add_argument('--clip'); ap.add_argument('--fx'); ap.add_argument('--param'); ap.add_argument('--value')
    ap.add_argument('--position'); ap.add_argument('--scale'); ap.add_argument('--scale-width'); ap.add_argument('--uniform')
    ap.add_argument('--rotation'); ap.add_argument('--anchor'); ap.add_argument('--antiflicker')
    ap.add_argument('--mode'); ap.add_argument('--left'); ap.add_argument('--right'); ap.add_argument('--top')
    ap.add_argument('--bottom'); ap.add_argument('--feather')
    ap.add_argument('--key', action='append', default=[])
    ap.add_argument('--seed'); ap.add_argument('--set', action='append', default=[])
    ap.add_argument('--speed'); ap.add_argument('--track'); ap.add_argument('--at'); ap.add_argument('--duration'); ap.add_argument('--align')
    ap.add_argument('--src'); ap.add_argument('--start'); ap.add_argument('--end')
    a = ap.parse_args(argv)
    text = load(a.inp)
    if a.op == 'list':
        list_clips(text); return
    if a.op == 'list-transitions':
        list_transitions(text); return
    if not a.out:
        raise SystemExit('OUT.prproj required')
    if os.path.exists(a.out):
        raise SystemExit('refusing to overwrite ' + a.out)
    if not a.seed and a.op in DEFAULT_SEEDS:
        a.seed = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'seeds', DEFAULT_SEEDS[a.op])
    seed = load(a.seed) if a.seed else None
    msg = ''
    if a.op == 'set':
        text, c = set_param_by_name(text, a.clip, a.fx, a.param, pval(a.value), seed)
        msg = 'set %s %s = %s on clip %s' % (a.fx, a.param, a.value, a.clip)
    elif a.op == 'motion':
        ch = []
        for opt, pname, f in (('position', 'Position', pair), ('scale', 'Scale', float), ('scale_width', 'Scale Width', float),
                              ('rotation', 'Rotation', float), ('anchor', 'Anchor Point', pair)):
            v = getattr(a, opt)
            if v is not None:
                text, _ = set_param_by_name(text, a.clip, 'AE.ADBE Motion', pname, f(v), seed); ch.append('%s=%s' % (pname, v))
        if a.uniform is not None:
            text, c = ensure(text, a.clip, 'AE.ADBE Motion', seed)
            text = set_static(text, [p for p in params(text, c) if p[2] == ' ' or p[2] == 'Uniform Scale'][0][1], a.uniform.lower() == 'true'); ch.append('Uniform Scale=' + a.uniform)
        if a.antiflicker is not None:
            text, _ = set_param_by_name(text, a.clip, 'AE.ADBE Motion', 'Anti-flicker Filter', float(a.antiflicker), seed); ch.append('Anti-flicker=' + a.antiflicker)
        msg = 'Motion on clip %s: %s' % (a.clip, ' '.join(ch))
    elif a.op == 'opacity':
        text, _ = set_param_by_name(text, a.clip, 'AE.ADBE Opacity', 'Opacity', float(a.value), seed)
        msg = 'Opacity %s on clip %s' % (a.value, a.clip)
    elif a.op == 'blend':
        i = BLEND.index(a.mode)
        text, c = ensure(text, a.clip, 'AE.ADBE Opacity', seed)
        text = set_static(text, params(text, c)[1][1], i)
        msg = 'Blend Mode %s (%d) on clip %s' % (a.mode, i, a.clip)
    elif a.op == 'crop':
        if seed is None:
            raise SystemExit('--seed needed (Crop component is cloned from a project that has one)')
        text, c = ensure(text, a.clip, 'AE.ADBE AECrop', seed)
        ch = []
        for opt, pname in (('left', 'Left'), ('right', 'Right'), ('top', 'Top'), ('bottom', 'Bottom'), ('feather', 'Edge Feather')):
            v = getattr(a, opt)
            if v is not None:
                text = set_static(text, find_param(text, c, pname), float(v)); ch.append('%s=%s' % (pname, v))
        msg = 'Crop on clip %s: %s' % (a.clip, ' '.join(ch))
    elif a.op == 'keys':
        if seed is not None:
            text, c = ensure(text, a.clip, a.fx, seed)
        else:
            c = find_comp(text, a.clip, a.fx)
        ks = []
        for k in a.key:
            p = k.split(':')
            # SEC:VALUE[:interp]  or SEC:X:Y[:interp]
            interp = 'linear'
            if p[-1] in INTERP:
                interp = p.pop()
            v = tuple(float(x) for x in p[1:]) if len(p) > 2 else float(p[1])
            ks.append((float(p[0]), v, interp))
        text = set_keys(text, find_param(text, c, a.param), ks)
        msg = '%d keys on %s %s of clip %s' % (len(ks), a.fx, a.param, a.clip)
    elif a.op == 'add-effect':
        if seed is None:
            raise SystemExit('--seed needed')
        text, new = clone_component(text, seed, seed_comp(seed, a.fx))
        text = attach(text, a.clip, new)
        for kv in a.set:
            k, v = kv.split('=', 1)
            text = set_static(text, find_param(text, new, k), pval(v))
        msg = 'added %s (component %s) to clip %s' % (a.fx, new, a.clip)
    elif a.op == 'transition':
        if seed is None:
            # no --seed: the three Premiere-made seeds hold all 153 transitions between them; use the first that has fx
            for name in TRANSITION_SEEDS:
                try:
                    s = load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'seeds', name))
                    text2, nid = add_transition(text, s, a.fx, a.clip, a.track, float(a.duration or 1.0))
                    text = text2; break
                except SystemExit as e:
                    if not str(e).startswith('seed has no transition'):
                        raise
            else:
                raise SystemExit('no seed has transition ' + a.fx)
        else:
            text, nid = add_transition(text, seed, a.fx, a.clip, a.track, float(a.duration or 1.0))
        msg = 'transition %s (object %d) between clips %s and %s' % (a.fx, nid, a.clip, a.track)
    elif a.op == 'reverse':
        text = reverse_clip(text, a.clip, float(a.speed or 1.0))
        msg = 'reversed clip %s at speed %s' % (a.clip, a.speed or 1)
    elif a.op == 'interp':
        text = set_time_interpolation(text, a.clip, int(a.mode))
        msg = 'time interpolation %s on clip %s' % (a.mode, a.clip)
    elif a.op == 'scale-to-frame':
        text = set_scale_to_frame(text, a.clip, a.value != '0')
        msg = 'scale to frame size %s on the master clip of item %s' % ('off' if a.value == '0' else 'on', a.clip)
    elif a.op == 'remap':
        text = time_remap(text, a.clip, [tuple(float(x) for x in k.split(':')) for k in a.key])
        msg = 'time remapping %s on clip %s' % (' '.join(a.key), a.clip)
    elif a.op == 'remove-keys':
        c = find_comp(text, a.clip, a.fx)
        text, n = remove_keys(text, find_param(text, c, a.param), at=float(a.at) if a.at is not None else None,
                              start=float(a.start) if a.start is not None else None, end=float(a.end) if a.end is not None else None)
        msg = 'removed %d keys of %s %s on clip %s' % (n, a.fx, a.param, a.clip)
    elif a.op == 'remove-all-effects':
        text, n = remove_all_comps(text, a.clip)
        msg = 'removed %d effects from clip %s' % (n, a.clip)
    elif a.op == 'copy-effect':
        text, new = copy_effect(text, a.src, a.clip, a.fx)
        msg = 'copied %s from clip %s to clip %s (component %s)' % (a.fx, a.src, a.clip, new)
    elif a.op == 'copy-values':
        text, n = copy_values(text, a.src, a.clip, a.fx)
        msg = 'copied %d parameter values of %s from clip %s to clip %s' % (n, a.fx, a.src, a.clip)
    elif a.op == 'remove-transition':
        text = remove_transition(text, a.track)
        msg = 'removed transition object %s' % a.track
    elif a.op == 'remove-effect':
        c = find_comp(text, a.clip, a.fx)
        text = remove_comp(text, a.clip, c)
        msg = 'removed %s from clip %s' % (a.fx, a.clip)
    else:
        raise SystemExit('unknown operation ' + a.op)
    chk = check_refs(text)
    if chk['dangling_refs'] or chk['hashes_without_carrier']:
        raise SystemExit('refusing to write: ' + str(chk))
    save(text, a.out)
    print(msg + ' -> ' + a.out)


if __name__ == '__main__':
    cli(sys.argv[1:])
