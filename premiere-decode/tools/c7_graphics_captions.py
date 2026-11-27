#!/usr/bin/env python3
"""c7_graphics_captions: text graphics, shapes and caption clips in a .prproj, by file (Premiere closed).

    python3 c7_graphics_captions.py list      IN.prproj
    python3 c7_graphics_captions.py title     IN OUT --text T [--font F] [--size S] [--color RRGGBB] [--align left|center|right]
                                             [--x 0..1 --y 0..1] [--start SEC] [--dur SEC] [--track N] [--seq NAME] [--donor D.prproj]
    python3 c7_graphics_captions.py set-text  IN OUT --clip OID --text T [--font ..] [--size ..] [--color ..] [--align ..]
    python3 c7_graphics_captions.py shape     IN OUT --w PX --h PX [--fill RRGGBB|none] [--stroke RRGGBB] [--stroke-width PX]
                                             [--x --y --start --dur --track --seq --donor] [--full: keep the donor's text components and pin map]
    python3 c7_graphics_captions.py caption-clips IN OUT --srt F.srt [title options] [--track N]   one text graphic per cue
    python3 c7_graphics_captions.py white-luminance IN OUT --nits N        (see areas/c7_graphics_captions.md)
    python3 c7_graphics_captions.py retime-srt IN.srt OUT.srt --shift SEC   (a local file only; changes no project)

Python 3 standard library only. IN is never written; OUT must not exist. Every op prints one line.
The graphic objects are copied from a DONOR project that Premiere itself wrote (a project whose
timeline holds a graphic made by add_title, default: seeds/c7_t_alpha.prproj;
shapes: seeds/c7_t_cl2.prproj; captions: seeds/c7_cap1.prproj). The base project stays the one Premiere made.
See areas/c7_graphics_captions.md.
"""
import sys as _s; _s.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import argparse, base64, gzip, json, os, re, struct, sys, uuid, secrets

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = os.path.join(HERE, '..', 'seeds')
TICKS = 254016000000

# ---- file io (text level, bytes we do not touch stay as they are) -----------------------------
def load(p):
    return gzip.decompress(open(p, 'rb').read()).decode('utf-8')

def save(t, p):
    if os.path.exists(p):
        sys.exit('refuse: OUT exists: ' + p)
    open(p, 'wb').write(gzip.compress(t.encode('utf-8'), mtime=0))

_TOP = re.compile(r'\n\t<(\w+) (ObjectID|ObjectUID)="([^"]+)"([^>]*?)(/>|>)')

def objects(t):
    """{id: (class, start, end)} of every top-level object (one tab indent)."""
    out = {}
    for m in _TOP.finditer(t):
        if m.group(5) == '/>':
            end = m.end()
        else:
            close = '\n\t</%s>' % m.group(1)
            e = t.find(close, m.end())
            end = e + len(close)
        out[m.group(3)] = (m.group(1), m.start(), end)
    return out

def get(t, oid):
    c, s, e = objects(t)[oid]
    return t[s:e]

def max_oid(t):
    return max(int(i) for i in re.findall(r'\n\t<\w+ ObjectID="(\d+)"', t))

def check_refs(t, since=None):
    """unresolved refs among top-level objects; `since` = ObjectID above which objects are new (nested ProjectViewState
    scope has its own ids and is skipped by only looking at top-level object text)"""
    objs = objects(t)
    ids = set(objs)
    bad = []
    for oid, (c, s, e) in objs.items():
        if since is not None and oid.isdigit() and int(oid) <= since:
            continue
        for r in re.findall(r'ObjectU?Ref="([^"]+)"', t[s:e]):
            if r not in ids:
                bad.append((oid, r))
    return bad

def next_id(t):
    return int(re.search(r'<NextID>(\d+)</NextID>', t).group(1))

def set_next_id(t, n):
    return re.sub(r'<NextID>\d+</NextID>', '<NextID>%d</NextID>' % n, t, count=1)

def new_hash(raw_len):
    h = secrets.token_hex(12)
    return '%s-%s-%s-%s-%s%08x' % (h[:8], h[8:12], h[12:16], h[16:20], h[20:24], raw_len + 12)

def b64(raw):
    return base64.b64encode(raw).decode()

# ---- text blob: UTF-16LE JSON, u32 byteLength, u32 0 (Premiere reads it; verified by render) ---
def text_json(text, font='MyriadPro-Regular', size=100, color=0xFFFFFF, align=2, leading=0, tracking=0,
              stroke=None, stroke_width=1):
    def pv(v): return {"mParamValues": [[0, v]]}
    ss = {"mBaselineOption": pv(0), "mBaselineShift": pv(0), "mCapsOption": pv(0), "mFauxBold": pv(False),
          "mFauxItalic": pv(False), "mFillColor": pv(color), "mFillOverStroke": pv(True), "mFillVisible": pv(True),
          "mFontName": pv(font), "mFontSize": pv(size), "mKerning": pv(0), "mStrokeColor": pv(stroke if stroke is not None else 0xFFFFFF),
          "mStrokeVisible": pv(stroke is not None), "mStrokeWidth": pv(stroke_width), "mText": text,
          "mTracking": pv(tracking), "mTsumi": pv(0)}
    return {"mTextParam": {"mAlignment": align, "mDefaultRun": [], "mHeight": 0, "mHindiDigits": False, "mIndic": False,
                           "mIsVerticalText": False, "mLeading": leading, "mLigatures": False, "mRTL": False,
                           "mShadowAngle": 135, "mShadowBlur": 0, "mShadowColor": 0, "mShadowOffset": 10,
                           "mShadowOpacity": 100, "mShadowSize": 0, "mShadowVisible": False, "mStyleSheet": ss,
                           "mTabWidth": 400, "mWidth": 0}, "mVersion": 1}

def enc_json(j):
    body = json.dumps(j, separators=(',', ':')).encode('utf-16le')
    return struct.pack('<II', len(body), 0) + body

def dec_json(raw):
    n = struct.unpack_from('<I', raw, 0)[0]
    return json.loads(raw[8:8 + n].decode('utf-16le'))

ALIGN = {'left': 0, 'right': 1, 'center': 2}   # AE justification codes; verified: see areas file

# ---- clone a graphic from a donor ---------------------------------------------------------------
def closure(dt, root):
    objs = objects(dt)
    seen, stack = [], [root]
    while stack:
        i = stack.pop()
        if i in seen:
            continue
        seen.append(i)
        x = dt[objs[i][1]:objs[i][2]]
        for r in re.findall(r'ObjectU?Ref="([^"]+)"', x):
            stack.append(r)
    return seen

def find_graphic_item(dt, match):
    """ObjectID of the VideoClipTrackItem whose component chain holds a component with MatchName `match`."""
    objs = objects(dt)
    for oid, (c, s, e) in objs.items():
        if c != 'VideoClipTrackItem':
            continue
        if any('<MatchName>%s</MatchName>' % match in dt[objs[o][1]:objs[o][2]] for o in closure(dt, oid)):
            return oid
    sys.exit('donor has no graphic with ' + match)

def clone_set(t, dt, roots):
    """copy the object closure of `roots` (donor ids) from donor text dt into t, remapped. Returns (t, {old: new}).
    ObjectIDs/ObjectUIDs/ClipIDs are new; every BinaryHash is replaced by a new key (same old key -> same new key inside this
    copy, so carrier/reference pairs stay paired)."""
    objs = objects(dt)
    ids = []
    for r in roots:
        for i in closure(dt, r):
            if i not in ids:
                ids.append(i)
    base = max_oid(t)
    remap, n = {}, base
    for i in ids:
        if i.isdigit():
            n += 1; remap[i] = str(n)
        else:
            remap[i] = str(uuid.uuid4())
    hm = {}
    for i in ids:    # carriers first, so a reference met earlier still gets the right length in its key
        for h, d in re.findall(r'BinaryHash="([^"]+)" ?>([^<]+)<', dt[objs[i][1]:objs[i][2]]):
            if d.strip():
                hm[h] = new_hash(len(base64.b64decode(re.sub(r'\s+', '', d))))
    blocks = []
    for i in ids:
        x = dt[objs[i][1]:objs[i][2]]
        x = re.sub(r'(ObjectU?(?:ID|Ref)=")([^"]+)(")', lambda m: m.group(1) + remap.get(m.group(2), m.group(2)) + m.group(3), x)
        x = re.sub(r'<ClipID>[^<]*</ClipID>', lambda m: '<ClipID>%s</ClipID>' % uuid.uuid4(), x)
        def rehash(m):
            old = m.group(2)
            raw = base64.b64decode(re.sub(r'\s+', '', m.group(4) or ''))
            if old not in hm:
                hm[old] = new_hash(len(raw))
            return m.group(1) + hm[old] + m.group(3) + (m.group(4) or '')
        x = re.sub(r'(BinaryHash=")([^"]+)(" ?/?>?)([^<]*)', rehash, x)
        blocks.append(x)
    tail = t.rfind('</PremiereData>')
    out = t[:tail] + ''.join(blocks) + '\n' + t[tail:]
    return out, remap

def clone_graphic(t, dt, item, start, end, track_uid):
    """Copy the object closure of the donor item into t, remapped. Returns (text, new item id, {old: new})."""
    objs = objects(dt)
    ids = closure(dt, item)
    bad = [i for i in ids if objs[i][0] in ('Sequence', 'Project', 'VideoClipTrack', 'AudioClipTrack', 'RootProjectItem',
                                            'ClipProjectItem', 'VideoTrackGroup')]
    if bad:
        sys.exit('donor closure leaves the graphic: ' + str(bad))
    base = max_oid(t)
    remap, n = {}, base
    for i in ids:
        if i.isdigit():
            n += 1; remap[i] = str(n)
        else:
            remap[i] = str(uuid.uuid4())
    nid = next_id(t)
    # new key per carrier; the references to a carrier (empty elements with the same BinaryHash, e.g. the PremiereFilterPrivateData
    # of several components) must get the SAME new key, or Premiere stalls on open (dangling hash reference)
    hm = {}
    for i in ids:
        for h, d in re.findall(r'BinaryHash="([^"]+)" ?>([^<]+)<', dt[objs[i][1]:objs[i][2]]):
            if d.strip():
                hm[h] = new_hash(len(base64.b64decode(re.sub(r'\s+', '', d))))
    blocks = []
    for i in ids:
        x = dt[objs[i][1]:objs[i][2]]
        x = re.sub(r'(ObjectU?(?:ID|Ref)=")([^"]+)(")', lambda m: m.group(1) + remap.get(m.group(2), m.group(2)) + m.group(3), x)
        x = re.sub(r'<ClipID>[^<]*</ClipID>', lambda m: '<ClipID>%s</ClipID>' % uuid.uuid4(), x)
        x = re.sub(r'(BinaryHash=")([^"]+)(")', lambda m: m.group(1) + hm.get(m.group(2), m.group(2)) + m.group(3), x)
        blocks.append(x)
    new = remap[item]
    out = t
    # the graphic's own track item: node id, start, end
    for k, x in enumerate(blocks):
        if ids[k] == item:
            x = re.sub(r'(<TrackItem Version="4">.*?<ID>)\d+(</ID>)', lambda m: m.group(1) + str(nid) + m.group(2), x, count=1, flags=re.S)
            x = re.sub(r'<Start>\d+</Start>', '<Start>%d</Start>' % start, x) if start else re.sub(r'\s*<Start>\d+</Start>', '', x)
            x = re.sub(r'<End>\d+</End>', '<End>%d</End>' % end, x)
            blocks[k] = x
    out = set_next_id(out, nid + 1)
    # append objects before the closing root tag
    tail = out.rfind('</PremiereData>')
    out = out[:tail] + ''.join(blocks) + '\n' + out[tail:]
    # attach to the track
    objs2 = objects(out)
    c, s, e = objs2[track_uid]
    tx = out[s:e]
    if '<TrackItems Version="1">' in tx:
        cnt = len(re.findall(r'<TrackItem Index=', tx))
        tx = tx.replace('</TrackItems>', '\t<TrackItem Index="%d" ObjectRef="%s"/>\n\t\t\t\t</TrackItems>' % (cnt, new), 1)
    else:
        tx = re.sub(r'(<ClipItems Version="3">)', lambda m: m.group(1) + '\n\t\t\t\t<TrackItems Version="1">\n\t\t\t\t\t<TrackItem Index="0" ObjectRef="%s"/>\n\t\t\t\t</TrackItems>' % new, tx, count=1)
    out = out[:s] + tx + out[e:]
    return out, new, remap

def keep_components(dt, item, match_names):
    """copy of donor text in which the graphic's chain keeps the Opacity/Motion intrinsics and only the components
    whose MatchName is in match_names; dropped components, their params and the pin map are deleted"""
    objs = objects(dt)
    chain_id = re.search(r'<Components ObjectRef="(\d+)"', get(dt, item)).group(1)
    chain = get(dt, chain_id)
    comp_ids = re.findall(r'<Component Index="\d+" ObjectRef="(\d+)"', chain)
    keep, drop = [], []
    for c in comp_ids:
        mn = re.search(r'<MatchName>([^<]*)', get(dt, c)).group(1)
        (keep if mn in match_names or mn in ('AE.ADBE Opacity', 'AE.ADBE Motion') else drop).append(c)
    dead = set()
    for c in drop:
        dead.update(closure(dt, c))
    pin = re.search(r'<ComponentPinMap ObjectRef="(\d+)"/>', chain)
    if pin:
        dead.update(closure(dt, pin.group(1)))
    # never delete an object the kept components still use
    live = set()
    for c in keep:
        live.update(closure(dt, c))
    dead -= live
    newchain = re.sub(r'<ComponentPinMap ObjectRef="\d+"/>\s*', '', chain)
    newchain = re.sub(r'<Components Version="1">.*?</Components>', '<Components Version="1">' + ''.join(
        '\n\t\t\t\t<Component Index="%d" ObjectRef="%s"/>' % (i, c) for i, c in enumerate(keep)) + '\n\t\t\t</Components>', newchain, count=1, flags=re.S)
    out = dt.replace(chain, newchain, 1)
    for d in sorted(dead, key=lambda i: -objects(out)[i][1] if i in objects(out) else 0):
        o = objects(out)
        if d in o:
            out = out[:o[d][1]] + out[o[d][2]:]
    # a hash carrier may have lived in a dropped component while a kept one only references it: hand the data to the first
    # surviving reference, so no reference is left without carrier (Premiere stalls on open otherwise)
    car = {}
    for m in re.finditer(r'<(\w+) ([^>]*?)BinaryHash="([^"]+)"([^>]*)>([^<]+)</\1>', out):
        car[m.group(3)] = 1
    for m in re.finditer(r'<(\w+) ([^>]*?)BinaryHash="([^"]+)"([^>]*)>([^<]+)</\1>', dt):
        h = m.group(3)
        if h in car or not m.group(5).strip():
            continue
        ref = re.search(r'<%s ([^>]*?)BinaryHash="%s"([^>]*?)/>' % (m.group(1), re.escape(h)), out)
        if ref:
            out = out[:ref.start()] + '<%s %sBinaryHash="%s"%s>%s</%s>' % (m.group(1), ref.group(1), h, ref.group(2), m.group(5), m.group(1)) + out[ref.end():]
            car[h] = 1
    return out

# ---- sequences and tracks -------------------------------------------------------------------------
def video_tracks(t, seq_name=None):
    objs = objects(t)
    for oid, (c, s, e) in objs.items():
        if c != 'Sequence':
            continue
        x = t[s:e]
        nm = re.search(r'<Name>([^<]*)</Name>\s*(?:<PreviewFormatIdentifier|</Sequence)', x)
        if seq_name and (not nm or nm.group(1) != seq_name):
            continue
        g = re.search(r'<First>228cda18-3625-4d2d-951e-348879e4ed93</First>\s*<Second ObjectRef="(\d+)"', x)
        tg = get(t, g.group(1))
        return oid, g.group(1), re.findall(r'<Track Index="\d+" ObjectURef="([^"]+)"', tg)
    sys.exit('no such sequence')

def seq_frame(t, tg_id):
    m = re.search(r'<FrameRect>0,0,(\d+),(\d+)</FrameRect>', get(t, tg_id))
    return int(m.group(1)), int(m.group(2))

def donor_path(name):
    return os.path.join(SEEDS, 'c7_' + name)

# ---- operations -------------------------------------------------------------------------------------
def set_blob_param(x, param_name, raw):
    """Replace the base64 of the Arb param called `param_name` (first match) inside the object text x list; returns new text."""
    return x

def edit_text_component(t, comp_oid, **kw):
    """Rewrite the Source Text blob of a text component (an AE.ADBE Text VideoFilterComponent)."""
    comp = get(t, comp_oid)
    pref = [r for r in re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"', comp) if objects(t)[r][0] == 'ArbVideoComponentParam'][0]
    px = get(t, pref)
    m = re.search(r'(<StartKeyframeValue Encoding="base64" BinaryHash=")([^"]+)(">)([^<]*)(</StartKeyframeValue>)', px)
    raw = base64.b64decode(re.sub(r'\s+', '', m.group(4)))
    if raw[8:12] == bytes.fromhex('44332211'):
        j = None
    else:
        j = dec_json(raw)
    return pref, px, m, j

def op_title(a):
    t = load(a.IN)
    base_max = max_oid(t)
    dt = load(a.donor or donor_path('t_alpha.prproj'))
    item = find_graphic_item(dt, 'AE.ADBE Text')
    sid, tg, tracks = video_tracks(t, a.seq)
    track = tracks[a.track]
    fw, fh = seq_frame(t, tg)
    start = int(round(a.start * TICKS)); end = start + int(round(a.dur * TICKS))
    t, new, remap = clone_graphic(t, dt, item, start, end, track)
    comps = [r for r in closure(t, new) if objects(t)[r][0] == 'VideoFilterComponent' and '<MatchName>AE.ADBE Text</MatchName>' in get(t, r)]
    h = [t]
    if not a.noedit:   # --noedit: keep the donor template's text blob and style (then change the text with set-text)
        set_text(h, comps[0], a)
    t = h[0]
    t = fix_clip_range(t, new, a.dur)
    bad = check_refs(t, since=base_max)
    assert not bad, bad
    save(t, a.OUT)
    print('title: %r on video track %d of %s, %.3f-%.3f s, new item %s (%d objects)' % (a.text, a.track, a.seq or 'first sequence', a.start, a.start + a.dur, new, len(remap)))

def style_from_args(a):
    col = int(a.color, 16) if getattr(a, 'color', None) else 0xFFFFFF
    return dict(font=a.font or 'MyriadPro-Regular', size=a.size if a.size is not None else 100, color=col,
                align=ALIGN[a.align or 'center'], tracking=a.tracking or 0,
                stroke=int(a.stroke, 16) if getattr(a, 'stroke', None) else None,
                stroke_width=getattr(a, 'stroke_width', None) or 1)

def set_text(holder, comp_oid, a):
    t = holder[0]
    comp = get(t, comp_oid)
    objs = objects(t)
    pref = [r for r in re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"', comp) if objs[r][0] == 'ArbVideoComponentParam'][0]
    c, s, e = objs[pref]
    px = t[s:e]
    j = text_json(a.text.replace('\\n', '\r'), **style_from_args(a))
    raw = enc_json(j)
    px2 = re.sub(r'(<StartKeyframeValue Encoding="base64" BinaryHash=")[^"]+(">)[^<]*(</StartKeyframeValue>)',
                 lambda m: m.group(1) + new_hash(len(raw)) + m.group(2) + b64(raw) + m.group(3), px, count=1, flags=re.S)
    t = t[:s] + px2 + t[e:]
    # instance name = the text (what Premiere shows in the Effect Controls header)
    c, s, e = objects(t)[comp_oid]
    cx = re.sub(r'<InstanceName>[^<]*</InstanceName>', '<InstanceName>%s</InstanceName>' % xml_esc(a.text.split('\\n')[0]), t[s:e], count=1)
    t = t[:s] + cx + t[e:]
    # position: normalised 0..1 of the frame on the Text component "Position" param
    if a.x is not None or a.y is not None:
        objs = objects(t)
        comp = get(t, comp_oid)
        for r in re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"', comp):
            if objs[r][0] == 'PointComponentParam' and '<Name>Position</Name>' in get(t, r):
                c, s, e = objs[r]
                x0 = t[s:e]
                cur = re.search(r'<StartKeyframe>(-?\d+),([^:,]+):([^,]+),', x0)
                px_ = float(cur.group(2)); py_ = float(cur.group(3))
                nx = a.x if a.x is not None else px_; ny = a.y if a.y is not None else py_
                x0 = x0.replace(cur.group(0), '<StartKeyframe>%s,%r:%r,' % (cur.group(1), nx, ny), 1)
                x0 = re.sub(r'<CurrentValue>[^<]*</CurrentValue>', '<CurrentValue>%r:%r</CurrentValue>' % (nx, ny), x0)
                t = t[:s] + x0 + t[e:]
                break
    holder[0] = t

def xml_esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def fix_clip_range(t, item, dur):
    """per-use VideoClip Out = In + dur so the graphic is as long as its timeline item"""
    objs = objects(t)
    sub = re.search(r'<SubClip ObjectRef="(\d+)"', get(t, item)).group(1)
    vc = re.search(r'<Clip ObjectRef="(\d+)"', get(t, sub)).group(1)
    c, s, e = objs[vc]
    x = t[s:e]
    inp = int(re.search(r'<InPoint>(\d+)</InPoint>', x).group(1))
    x = re.sub(r'<OutPoint>\d+</OutPoint>', '<OutPoint>%d</OutPoint>' % (inp + int(round(dur * TICKS))), x, count=1)
    return t[:s] + x + t[e:]

SHAPE_PATH_HDR = struct.pack('<II', 2, 4)

def shape_path(w, h):
    """4-vertex closed rectangle. Layout read from a Premiere-made rectangle (724 x 200): u32 2, u32 4, then 4 vertices of 7
    float32 (0.0, then three identical x,y pairs), then one byte 1 (closed). Other shapes unverified."""
    f = []
    for (x, y) in [(0, 0), (w, 0), (w, h), (0, h)]:
        f += [0.0, x, y, x, y, x, y]
    return struct.pack('<II', 2, 4) + struct.pack('<28f', *f) + b'\x01'

# Premiere's own shape Appearance JSON (from the Classic Lower Third donor) carries mFillColorType and mGradientInfo as well;
# a file with only the plain keys stalled Premiere on open (r1). Keep every donor key and change only the style values.
_APPEARANCE_BASE = {"mStyle": {"mFillColor": 19161, "mFillColorType": 0, "mFillVisible": True, "mGradientInfo": {
    "mColorStops": [{"mColor": 19161, "mMidPoint": 0.43749123811721802, "mRampPoint": 0}, {"mColor": 18905, "mMidPoint": 0.5, "mRampPoint": 1}],
    "mEndX": 818, "mEndY": 77.5, "mHiliteAngle": 0, "mHiliteLength": 0,
    "mOpacityStops": [{"mMidPoint": 0.82535988092422485, "mOpacity": 0.60000002384185791, "mRampPoint": 0}, {"mMidPoint": 0.5, "mOpacity": 0, "mRampPoint": 1}],
    "mStartX": 535, "mStartY": -14.5}, "mShadowAngle": 135, "mShadowBlur": 40, "mShadowColor": 4144959, "mShadowOffset": 7,
    "mShadowOpacity": 75, "mShadowSize": 0, "mShadowVisible": False, "mStrokeColor": 16777215, "mStrokeVisible": False,
    "mStrokeWidth": 1}, "mVersion": 1}

def appearance_json(fill, stroke, stroke_width):
    import copy
    j = copy.deepcopy(_APPEARANCE_BASE); st = j["mStyle"]
    st["mFillColor"] = fill if fill is not None else 0
    st["mFillVisible"] = fill is not None
    for cs in st["mGradientInfo"]["mColorStops"]:
        cs["mColor"] = st["mFillColor"]
    st["mStrokeColor"] = stroke if stroke is not None else 0xFFFFFF
    st["mStrokeVisible"] = stroke is not None
    st["mStrokeWidth"] = stroke_width
    return j

def set_arb(t, comp_oid, pname, raw):
    objs = objects(t)
    for r in re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"', get(t, comp_oid)):
        if objs[r][0] == 'ArbVideoComponentParam' and '<Name>%s</Name>' % pname in get(t, r):
            c, s, e = objs[r]
            px = re.sub(r'(<StartKeyframeValue Encoding="base64" BinaryHash=")[^"]+(">)[^<]*(</StartKeyframeValue>)',
                        lambda m: m.group(1) + new_hash(len(raw)) + m.group(2) + b64(raw) + m.group(3), t[s:e], count=1, flags=re.S)
            return t[:s] + px + t[e:]
    sys.exit('no Arb param ' + pname)

def set_point(t, comp_oid, pname, x, y):
    objs = objects(t)
    for r in re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"', get(t, comp_oid)):
        if objs[r][0] == 'PointComponentParam' and '<Name>%s</Name>' % pname in get(t, r):
            c, s, e = objs[r]
            x0 = t[s:e]
            cur = re.search(r'<StartKeyframe>(-?\d+),([^:,]+):([^,]+),', x0)
            x0 = x0.replace(cur.group(0), '<StartKeyframe>%s,%r:%r,' % (cur.group(1), float(x), float(y)), 1)
            x0 = re.sub(r'<CurrentValue>[^<]*</CurrentValue>', '<CurrentValue>%r:%r</CurrentValue>' % (float(x), float(y)), x0)
            return t[:s] + x0 + t[e:]
    sys.exit('no Point param ' + pname)

def op_shape(a):
    t = load(a.IN)
    base_max = max_oid(t)
    dt = load(a.donor or donor_path('t_cl2.prproj'))
    item = find_graphic_item(dt, 'AE.ADBE Shape')
    if not a.full:
        dt = keep_components(dt, item, ('AE.ADBE Shape',))
    sid, tg, tracks = video_tracks(t, a.seq)
    start = int(round(a.start * TICKS)); end = start + int(round(a.dur * TICKS))
    t, new, remap = clone_graphic(t, dt, item, start, end, tracks[a.track])
    # the donor's MogrtIdentifier names the stock template it came from (Classic Lower Third, Adobe-font based); a project that
    # references it stalls Premiere on open. Point it at the identifier of a plain add_title graphic instead.
    tid = re.search(r'<BE\.RushInspectorPanel\.MogrtIdentifier>([^<]*)<', load(donor_path('t_alpha.prproj'))).group(1)
    c, s0, e0 = objects(t)[new]
    t = t[:s0] + re.sub(r'(<BE\.(?:RushInspectorPanel\.MogrtIdentifier|Mogrt\.LicenseID)>)[^<]*(<)', lambda m: m.group(1) + tid + m.group(2), t[s0:e0]) + t[e0:]
    c, s0, e0 = objects(t)[new]
    t = t[:s0] + re.sub(r'\n\t\t<(?:IntroDuration|OutroDuration)>\d+</(?:IntroDuration|OutroDuration)>', '', t[s0:e0]) + t[e0:]
    comp = [r for r in closure(t, new) if objects(t)[r][0] == 'VideoFilterComponent' and '<MatchName>AE.ADBE Shape</MatchName>' in get(t, r)][0]
    # the donor template animates Position, Opacity (fade) and Horizontal Scale with <Keyframes>; the keyframes override the static
    # StartKeyframe/CurrentValue, so a written position would be ignored. Make every param static (the donor's start values stay).
    for r in closure(t, new):
        if '<Keyframes>' in get(t, r):
            c, s1, e1 = objects(t)[r]
            x = re.sub(r'\s*<Keyframes>[^<]*</Keyframes>', '', t[s1:e1])
            x = x.replace('<IsTimeVarying>true</IsTimeVarying>', '<IsTimeVarying>false</IsTimeVarying>')
            t = t[:s1] + x + t[e1:]
    fill = None if a.fill in (None, 'none') else int(a.fill, 16)
    stroke = None if a.stroke in (None, 'none') else int(a.stroke, 16)
    if not a.noedit:
        t = set_arb(t, comp, 'Path', shape_path(a.w / 2.0, a.h / 2.0))  # donor Scale 200: frame px = 2 x path px
        t = set_arb(t, comp, 'Appearance', enc_json(appearance_json(fill, stroke, a.stroke_width)))
    if (a.x is not None or a.y is not None) and not a.noedit:
        t = set_point(t, comp, 'Position', a.x if a.x is not None else 0.0, a.y if a.y is not None else 0.0)
    t = fix_clip_range(t, new, a.dur)
    bad = check_refs(t, since=base_max)
    assert not bad, bad
    save(t, a.OUT)
    print('shape: rectangle %gx%g fill=%s stroke=%s on video track %d, %.3f-%.3f s, new item %s' % (a.w, a.h, a.fill, a.stroke, a.track, a.start, a.start + a.dur, new))

def parse_srt(path):
    txt = open(path, encoding='utf-8-sig').read().replace('\r\n', '\n')
    cues = []
    for blk in re.split(r'\n\s*\n', txt.strip()):
        ls = blk.split('\n')
        k = 1 if re.match(r'^\d+$', ls[0].strip()) else 0
        m = re.match(r'(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)', ls[k])
        g = [int(x) for x in m.groups()]
        cues.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0, '\n'.join(ls[k + 1:])))
    return cues

def fmt_srt(cues):
    def f(x):
        ms = int(round(x * 1000)); return '%02d:%02d:%02d,%03d' % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)
    return ''.join('%d\n%s --> %s\n%s\n\n' % (i + 1, f(s), f(e), tx) for i, (s, e, tx) in enumerate(cues))

def op_retime_srt(a):
    cues = parse_srt(a.IN)
    out = [(max(0.0, s + a.shift), max(0.0, e + a.shift), tx) for s, e, tx in cues]
    if os.path.exists(a.OUT):
        sys.exit('refuse: OUT exists')
    open(a.OUT, 'w', encoding='utf-8').write(fmt_srt(out))
    print('retime-srt: %d cues shifted by %+g s (a local file; no project changed)' % (len(out), a.shift))

def op_caption_clips(a):
    t = load(a.IN)
    base_max = max_oid(t)
    dt = load(a.donor or donor_path('t_alpha.prproj'))
    item = find_graphic_item(dt, 'AE.ADBE Text')
    sid, tg, tracks = video_tracks(t, a.seq)
    cues = parse_srt(a.srt)
    h = None
    for (cs, ce, tx) in cues:
        start = int(round(cs * TICKS)); end = int(round(ce * TICKS))
        t, new, remap = clone_graphic(t, dt, item, start, end, tracks[a.track])
        comp = [r for r in closure(t, new) if objects(t)[r][0] == 'VideoFilterComponent' and '<MatchName>AE.ADBE Text</MatchName>' in get(t, r)][0]
        b = argparse.Namespace(**vars(a)); b.text = tx.replace('\n', '\\n')
        hh = [t]; set_text(hh, comp, b); t = hh[0]
        t = fix_clip_range(t, new, ce - cs)
    bad = check_refs(t, since=base_max)
    assert not bad, bad
    save(t, a.OUT)
    print('caption-clips: %d text graphics from %s on video track %d' % (len(cues), os.path.basename(a.srt), a.track))

def remove_objects(t, ids):
    for i in sorted(ids, key=lambda i: -objects(t)[i][1]):
        c, s_, e = objects(t)[i]
        t = t[:s_] + t[e:]
    return t

def op_white_luminance(a):
    t = load(a.IN)
    m = re.search(r'"graphicsWhiteLuminance":(\d+)', t)
    if not m:
        sys.exit('no graphicsWhiteLuminance in ProjectSettings/ColorManagementSettings')
    t2 = t.replace(m.group(0), '"graphicsWhiteLuminance":%d' % a.nits, 1)
    save(t2, a.OUT)
    print('white-luminance: %s -> %d nits (ProjectSettings ColorManagementSettings)' % (m.group(1), a.nits))

def op_caption_track(a):
    import c7_fbtext as fb
    t = load(a.IN)
    base_max = max_oid(t)
    dt = load(a.donor or donor_path('cap1.prproj'))
    dobjs = objects(dt)
    pi = [o for o, (c, s_, e) in dobjs.items() if c == 'ClipProjectItem' and '<Name>caps.srt</Name>' in dt[s_:e]][0]
    track = [o for o, v in dobjs.items() if v[0] == 'CaptionDataClipTrack'][0]
    coll = [o for o, v in dobjs.items() if v[0] == 'CaptionCollection'][0]
    items = re.findall(r'<TrackItem Index="\d+" ObjectRef="(\d+)"', get(dt, track))
    item0 = items[0]
    caps = re.findall(r'<Second ObjectRef="(\d+)"/>', get(dt, coll))
    # donor cue 0 pieces
    cap0 = min(caps, key=lambda c: int(re.search(r'<TimeStart>(\d+)', get(dt, c)).group(1)))
    blk0 = re.search(r'<BlockVectorItem Index="0" ObjectRef="(\d+)"', get(dt, cap0)).group(1)
    blk0_x = get(dt, blk0)
    raw0 = base64.b64decode(re.sub(r'\s+', '', re.search(r'>([^<]+)</FormattedTextData>', blk0_x).group(1)))
    old_text = [tx for q, tx in fb.strings(raw0) if tx not in ('AnimationType', 'LucidaConsole')][0]
    cues = parse_srt(a.srt)
    vt0 = [o for o, v in objects(t).items() if v[0] == 'VideoTrackGroup'][0]
    fr = int(re.search(r'<FrameRate>(\d+)</FrameRate>', get(t, vt0)).group(1))
    # 1. remove donor cue objects (captions, their blocks, all items except item0's closure)
    keep_item = set(closure(dt, item0))
    kill = set()
    for c_ in caps:
        kill.update(closure(dt, c_))
    for it in items[1:]:
        kill.update(closure(dt, it))
    kill -= keep_item
    kill.discard(coll)
    kill = {k for k in kill if k in dobjs and dobjs[k][0] != 'DataStream'}
    dt2 = remove_objects(dt, kill)
    nid = max_oid(dt2)
    new_blocks, new_caps, cap_items = '', '', []
    texts = []
    for (cs, ce, tx) in cues:
        tx1 = tx.replace('\n', '\r') if False else tx
        raw = fb.set_text(raw0, old_text, tx1)
        h = new_hash(len(raw))
        nid += 1; bid = nid
        bx = re.sub(r'(<Block ObjectID=")\d+(")', lambda m: m.group(1) + str(bid) + m.group(2), blk0_x, count=1)
        bx = re.sub(r'BinaryHash="[^"]+">[^<]*<', 'BinaryHash="%s">%s<' % (h, b64(raw)), bx, count=1)
        nid += 1; cid = nid
        cx = re.sub(r'(<Caption ObjectID=")\d+(")', lambda m: m.group(1) + str(cid) + m.group(2), get(dt, cap0), count=1)
        cx = re.sub(r'(<BlockVectorItem Index="0" ObjectRef=")\d+(")', lambda m: m.group(1) + str(bid) + m.group(2), cx, count=1)
        cx = re.sub(r'<TimeStart>\d+', '<TimeStart>%d' % round(cs * TICKS), cx)
        cx = re.sub(r'<TimeEnd>\d+', '<TimeEnd>%d' % round(ce * TICKS), cx)
        new_blocks += bx; new_caps += cx
        cap_items.append((cid, h))
    tail = dt2.rfind('</PremiereData>')
    dt2 = dt2[:tail] + new_blocks + new_caps + dt2[tail:]
    # caption map (key = cue END time)
    cm = ''.join('\n\t\t\t<CaptionMapItem Version="1" Index="%d">\n\t\t\t\t<First>%d</First>\n\t\t\t\t<Second ObjectRef="%d"/>\n\t\t\t</CaptionMapItem>' % (k, round(ce * TICKS), cap_items[k][0]) for k, (cs, ce, tx) in enumerate(cues))
    cx = get(dt2, coll)
    cx2 = re.sub(r'(<CaptionMap Version="1">).*?(\n\t\t</CaptionMap>)', lambda m: m.group(1) + cm + m.group(2), cx, count=1, flags=re.S)
    dt2 = dt2.replace(cx, cx2, 1)
    # 2. one track item per cue: copy the item0 closure inside dt2
    item_ids = []
    blk_old = [i for i in closure(dt2, item0) if objects(dt2)[i][0] == 'Block'][0]
    for k, (cs, ce, tx) in enumerate(cues):
        dt2, rm = clone_set(dt2, dt2, [item0])
        ni = rm[item0]
        def fixup(dt2, ni=ni, rm=rm, k=k, cs=cs, ce=ce):
            c_, s_, e_ = objects(dt2)[ni]
            x = dt2[s_:e_]
            st = int(cs * TICKS) // fr * fr; en = int(ce * TICKS) // fr * fr
            x = re.sub(r'<Start>\d+</Start>', '<Start>%d</Start>' % st, x, count=1) if st else re.sub(r'\s*<Start>\d+</Start>', '', x, count=1)
            x = re.sub(r'<End>\d+</End>', '<End>%d</End>' % en, x, count=1)
            dt2 = dt2[:s_] + x + dt2[e_:]
            # the item's own TranscriptClip (the one with a Node): InPoint/OutPoint = 1 h + cue time
            for o in closure(dt2, ni):
                if objects(dt2)[o][0] == 'TranscriptClip' and '<InPoint>' in get(dt2, o):
                    c2, s2, e2 = objects(dt2)[o]
                    y = dt2[s2:e2]
                    y = re.sub(r'<InPoint>\d+', '<InPoint>%d' % (3600 * TICKS + round(cs * TICKS)), y)
                    y = re.sub(r'<OutPoint>\d+', '<OutPoint>%d' % (3600 * TICKS + round(ce * TICKS)), y)
                    dt2 = dt2[:s2] + y + dt2[e2:]
            # the item's Block is a reference to the caption block's key
            b_ = rm[blk_old]
            c3, s3, e3 = objects(dt2)[b_]
            z = re.sub(r'BinaryHash="[^"]+"', 'BinaryHash="%s"' % cap_items[k][1], dt2[s3:e3], count=1)
            return dt2[:s3] + z + dt2[e3:]
        dt2 = fixup(dt2)
        item_ids.append(ni)
    # remove the donor's template item0 closure now (copies exist), rebuild the track list
    dt2 = remove_objects(dt2, [i for i in closure(dt2, item0)])
    tx_ = get(dt2, track)
    tx2 = re.sub(r'(<TrackItems Version="1">).*?(</TrackItems>)', lambda m: m.group(1) + ''.join(
        '\n\t\t\t\t\t<TrackItem Index="%d" ObjectRef="%s"/>' % (k, i) for k, i in enumerate(item_ids)) + '\n\t\t\t\t' + m.group(2), tx_, count=1, flags=re.S)
    dt2 = dt2.replace(tx_, tx2, 1)
    # 3. copy into the project
    last_end = round(cues[-1][1] * TICKS)
    t, remap = clone_set(t, dt2, [pi, track])
    nid_t = next_id(t)
    c, s_, e = objects(t)[remap[pi]]
    x = t[s_:e]
    x = re.sub(r'<ID>\d+</ID>', '<ID>%d</ID>' % nid_t, x, count=1)
    x = re.sub(r'<Name>[^<]*</Name>', lambda mm: '<Name>%s</Name>' % xml_esc(os.path.basename(a.srt)), x, count=1)
    t = t[:s_] + x + t[e:]
    t = set_next_id(t, nid_t + 1)
    media = [r for r in remap.values() if r in objects(t) and objects(t)[r][0] == 'Media' and 'srt' in get(t, r).lower()]
    mp = a.media_path or os.path.abspath(a.srt)
    for m in media:
        c, s_, e = objects(t)[m]
        x = t[s_:e]
        x = re.sub(r'(<FilePath>)[^<]*', lambda mm: mm.group(1) + mp, x)
        x = re.sub(r'(<ActualMediaFilePath>)[^<]*', lambda mm: mm.group(1) + mp, x)
        x = re.sub(r'<RelativePath>[^<]*', lambda mm: '<RelativePath>.\\' + os.path.basename(a.srt), x)
        x = re.sub(r'<Title>[^<]*', lambda mm: '<Title>%s' % xml_esc(os.path.basename(a.srt)), x)
        x = re.sub(r'<FileKey>[^<]*', lambda mm: '<FileKey>%s' % uuid.uuid4(), x)
        t = t[:s_] + x + t[e:]
    # the data tracks of the first sequence: add the track
    sid, tg, vtr = video_tracks(t, a.seq)
    sx = get(t, sid)
    dg = re.search(r'<First>d8143ffe-eec4-4d2a-a909-d5f7bf094dc5</First>\s*<Second ObjectRef="(\d+)"', sx).group(1)
    c, s_, e = objects(t)[dg]
    x = t[s_:e]
    if '<Tracks Version="1">' in x:
        n = len(re.findall(r'<Track Index=', x))
        x = x.replace('</Tracks>', '\t<Track Index="%d" ObjectURef="%s"/>\n\t\t\t</Tracks>' % (n, remap[track]), 1)
    else:
        x = x.replace('<TrackGroup Version="1">', '<TrackGroup Version="1">\n\t\t\t<Tracks Version="1">\n\t\t\t\t<Track Index="0" ObjectURef="%s"/>\n\t\t\t</Tracks>' % remap[track], 1)
    m = re.search(r'<NextTrackID>(\d+)</NextTrackID>', x)
    x = x.replace(m.group(0), '<NextTrackID>%d</NextTrackID>' % (int(m.group(1)) + 1), 1)
    t = t[:s_] + x + t[e:]
    # the project item goes into the root bin
    root = [o for o, v in objects(t).items() if v[0] == 'RootProjectItem'][0]
    c, s_, e = objects(t)[root]
    x = t[s_:e]
    n = len(re.findall(r'<Item Index=', x))
    x = x.replace('</Items>', '\t<Item Index="%d" ObjectURef="%s"/>\n\t\t\t</Items>' % (n, remap[pi]), 1)
    t = t[:s_] + x + t[e:]
    # source length = end of last cue
    for o in remap.values():
        if o in objects(t):
            cl = objects(t)[o][0]
            c, s_, e = objects(t)[o]
            x = t[s_:e]
            y = x
            if cl == 'ClipLoggingInfo' and 'caps' in x or (cl == 'ClipLoggingInfo' and '<MediaOutPoint>' in x):
                y = re.sub(r'<MediaOutPoint>\d+', '<MediaOutPoint>%d' % last_end, x)
            if cl == 'DataMediaSource' and '<OriginalDuration>' in x and int(re.search(r'<OriginalDuration>(\d+)', x).group(1)) < 10 ** 14:
                y = re.sub(r'<OriginalDuration>\d+', '<OriginalDuration>%d' % last_end, x)
            if cl == 'DataStream':
                y = re.sub(r'<Duration>\d+', '<Duration>%d' % last_end, x)
            if y != x:
                t = t[:s_] + y + t[e:]
    bad = check_refs(t, since=base_max)
    assert not bad, bad
    save(t, a.OUT)
    print('caption-track: %d captions from %s on a new caption track (%d new objects)' % (len(cues), os.path.basename(a.srt), len(remap)))

def op_set_text(a):
    """change the text (and, for JSON blobs, font/size/colour/alignment) of an existing text graphic; --clip = ObjectID of its
    VideoClipTrackItem (default: the first text graphic). Works on both blob formats: JSON blobs are rewritten, FlatBuffers
    blobs (what Premiere writes after its own edit) get their string replaced and all offsets fixed (text only)."""
    import c7_fbtext as fb
    t = load(a.IN)
    bad0 = check_refs(t)
    objs = objects(t)
    items = [o for o, v in objs.items() if v[0] == 'VideoClipTrackItem' and any(
        '<MatchName>AE.ADBE Text</MatchName>' in get(t, c) for c in closure(t, o) if objs[c][0] == 'VideoFilterComponent')]
    item = a.clip or items[0]
    comp = [c for c in closure(t, item) if objs[c][0] == 'VideoFilterComponent' and '<MatchName>AE.ADBE Text</MatchName>' in get(t, c)][a.index]
    pref = [r for r in re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"', get(t, comp)) if objs[r][0] == 'ArbVideoComponentParam'][0]
    px = get(t, pref)
    m = re.search(r'(<StartKeyframeValue Encoding="base64" BinaryHash=")([^"]+)(">)([^<]*)(</StartKeyframeValue>)', px)
    raw = base64.b64decode(re.sub(r'\s+', '', m.group(4)))
    if raw[8:12] == bytes.fromhex('44332211'):
        old = [tx for q, tx in fb.strings(raw) if not re.match(r'^[A-Za-z]+-?[A-Za-z]*$', tx) or len(fb.strings(raw)) == 1][-1] if False else None
        cands = [tx for q, tx in fb.strings(raw)]
        old = cands[-1]           # the text is the last string of a Source Text blob (font name comes first)
        raw2 = fb.set_text(raw, old, a.text.replace('\\n', '\r'))
        kind = 'flatbuffer (text only: %r -> %r)' % (old, a.text)
    else:
        j = dec_json(raw)
        ss = j['mTextParam']['mStyleSheet']
        ss['mText'] = a.text.replace('\\n', '\r')
        if a.font: ss['mFontName']['mParamValues'] = [[0, a.font]]
        if a.size is not None: ss['mFontSize']['mParamValues'] = [[0, a.size]]
        if a.color: ss['mFillColor']['mParamValues'] = [[0, int(a.color, 16)]]
        if a.align: j['mTextParam']['mAlignment'] = ALIGN[a.align]
        raw2 = enc_json(j)
        kind = 'JSON'
    px2 = px[:m.start()] + m.group(1) + new_hash(len(raw2)) + m.group(3) + b64(raw2) + m.group(5) + px[m.end():]
    c, s_, e = objs[pref]
    t = t[:s_] + px2 + t[e:]
    c, s_, e = objects(t)[comp]
    cx = re.sub(r'<InstanceName>[^<]*</InstanceName>', lambda mm: '<InstanceName>%s</InstanceName>' % xml_esc(a.text.split('\\n')[0]), t[s_:e], count=1)
    t = t[:s_] + cx + t[e:]
    assert check_refs(t) == bad0, 'new unresolved references'
    save(t, a.OUT)
    print('set-text: item %s blob %s' % (item, kind))

def op_list(a):
    t = load(a.IN)
    objs = objects(t)
    for oid, (c, s, e) in objs.items():
        x = t[s:e]
        if c == 'VideoFilterComponent' and re.search(r'<MatchName>AE\.ADBE (Text|Shape)</MatchName>', x):
            mn = re.search(r'<MatchName>([^<]*)', x).group(1)
            print('component', oid, mn, re.search(r'<InstanceName>([^<]*)', x).group(1) if '<InstanceName>' in x else '')
            for r in re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"', x):
                if objs[r][0] == 'ArbVideoComponentParam':
                    px = get(t, r)
                    m = re.search(r'<StartKeyframeValue Encoding="base64" BinaryHash="[^"]+">([^<]*)<', px)
                    raw = base64.b64decode(re.sub(r'\s+', '', m.group(1)))
                    nm = re.search(r'<Name>([^<]*)', px).group(1)
                    kind = 'JSON' if raw[8:12] == b'{\x00"\x00' else ('flatbuffer' if raw[8:12] == bytes.fromhex('44332211') else 'binary')
                    extra = ''
                    if kind == 'JSON':
                        j = dec_json(raw)
                        if 'mTextParam' in j:
                            ss = j['mTextParam']['mStyleSheet']
                            extra = 'text=%r font=%s size=%s fill=%06x align=%s' % (ss['mText'], ss['mFontName']['mParamValues'][0][1], ss['mFontSize']['mParamValues'][0][1], ss['mFillColor']['mParamValues'][0][1], j['mTextParam']['mAlignment'])
                        else:
                            extra = json.dumps(j)[:150]
                    elif kind == 'flatbuffer':
                        strs = re.findall(rb'[\x20-\x7e]{3,}', raw[12:])
                        extra = 'strings=%s' % [s.decode() for s in strs][:4]
                    print('   ', nm, kind, len(raw), extra)
        if c == 'VideoClipTrackItem':
            st = re.search(r'<Start>(\d+)</Start>', x); en = re.search(r'<End>(\d+)</End>', x)
            print('video item', oid, (int(st.group(1)) if st else 0) / TICKS, int(en.group(1)) / TICKS)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('op')
    ap.add_argument('IN'); ap.add_argument('OUT', nargs='?')
    ap.add_argument('--text'); ap.add_argument('--font'); ap.add_argument('--size', type=float)
    ap.add_argument('--color'); ap.add_argument('--stroke'); ap.add_argument('--align', choices=list(ALIGN))
    ap.add_argument('--tracking', type=float)
    ap.add_argument('--x', type=float); ap.add_argument('--y', type=float)
    ap.add_argument('--start', type=float, default=0.0); ap.add_argument('--dur', type=float, default=3.0)
    ap.add_argument('--w', type=float); ap.add_argument('--h', type=float); ap.add_argument('--fill'); ap.add_argument('--stroke-width', type=float, default=1.0, dest='stroke_width')
    ap.add_argument('--full', action='store_true'); ap.add_argument('--noedit', action='store_true'); ap.add_argument('--clip'); ap.add_argument('--index', type=int, default=0)
    ap.add_argument('--srt'); ap.add_argument('--shift', type=float, default=0.0); ap.add_argument('--nits', type=int); ap.add_argument('--media-path', dest='media_path')
    ap.add_argument('--track', type=int, default=1); ap.add_argument('--seq'); ap.add_argument('--donor')
    a = ap.parse_args()
    {'list': op_list, 'title': op_title, 'shape': op_shape, 'caption-clips': op_caption_clips, 'retime-srt': op_retime_srt, 'white-luminance': op_white_luminance, 'set-text': op_set_text, 'caption-track': op_caption_track}[a.op](a)

if __name__ == '__main__':
    main()
