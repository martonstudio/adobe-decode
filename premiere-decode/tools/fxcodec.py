#!/usr/bin/env python3
"""fxcodec: read and write audio-effect parameters in a .prproj (decompressed XML text).

Rules (verified in Premiere 26.5.3, see ../AGENTS.md):
  * An effect's AudioFilterComponent carries an <OpaqueData BinaryHash="FRONT12-LEN4"> element.
    The hash is a content-addressed KEY into a store inside the file: ONE element per distinct
    hash carries the base64 data ("carrier"), every other use is an empty element
    <OpaqueData Encoding="base64" BinaryHash="same"/> ("reference"). All 378 references of the test
    project resolve to a carrier. A reference with no carrier = 'project damaged'.
  * Premiere reads parameter VALUES FROM THE BLOB. Editing only <CurrentValue> changes nothing.
  * XML-plist blobs ("<?xml ...<key>ParamList</key>..<float>..") hold the floats;
    ParamList[i] belongs to Param Index i+1 (Index 0 = Bypass, no float).
  * Premiere does not check the hash against the content on load: editing a carrier's data in place
    (same hash) is accepted, and changes every component that references that hash.
    Changing a hash string without moving it consistently everywhere = dangling refs = damaged.
  * mode 'instance' (default): the edited component gets a NEW key (random 12-byte front + 4-byte
    tail = decoded length + 12) and its own carrier element; the old data stays reachable for the
    other users. mode 'shared': edit the data under the existing key (all users change); the decoded
    length is kept constant by moving whitespace.
  * Binary blobs (DeEsser, Vocal Enhancer: bytes 04 20 'nafetS' / 12 20 'nafetS') are NOT writable here.
Values are Premiere's normalised numbers (what get_effect_properties returns). Unit conversion
(Hz/dB/ms) is only registered where it was checked; see UNITS.
"""
import gzip, re, base64, struct, math, sys, json, secrets, os

# ---- file io ------------------------------------------------------------------------------
def load(path):
    return gzip.open(path).read().decode('utf-8')

def save(text, path):
    # mtime=0, no filename in header (matches a Premiere-written file)
    open(path, 'wb').write(gzip.compress(text.encode('utf-8'), mtime=0))

def obj(text, oid):
    m = re.search(r'\n\t<(\w+) ObjectU?ID="%s"[^>]*>.*?\n\t</\1>' % re.escape(str(oid)), text, re.S)
    if not m:
        raise KeyError(oid)
    return m

def clip_components(text, clip_id):
    """[(index, component_id, kind_or_matchname)] of an AudioClipTrackItem."""
    item = obj(text, clip_id).group(0)
    chain = obj(text, re.search(r'<Components ObjectRef="(\d+)"', item).group(1)).group(0)
    out = []
    for idx, r in re.findall(r'<Component Index="(\d+)" ObjectRef="(\d+)"', chain):
        b = obj(text, r).group(0)
        mn = re.search(r'<(?:FilterMatchName|MatchName)>([^<]*)', b)
        out.append((int(idx), r, mn.group(1) if mn else None))
    return out

# ---- blob store ---------------------------------------------------------------------------
_ODX = re.compile(r'<OpaqueData Encoding="base64" BinaryHash="([^"]+)"(?:/>|>([^<]*)</OpaqueData>)')

def blob_store(text):
    """{hash: raw bytes} of every carrier element."""
    st = {}
    for m in _ODX.finditer(text):
        if m.group(2) and m.group(2).strip():
            st[m.group(1)] = base64.b64decode(m.group(2))
    return st

def comp_hash(comp_xml):
    m = _ODX.search(comp_xml)
    return m.group(1) if m else None

def get_blob(comp_xml, store):
    h = comp_hash(comp_xml)
    return store[h] if h else None

def is_xml_blob(raw):
    return raw is not None and raw.startswith(b"<?xml")

_FLOAT = re.compile(r'<float>([^<]*)</float>')

def paramlist(raw):
    """ParamList floats (list of str) of an XML blob; the trailing Version float is excluded."""
    s = raw.decode()
    a = s[s.index('<key>ParamList</key>'):]
    a = a[:a.index('</array>')]
    return _FLOAT.findall(a)

def f32(x):
    return struct.unpack('<f', struct.pack('<f', float(x)))[0]

def fmt_f32(x):
    """Shortest decimal text that round-trips through float32."""
    v = f32(x)
    for p in range(1, 10):
        s = '%.*g' % (p, v)
        if f32(s) == v:
            return s
    return repr(v)

def _set_paramlist(raw, new, keep_len):
    """new: {list_index: float}. keep_len: keep the decoded length by moving whitespace."""
    s = raw.decode()
    a0 = s.index('<key>ParamList</key>')
    a1 = a0 + s[a0:].index('</array>')
    n = [-1]
    def rep(m):
        n[0] += 1
        return '<float>%s</float>' % fmt_f32(new[n[0]]) if n[0] in new else m.group(0)
    s2 = s[:a0] + _FLOAT.sub(rep, s[a0:a1]) + s[a1:]
    if keep_len:
        d = len(s2.encode()) - len(raw)
        if d > 0:
            k = [d]
            def rm(m):
                if k[0] > 0:
                    k[0] -= 1
                    return m.group(1)
                return m.group(0)
            s2 = re.sub(r'(</float>)\n(?=<float>)', rm, s2)
            if k[0] > 0:
                s2 = re.sub(r'(>)\n(?=<)', rm, s2, count=0) if False else re.sub(r'(>)\n(?=<)', rm, s2)
        elif d < 0:
            s2 = s2.rstrip('\n') + ' ' * (-d) + '\n'
        if len(s2.encode()) != len(raw):
            raise ValueError('cannot keep blob length')
    return s2.encode()

def bin_floats(raw):
    """Binary blob: 12-byte header (2 bytes type, 'nafetS', uint32 count), then float32 LE; float[i-1] = Param Index i.
    Values are RAW UNITS (dB, ms, Hz, ratio), not normalised."""
    n = (len(raw) - 12) // 4
    return list(struct.unpack('<%df' % n, raw[12:12 + 4 * n]))

def _set_binary(raw, new):
    b = bytearray(raw)
    for k, v in new.items():
        if 12 + 4 * k + 4 > len(b):
            raise IndexError('float %d beyond blob' % k)
        b[12 + 4 * k:16 + 4 * k] = struct.pack('<f', float(v))
    return bytes(b)

def new_hash(raw):
    f = secrets.token_bytes(12).hex()
    t = '%08x' % (len(raw) + 12)
    return '%s-%s-%s-%s-%s%s' % (f[:8], f[8:12], f[12:16], f[16:20], f[20:24], t)

def od_full(h, raw):
    return '<OpaqueData Encoding="base64" BinaryHash="%s">%s\n\t\t</OpaqueData>' % (h, base64.b64encode(raw).decode())

# ---- params -------------------------------------------------------------------------------
def comp_params(text, comp_xml):
    """[(Index, ObjectID, Name, CurrentValue-str-or-None)]"""
    out = []
    for i, r in re.findall(r'<Param Index="(\d+)" ObjectRef="(\d+)"', comp_xml):
        pb = obj(text, r).group(0)
        nm = re.search(r'<Name>([^<]*)', pb)
        cv = re.search(r'<CurrentValue>([^<]*)', pb)
        out.append((int(i), r, nm.group(1) if nm else '', cv.group(1) if cv else None))
    return out

def read_fx(text_or_path, clip_id):
    """{'Index:matchname': {'component', 'blob': xml|binary|None, 'params': {name: {index, blob, current}}}}"""
    text = load(text_or_path) if not text_or_path.lstrip().startswith('<') else text_or_path
    store = blob_store(text)
    res = {}
    for idx, cid, mn in clip_components(text, clip_id):
        cx = obj(text, cid).group(0)
        raw = get_blob(cx, store)
        factory = raw is not None and b'FactoryPreset' in raw and b'ParamList' not in raw   # blob without ParamList: effect keeps factory defaults
        pl = None if factory else paramlist(raw) if is_xml_blob(raw) else (bin_floats(raw) if raw and raw[2:8] == b'nafetS' else None)
        ps = {}
        for i, pid, nm, cv in comp_params(text, cx):
            d = {'index': i, 'param_object': pid, 'current': cv}
            if pl is not None and 1 <= i <= len(pl):
                d['blob'] = float(pl[i - 1])
            ps[nm or ('#%d' % i)] = d
        res['%d:%s' % (idx, mn)] = {'component': cid, 'blob': 'factory' if factory else 'xml' if (raw and is_xml_blob(raw)) else ('binary' if raw else None), 'params': ps}
    return res

# Linear unit ranges: norm = (raw - lo) / (hi - lo). Key = (first 8 chars of FilterMatchName, param name
# with a trailing band digit removed). VERIFIED = checked by writing raw units into the blob and reading
# the normalised value back in Premiere 26.5.3 (decode2/P3). INFERRED = fitted to one saved pair only.
UNITS = {
    ('ffbe710f', 'Threshold'):        (-80.0, 0.0, 'dB', 'VERIFIED'),
    ('ffbe710f', 'Center Frequency'): (500.0, 12000.0, 'Hz', 'VERIFIED'),
    ('ffbe710f', 'Bandwidth'):        (100.0, 7500.0, 'Hz', 'VERIFIED'),
    ('ffbe710f', 'Attack'):           (0.1, 500.0, 'ms', 'VERIFIED endpoints (norm 0 -> 0.1, 1 -> 500 in Premiere-saved blobs, decode4 P2_r1/r2); linear between: one older pair'),
    ('ffbe710f', 'Release'):          (10.0, 500.0, 'ms', 'VERIFIED endpoints (norm 0 -> 10, 1 -> 500; decode4 P2_r1/r2)'),
    ('3981e750', 'Output Gain'):      (-18.0, 18.0, 'dB', 'VERIFIED'),
    ('3981e750', 'Threshold'):        (-60.0, 0.0, 'dB', 'VERIFIED'),
    ('3981e750', 'Ratio'):            (1.0, 30.0, ':1', 'VERIFIED'),
    ('3981e750', 'Attack'):           (0.0, 500.0, 'ms', 'VERIFIED'),
    ('3981e750', 'Release'):          (0.0, 5000.0, 'ms', 'VERIFIED'),
    ('3981e750', 'Gain'):             (-18.0, 18.0, 'dB', 'VERIFIED'),
    ('3981e750', 'Cutoff'):           (20.0, 20000.0, 'Hz', 'VERIFIED'),
    ('c6762838', 'Amount'):           (0.0, 1.0, 'norm', 'VERIFIED'),
    ('c6762838', 'Make-Up Gain'):     (0.0, 20.0, 'dB', 'RENDER-VERIFIED at 0 and 0.5 (0 dB, +10.00 dB); 1.0 clipped in the test; blob holds the normalised value'),
}
BLOB_NORM = {('c6762838', 'Amount'), ('c6762838', 'Make-Up Gain')}   # binary blobs that hold the normalised value, not raw units

# Non-linear / offset maps: (norm_from_raw, raw_from_norm, unit, status). Key = (matchname prefix, param name with trailing band digit
# removed for 'EQ Band N ...' names). All RENDER-measured in Premiere 26.5.3 with white noise through AME (decode4/CAL1, CAL2).
import math
_PEQ = '8edcd326'
_F = (lambda hz: (hz - 20.0) / 23980.0, lambda v: 20.0 + 23980.0 * v)
_G = (lambda db: db / 96.0 + 0.5, lambda v: 96.0 * (v - 0.5))
UNITS_FN = {
    (_PEQ, 'Low Shelf Frequency'):  _F + ('Hz', 'RENDER-VERIFIED (shelf midpoint at f)'),
    (_PEQ, 'High Shelf Frequency'): _F + ('Hz', 'RENDER-VERIFIED'),
    (_PEQ, 'EQ Band Center Frequency'): _F + ('Hz', 'RENDER-VERIFIED (peak at 259.8/739/1459/2418/4816/9612/14408/19204 Hz for v=.01..0.8, +-6 Hz bin)'),
    (_PEQ, 'High-Pass Cutoff Frequency'): _F + ('Hz', 'RENDER-VERIFIED (-3 dB at 267/1225/4811 Hz for v=.01/.05/.2)'),
    (_PEQ, 'Low-Pass Cutoff Frequency'):  _F + ('Hz', 'RENDER-VERIFIED (-3 dB at 7213/14405/21604 for v=.3/.6/.9)'),
    (_PEQ, 'Low Shelf Gain'):  _G + ('dB', 'RENDER-VERIFIED (+-4.7 dB at v=.55/.45, +14.3 at .65, +28.6 at .8)'),
    (_PEQ, 'High Shelf Gain'): _G + ('dB', 'RENDER-VERIFIED'),
    (_PEQ, 'EQ Band Gain'):    _G + ('dB', 'RENDER, +-4 percent: 96 dB/unit measured at Q 5..20 (37.0 dB at v=.9 vs 38.4)'),
    (_PEQ, 'Gain'):            (lambda db: (db + 96.0) / 144.0, lambda v: 144.0 * v - 96.0, 'dB', 'RENDER-VERIFIED: 0 dB at 2/3, -38.5 at .4, -24.0 at .5, -9.6 at .6, +4.8 at .7 (above +18 the test clipped)'),
    (_PEQ, 'EQ Band Bandwidth'): (lambda hz: hz / 20000.0, lambda v: 20000.0 * v, 'Hz', 'READBACK-ONLY: Premiere derives Q = (centre Hz / (Bandwidth*20000)) / 5000 from it; the renderer ignores Bandwidth (CAL2)'),
    ('e0b23f05', 'Maximum Amplitude'): (lambda db: db / 100.0 + 1.0, lambda v: 100.0 * v - 100.0, 'dB', 'RENDER-VERIFIED: output peak -10/-20/-30/-40/-50 dB at v=.9/.8/.7/.6/.5'),
    ('e0b23f05', 'Input Boost'):       (lambda db: (db + 100.0) / 150.0, lambda v: 150.0 * v - 100.0, 'dB', 'RENDER-VERIFIED: -25.0/0/+5.0 dB at v=.5/.6667/.7'),
    ('Internal Highpass', 'Cutoff'): (lambda hz: math.sqrt(max(hz - 20.0, 0) / 23980.0), lambda v: 20.0 + 23980.0 * v * v, 'Hz', 'RENDER: this is the -6 dB point, +-5 percent for 0.047<=v<=0.4 (-3 dB point ~1.24x higher)'),
    ('Internal Lowpass', 'Cutoff'):  (lambda hz: math.sqrt(max(hz - 20.0, 0) / 23980.0), lambda v: 20.0 + 23980.0 * v * v, 'Hz', 'RENDER: -6 dB point, +-2 percent for 0.25<=v<=0.9 (-3 dB point ~0.80x of it)'),
    ('Internal Channel Volume', 'Left'):  (lambda db: 0.17782794 * 10 ** (db / 20.0), lambda v: 20 * math.log10(v / 0.17782794) if v > 0 else -240.0, 'dB', 'RENDER-VERIFIED: +8.98 dB at 0.5, +6.02 at 0.3557, -20.01 at 0.01778'),
    ('Internal Channel Volume', 'Right'): (lambda db: 0.17782794 * 10 ** (db / 20.0), lambda v: 20 * math.log10(v / 0.17782794) if v > 0 else -240.0, 'dB', 'same as Left (Right at 0.1778 rendered 0 dB)'),
    ('Internal Volume', 'Level'):        (lambda db: 0.17782794 * 10 ** (db / 20.0), lambda v: 20 * math.log10(v / 0.17782794) if v > 0 else -240.0, 'dB', 'same curve as Channel Volume; MCP displayValue agrees'),
    ('3792d46f', 'EQ Band'): (lambda db: db / 140.0 + 0.5, lambda v: 140.0 * (v - 0.5), 'dB', 'RENDER, +-5 percent: 7.0/16.8/27.9 dB at v=.55/.62/.70; clamped to +-(Range*~61 dB) (Range .1 -> 6.6 dB, .2911 -> 18.0, .5 -> 29.9)'),
}

# decode5 (RENDER-VERIFIED with a stepped 1 kHz sine and noise through AME): Dynamics Processing f76dad9c
_D100 = (lambda db: (db + 100.0) / 100.0, lambda v: 100.0 * v - 100.0)
UNITS_FN.update({
    ('f76dad9c', 'Input Gain'):   (lambda db: db / 192.0 + 0.5, lambda v: 192.0 * (v - 0.5), 'dB', 'RENDER: net gain -9.6/+9.6/+28.8 dB at v=.45/.55/.65 (identity curve)'),
    ('f76dad9c', 'Output Gain'):  (lambda db: db / 96.0 + 0.5, lambda v: 96.0 * (v - 0.5), 'dB', 'RENDER: -4.8/+4.8/+14.4 dB at v=.45/.55/.65'),
    ('f76dad9c', 'Make-Up Gain'): (lambda db: db / 100.0, lambda v: 100.0 * v, 'dB', 'RENDER: +10/+20/+30 dB at v=.1/.2/.3; the template default 0.45 = +45 dB'),
    ('f76dad9c', 'Location'):     _D100 + ('dB', 'RENDER: transfer-curve input axis, dB = 100 v - 100 (both axes -100..0 dB; level detector reads a sine ~1 dB high)'),
    ('f76dad9c', 'Value'):        _D100 + ('dB', 'RENDER: transfer-curve output axis, flat curve at v gives out = 100 v - 100 (+1.0 dB)'),
    ('f76dad9c', 'Number of X/Y Pairs'): (lambda n: n / 7.0, lambda v: 7.0 * v, 'pairs', 'READBACK/RENDER: pairs = 7 v (2/7, 3/7, 4/7 used)'),
})

def _fn_key(mn, name):
    mn = mn or ''
    nm = re.sub(r'^EQ Band \d ', 'EQ Band ', name) if re.match(r'EQ Band \d ', name) else name
    if re.match(r'^(Location|Value)\d$', name): nm = name[:-1]
    cands = [nm] + (['EQ Band'] if name.startswith('EQ Band') else [])
    for k in UNITS_FN:
        if mn.startswith(k[0]) and k[1] in cands:
            return k
    return None

def unit_range(mn, name):
    key = (mn[:8] if mn else '', re.sub(r' \d$', '', name))
    return UNITS.get(key)

def from_norm(mn, name, v):
    """Display value (Hz/dB/ms) of a normalised value."""
    k = _fn_key(mn, name)
    if k: return UNITS_FN[k][1](v)
    r = unit_range(mn, name)
    if r is None:
        raise KeyError('no unit range for %s / %s' % (mn, name))
    return r[0] + v * (r[1] - r[0])

def to_norm(mn, name, raw):
    k = _fn_key(mn, name)
    if k: return UNITS_FN[k][0](raw)
    r = unit_range(mn, name)
    if r is None:
        raise KeyError('no unit range for %s / %s' % (mn, name))
    return (raw - r[0]) / (r[1] - r[0])

def set_fx(text, component_id, name, value, units=False, mode='instance', write='both'):
    """Set one parameter of component `component_id` (ObjectID) to `value` (normalised unless
    units=True and a UNITS entry exists). Updates the blob (see module doc) and CurrentValue."""
    cm = obj(text, component_id)
    cx = cm.group(0)
    mn = re.search(r'<(?:FilterMatchName|MatchName)>([^<]*)', cx)
    mn = mn.group(1) if mn else None
    raw_units = None
    if units:
        raw_units = value
        value = to_norm(mn, name, value)   # normalised value (CurrentValue / XML blob float)
        if (mn[:8] if mn else '', name) in BLOB_NORM:
            raw_units = value              # this binary blob stores the normalised number
    hit = [p for p in comp_params(text, cx) if p[2] == name]
    if not hit:
        raise KeyError('param %r not in component' % name)
    i, pid, _, _ = hit[0]
    edits = []   # (start, end, replacement) on text
    od = _ODX.search(cx)
    if od and od.group(1) in blob_store(text) and b'FactoryPreset' in blob_store(text)[od.group(1)] and b'ParamList' not in blob_store(text)[od.group(1)]:
        if mn and mn.startswith('Internal'):
            # Premiere's own save after a parameter edit of Highpass/Lowpass has NO OpaqueData: a kept FactoryPreset
            # blob makes the render ignore CurrentValue (CAL1: cutoff 0.01..0.9 all rendered as the 0.25 default).
            edits.append((cm.start() + od.start(), cm.start() + od.end(), ''))
        od = None   # FactoryPreset blob holds no values: CurrentValue only
    if od and write in ('both', 'blob'):
        store = blob_store(text)
        h0 = od.group(1)
        raw = store[h0]
        if is_xml_blob(raw):
            raw2 = _set_paramlist(raw, {i - 1: value}, keep_len=(mode == 'shared'))
        elif raw[2:8] == b'nafetS' and raw[0] == 0x12:
            # Vocal Enhancer: u32 count-ish @12 (=1), u32 mode @16 = round(norm*2) (r1/r2: norm 1 -> 2, norm 0 -> 0)
            b = bytearray(raw); struct.pack_into('<I', b, 16, int(round(float(value) * 2))); raw2 = bytes(b)
        elif raw[2:8] == b'nafetS':
            raw2 = _set_binary(raw, {i - 1: (raw_units if raw_units is not None else value)})   # raw units; same length
        else:
            raise ValueError('unknown blob type %s' % raw[:8].hex())
        a = cm.start() + od.start(); b = cm.start() + od.end()
        if mode == 'shared' and is_xml_blob(raw) is False:
            raise ValueError("mode 'shared' for binary blobs is untested")
        if mode == 'shared':
            # rewrite the carrier of h0 in place, same hash
            for m in _ODX.finditer(text):
                if m.group(1) == h0 and m.group(2) and m.group(2).strip():
                    tr = m.group(2)[len(m.group(2).rstrip()):]
                    edits.append((m.start(), m.end(), '<OpaqueData Encoding="base64" BinaryHash="%s">%s%s</OpaqueData>' % (h0, base64.b64encode(raw2).decode(), tr)))
        else:
            h1 = new_hash(raw2)
            edits.append((a, b, od_full(h1, raw2)))
            # target was the only carrier of h0? hand the old data to another user of h0
            carriers = [m for m in _ODX.finditer(text) if m.group(1) == h0 and m.group(2) and m.group(2).strip()]
            users = [m for m in _ODX.finditer(text) if m.group(1) == h0 and not (cm.start() + od.start() == m.start())]
            if od.group(2) and od.group(2).strip() and users and len(carriers) == 1:
                u = users[0]
                edits.append((u.start(), u.end(), od_full(h0, raw)))
    pm = obj(text, pid)
    pb = pm.group(0)
    if od and write != 'cv' and not is_xml_blob(raw) and raw_units is None:
        # binary blob holds raw units; without units=True no normalised value is known: blob unchanged
        # semantics are 'value is raw units'; CurrentValue is left as is
        for a, b, r in sorted(edits, key=lambda e: -e[0]):
            text = text[:a] + r + text[b:]
        return text
    if write == 'blob':
        for a, b, r in sorted(edits, key=lambda e: -e[0]):
            text = text[:a] + r + text[b:]
        return text
    v = repr(float(f32(value)))
    pb2 = pb
    if '<CurrentValue>' in pb2:
        pb2 = re.sub(r'<CurrentValue>[^<]*', '<CurrentValue>' + v, pb2)
        pb2 = re.sub(r'(<StartKeyframe>[^,]+,)[^,]*', r'\g<1>' + v, pb2)
    if pb2 != pb:
        edits.append((pm.start(), pm.end(), pb2))
    for a, b, r in sorted(edits, key=lambda e: -e[0]):
        text = text[:a] + r + text[b:]
    return text

# =============================================================================================
# decode4: building (clone clip, add effect from a template project), CLI
# =============================================================================================
import uuid

TPS = 254016000000

def max_oid(text):
    return max(int(x) for x in re.findall(r'\n\t<\w+ ObjectID="(\d+)"', text))

def _append(text, xml):
    i = text.rindex('</PremiereData>')
    return text[:i] + xml + text[i:]

def _bump_nextid(text, n=1):
    m = re.search(r'<NextID>(\d+)</NextID>', text)
    v = int(m.group(1))
    return text[:m.start()] + '<NextID>%d</NextID>' % (v + n) + text[m.end():], v

def clone_clip(text, src_item, start_ticks, dur_ticks):
    """Clone an AudioClipTrackItem (no effects) onto the same track at start_ticks, length dur_ticks
    (source in = 0). Returns (text, new_item_id)."""
    nid = max_oid(text) + 1
    item = obj(text, src_item).group(0)
    chain_id = re.search(r'<Components ObjectRef="(\d+)"', item).group(1)
    sub_id = re.search(r'<SubClip ObjectRef="(\d+)"', item).group(1)
    sub = obj(text, sub_id).group(0)
    clip_id = re.search(r'<Clip ObjectRef="(\d+)"', sub).group(1)
    clip = obj(text, clip_id).group(0)
    sec_ids = re.findall(r'<SecondaryContentItem Index="\d+" ObjectRef="(\d+)"', clip)
    new = {}
    for o in [src_item, chain_id, sub_id, clip_id] + sec_ids:
        new[o] = str(nid); nid += 1
    def rid(x, o):
        x = re.sub(r'(ObjectID=")%s"' % o, r'\g<1>%s"' % new[o], x, count=1)
        return x
    # item
    it = item
    it = re.sub(r'ObjectID="%s"' % src_item, 'ObjectID="%s"' % new[src_item], it, count=1)
    it = it.replace('<Components ObjectRef="%s"/>' % chain_id, '<Components ObjectRef="%s"/>' % new[chain_id])
    it = it.replace('<SubClip ObjectRef="%s"/>' % sub_id, '<SubClip ObjectRef="%s"/>' % new[sub_id])
    it = re.sub(r'<ID>[0-9a-f-]{36}</ID>', '<ID>%s</ID>' % uuid.uuid4(), it)
    text, node = _bump_nextid(text)
    it = re.sub(r'(<Node Version="1">.*?)<ID>\d+</ID>', lambda m: m.group(1) + '<ID>%d</ID>' % node, it, count=1, flags=re.S)
    it = re.sub(r'\s*<Start>-?\d+</Start>', '', it)
    it = re.sub(r'<End>-?\d+</End>', (('<Start>%d</Start>\n\t\t\t\t' % start_ticks) if start_ticks else '') + '<End>%d</End>' % (start_ticks + dur_ticks), it)
    # chain: no components
    ch = obj(text, chain_id).group(0)
    ch = re.sub(r'ObjectID="%s"' % chain_id, 'ObjectID="%s"' % new[chain_id], ch, count=1)
    ch = re.sub(r'\s*<Component Index="\d+" ObjectRef="\d+"/>', '', ch)
    ch = re.sub(r'<Components Version="1">\s*</Components>', '<Components Version="1">\n\t\t\t</Components>', ch)
    sb = re.sub(r'ObjectID="%s"' % sub_id, 'ObjectID="%s"' % new[sub_id], sub, count=1).replace('<Clip ObjectRef="%s"/>' % clip_id, '<Clip ObjectRef="%s"/>' % new[clip_id])
    cl = re.sub(r'ObjectID="%s"' % clip_id, 'ObjectID="%s"' % new[clip_id], clip, count=1)
    cl = re.sub(r'<ClipID>[^<]*</ClipID>', '<ClipID>%s</ClipID>' % uuid.uuid4(), cl)
    cl = re.sub(r'<OutPoint>\d+</OutPoint>', '<OutPoint>%d</OutPoint>' % dur_ticks, cl)
    for s in sec_ids:
        cl = cl.replace('ObjectRef="%s"/>' % s, 'ObjectRef="%s"/>' % new[s])
    secs = []
    for s in sec_ids:
        sx = obj(text, s).group(0)
        secs.append(re.sub(r'ObjectID="%s"' % s, 'ObjectID="%s"' % new[s], sx, count=1))
    # track list
    tm = None
    for m in re.finditer(r'\n\t<AudioClipTrack ObjectU?ID="[^"]+".*?\n\t</AudioClipTrack>', text, re.S):
        if 'TrackItem Index="' in m.group(0) and 'ObjectRef="%s"' % src_item in m.group(0):
            tm = m; break
    if not tm:
        raise KeyError('track of %s' % src_item)
    tr = tm.group(0)
    n = len(re.findall(r'<TrackItem Index="\d+" ObjectRef="\d+"/>', tr.split('<ClipItems')[1].split('</ClipItems>')[0]))
    last = list(re.finditer(r'\n(\t+)<TrackItem Index="\d+" ObjectRef="\d+"/>', tr.split('<TransitionItems')[0]))[-1]
    tr = tr[:last.end()] + '\n%s<TrackItem Index="%d" ObjectRef="%s"/>' % (last.group(1), n, new[src_item]) + tr[last.end():]
    text = text[:tm.start()] + tr + text[tm.end():]
    text = _append(text, '\n' + it + '\n' + ch + '\n' + sb + '\n' + cl + '\n' + '\n'.join(secs))
    return text, new[src_item]

def _template_component(ttext, comp_id):
    cx = obj(ttext, comp_id).group(0)
    params = [(i, r, obj(ttext, r).group(0)) for i, r in re.findall(r'<Param Index="(\d+)" ObjectRef="(\d+)"', cx)]
    return cx, params

def add_effect(text, item_id, ttext, tcomp_id, values=None, units=False, keep_hash=False, chain_id=None, front=False):
    """Append the effect `tcomp_id` of template project text `ttext` to the clip `item_id` of `text`.
    The new component gets new ObjectIDs, a free Component/ID in the chain and its OWN blob carrier
    under a fresh key (FactoryPreset blobs keep their content-exact key). Returns (text, component_id)."""
    if chain_id is None:   # clip straight from Premiere: default chain (no <Components Version="1">) -> explicit Volume + Channel Volume first
        _it = obj(text, item_id).group(0)
        _cr = re.search(r'<Components ObjectRef="(\d+)"', _it)
        if _cr and '<Components Version="1">' not in obj(text, _cr.group(1)).group(0):
            import c5_audio
            text, _ = c5_audio.materialize(text, item_id, ttext)
    cx, params = _template_component(ttext, tcomp_id)
    tstore = blob_store(ttext)
    nid = max_oid(text) + 1
    cid = str(nid); nid += 1
    remap = {tcomp_id: cid}
    for _, r, _ in params:
        remap[r] = str(nid); nid += 1
    # blobs
    store = blob_store(text)
    def fix_blob(tag, cx):
        m = re.search(r'<%s Encoding="base64" BinaryHash="([^"]+)"(?:/>|>[^<]*</%s>)' % (tag, tag), cx)
        if not m: return cx
        h = m.group(1)
        raw = tstore[h] if tag == 'OpaqueData' else base64.b64decode(re.search(r'<ChannelMapData Encoding="base64" BinaryHash="%s">([^<]+)<' % re.escape(h), ttext).group(1))
        if b'FactoryPreset' in raw and tag == 'OpaqueData':
            h2 = h
            if h in store:
                return cx[:m.start()] + '<OpaqueData Encoding="base64" BinaryHash="%s"/>' % h2 + cx[m.end():]
        else:
            h2 = h if keep_hash else new_hash(raw)
        full = '<%s Encoding="base64" BinaryHash="%s">%s\n\t\t</%s>' % (tag, h2, base64.b64encode(raw).decode(), tag)
        return cx[:m.start()] + full + cx[m.end():]
    cx2 = fix_blob('OpaqueData', cx)
    cx2 = fix_blob('ChannelMapData', cx2)
    cx2 = re.sub(r'ObjectID="%s"' % tcomp_id, 'ObjectID="%s"' % cid, cx2, count=1)
    cx2 = re.sub(r'(<Param Index="\d+" ObjectRef=")(\d+)"', lambda m: m.group(1) + remap[m.group(2)] + '"', cx2)
    # chain
    if chain_id is None:
        item = obj(text, item_id).group(0)
        chain_id = re.search(r'<Components ObjectRef="(\d+)"', item).group(1)
    cm = obj(text, chain_id); ch = cm.group(0)
    used = set()
    for _, r, _ in re.findall(r'(<Component Index="(\d+)" ObjectRef="(\d+)"/>)', ch) and [(0, x[2], 0) for x in re.findall(r'(<Component Index="(\d+)" ObjectRef="(\d+)"/>)', ch)]:
        c = obj(text, r).group(0)
        m = re.search(r'<ID>(\d+)</ID>', c)
        if m: used.add(int(m.group(1)))
    used |= {1, 2}
    newid = max(used) + 1
    cx2 = re.sub(r'(</Params>\s*)<ID>\d+</ID>', lambda m: m.group(1) + '<ID>%d</ID>' % newid, cx2, count=1)
    idx = [int(x) for x in re.findall(r'<Component Index="(\d+)"', ch)]
    nxt = (max(idx) + 1) if idx else 0
    if idx and front:   # track chains: effects first, then fader and meter
        refs = [r for _, r in re.findall(r'<Component Index="(\d+)" ObjectRef="(\d+)"/>', ch)]
        body = ''.join('\n\t\t\t\t<Component Index="%d" ObjectRef="%s"/>' % (i, r) for i, r in enumerate([cid] + refs))
        ch2 = re.sub(r'(<Components Version="1">)\s*(?:<Component Index="\d+" ObjectRef="\d+"/>\s*)*(</Components>)', lambda m: m.group(1) + body + '\n\t\t\t' + m.group(2), ch)
    elif idx:
        last = list(re.finditer(r'\n(\t+)<Component Index="\d+" ObjectRef="\d+"/>', ch))[-1]
        ch2 = ch[:last.end()] + '\n%s<Component Index="%d" ObjectRef="%s"/>' % (last.group(1), nxt, cid) + ch[last.end():]
    else:
        ch2 = re.sub(r'(<Components Version="1">)\s*(</Components>)', r'\1\n\t\t\t\t<Component Index="0" ObjectRef="%s"/>\n\t\t\t\2' % cid, ch)
    text = text[:cm.start()] + ch2 + text[cm.end():]
    pxml = []
    for _, r, px in params:
        px = re.sub(r'ObjectID="%s"' % r, 'ObjectID="%s"' % remap[r], px, count=1)
        pxml.append(px)
    text = _append(text, '\n' + cx2 + '\n' + '\n'.join(pxml))
    for k, v in (values or {}).items():
        text = set_fx(text, cid, k, v, units=units, mode='instance')
    return text, cid

def find_comp(text, item_id, match_prefix):
    for idx, c, mn in clip_components(text, item_id):
        if mn and mn.startswith(match_prefix):
            return c
    raise KeyError(match_prefix)


# ---- decode5: classic Dynamics 1eee85a7 (60-byte headerless blob, REAL units, section flag bytes) -------------
# layout (offsets): [0]=0x12; AutoGate: flag@4, thr@5, attack@9, release@13, hold@17; Compressor: flag@21, thr@22, ratio@26,
# attack@30, release@34, makeup@38; Expander: flag@42, thr@43, ratio@47; Limiter: flag@51, thr@52, release@56.
DYN_OFF = {'AutoGate Enabled': (4, 'B'), 'AutoGate Threshold': (5, 'f'), 'AutoGate Attack': (9, 'f'), 'AutoGate Release': (13, 'f'),
           'AutoGate Hold': (17, 'f'), 'Compressor Enabled': (21, 'B'), 'Compressor Threshold': (22, 'f'), 'Compressor Ratio': (26, 'f'),
           'Compressor Attack': (30, 'f'), 'Compressor Release': (34, 'f'), 'Compressor MakeUp Gain': (38, 'f'),
           'Expander Enabled': (42, 'B'), 'Expander Threshold': (43, 'f'), 'Expander Ratio': (47, 'f'),
           'Limiter Enabled': (51, 'B'), 'Limiter Threshold': (52, 'f'), 'Limiter Release': (56, 'f')}
# readback calibration decode5 (R4: raw written to blob, normalised read by Premiere): raw = lo + (hi-lo)*norm, all linear
_T = (-60.0, 0.0); _A = (0.1, 10.0); _R = (10.0, 500.0)
DYN_NORM = {'AutoGate Threshold': _T, 'AutoGate Attack': _A, 'AutoGate Release': (50.0, 500.0), 'AutoGate Hold': (0.1, 100.0),
            'Compressor Threshold': _T, 'Compressor Ratio': (1.0, 8.0), 'Compressor Attack': _A, 'Compressor Release': _R,
            'Compressor MakeUp Gain': (0.0, 24.0), 'Expander Threshold': _T, 'Expander Ratio': (1.0, 8.0),
            'Limiter Threshold': _T, 'Limiter Release': _R}

def set_dyn_raw(text, comp_id, values, norm=None):
    """Write RAW-unit values (dB/ms/ratio, flags 0/1) into the 1eee85a7 blob of component comp_id (new key, own carrier).
    norm: optional {name: normalised value} written to CurrentValue (Premiere readback)."""
    cm = obj(text, comp_id); cx = cm.group(0); od = _ODX.search(cx)
    norm = dict(norm or {})
    for k, v in values.items():
        if k in DYN_NORM and k not in norm: norm[k] = (v - DYN_NORM[k][0]) / (DYN_NORM[k][1] - DYN_NORM[k][0])
        if k.endswith('Enabled'): norm[k] = 1 if v else 0
    store = blob_store(text); h0 = od.group(1); raw = bytearray(store[h0])
    assert len(raw) == 60 and raw[0] == 0x12
    for k, v in values.items():
        o, kind = DYN_OFF[k]
        if kind == 'B': raw[o] = 1 if v else 0
        else: struct.pack_into('<f', raw, o, float(v))
    raw = bytes(raw); h1 = new_hash(raw)
    edits = [(cm.start() + od.start(), cm.start() + od.end(), od_full(h1, raw))]
    carriers = [m for m in _ODX.finditer(text) if m.group(1) == h0 and m.group(2) and m.group(2).strip()]
    users = [m for m in _ODX.finditer(text) if m.group(1) == h0 and cm.start() + od.start() != m.start()]
    if od.group(2) and od.group(2).strip() and users and len(carriers) == 1:
        edits.append((users[0].start(), users[0].end(), od_full(h0, store[h0])))
    for k, v in norm.items():
        hit = [p for p in comp_params(text, cx) if p[2] == k][0]
        pm = obj(text, hit[1]); pb = pm.group(0); vv = repr(float(f32(v)))
        pb2 = re.sub(r'<CurrentValue>[^<]*', '<CurrentValue>' + vv, pb); pb2 = re.sub(r'(<StartKeyframe>[^,]+,)[^,]*', r'\g<1>' + vv, pb2)
        edits.append((pm.start(), pm.end(), pb2))
    for a, b, r in sorted(edits, key=lambda e: -e[0]):
        text = text[:a] + r + text[b:]
    return text


# ---- decode5: clip Level (Internal Volume Stereo) and Level keyframes -------------------------------------------
LEVEL0 = 0.17782794   # Internal Volume Level 0 dB (1.0 = +15 dB)
def db_to_level(db): return LEVEL0 * 10 ** (db / 20.0)
def level_to_db(v): return 20 * math.log10(v / LEVEL0)

def format_keys(kfs):
    """kfs [(ticks, value)] sorted -> Keyframes text, linear segments, slopes = dv/dsec (Premiere's own pattern)."""
    out = ''
    for i, (t, v) in enumerate(kfs):
        sin = 0.0 if i == 0 else (v - kfs[i - 1][1]) / ((t - kfs[i - 1][0]) / TPS)
        sout = 0.0 if i == len(kfs) - 1 else (kfs[i + 1][1] - v) / ((kfs[i + 1][0] - t) / TPS)
        num = lambda x: '0' if x == 0 else repr(float(x))
        out += '%d,%s,0,0,%s,0.16666666666666666,%s,0.16666666666666666;' % (t, '%.12g' % float(v), num(sin), num(sout))
    return out

def _chain_of(text, item_id):
    item = obj(text, item_id).group(0)
    cid = re.search(r'<Components ObjectRef="(\d+)"', item).group(1)
    return obj(text, cid)

def _volume_comp(text, item_id):
    for idx, c, mn in clip_components(text, item_id):
        if mn and mn.startswith('Internal Volume'): return c
    return None

def set_clip_level(text, item_id, db=None, keys=None):
    """Set the clip Level of an AudioClipTrackItem by file. db = constant level in dB; keys = [(seconds_in_clip, dB)] -> Level keyframes
    (linear segments). Creates the Internal Volume Stereo component (Component ID 1, chain Index 0) if the clip has none."""
    if keys:
        kf = sorted((int(round(s * TPS)), db_to_level(d)) for s, d in keys); v0 = kf[0][1]
    else:
        kf = None; v0 = db_to_level(db)
    import c5_audio   # clip straight from Premiere (default chain, no <Components>): explicit Volume + Channel Volume first, else the new component is orphaned
    text, _ = c5_audio.materialize(text, item_id, load(c5_audio.DEFAULT_TEMPLATE))
    comp = _volume_comp(text, item_id)
    if comp is None:
        nid = max_oid(text) + 1; cid, mid, lid = str(nid), str(nid + 1), str(nid + 2)
        comp_xml = ('\t<AudioFilterComponent ObjectID="%s" ClassID="d77a90a0-6c9e-44bf-9b20-de8c21168fe1" Version="4">\n\t\t<AudioComponent Version="3">\n\t\t\t<Component Version="7">\n\t\t\t\t<Params Version="1">\n'
                    '\t\t\t\t\t<Param Index="0" ObjectRef="%s"/>\n\t\t\t\t\t<Param Index="1" ObjectRef="%s"/>\n\t\t\t\t</Params>\n\t\t\t\t<ID>1</ID>\n\t\t\t\t<Intrinsic>true</Intrinsic>\n\t\t\t</Component>\n'
                    '\t\t\t<AudioChannelLayout>[{"channellabel":100},{"channellabel":101}]</AudioChannelLayout>\n\t\t\t<AudioComponentType>0</AudioComponentType>\n\t\t\t<FrameRate>5292000</FrameRate>\n\t\t\t<ChannelType>1</ChannelType>\n\t\t</AudioComponent>\n'
                    '\t\t<FilterPreset>0</FilterPreset>\n\t\t<ChannelConfigData>{"in":[{"layout":[100,101],"name":"Stereo In","type":0}],"out":[{"layout":[100,101],"name":"Stereo Out","type":0}]}</ChannelConfigData>\n'
                    '\t\t<FilterMatchName>Internal Volume Stereo</FilterMatchName>\n\t\t<FilterIndex>-1</FilterIndex>\n\t</AudioFilterComponent>') % (cid, mid, lid)
        mute = ('\t<AudioComponentParam ObjectID="%s" ClassID="32657501-3aa4-445f-a49b-d09ecb9fa1ae" Version="10">\n\t\t<IsTimeVarying>false</IsTimeVarying>\n\t\t<Name>Mute</Name>\n\t\t<RangeLocked>false</RangeLocked>\n\t</AudioComponentParam>') % mid
        lvl = ('\t<AudioComponentParam ObjectID="%s" ClassID="a714635e-a628-4b27-9d59-77eba47dbc1a" Version="10">\n\t\t<StartKeyframe>-91445760000000000,0.17782794,0,0,0,0,0,0</StartKeyframe>\n'
               '\t\t<CurrentValue>0.17782794</CurrentValue>\n\t\t<Name>Level</Name>\n\t\t<UnitsString>dB</UnitsString>\n\t</AudioComponentParam>') % lid
        text = _append(text, '\n' + comp_xml + '\n' + mute + '\n' + lvl)
        cm = _chain_of(text, item_id); ch = cm.group(0)
        ch = re.sub(r'\s*<(DefaultVol|DefaultVolumeComponentID|DefaultChannelVolumeComponentID)>[^<]*</\1>', '', ch)   # explicit Volume: no synthesized default pair
        refs = re.findall(r'<Component Index="(\d+)" ObjectRef="(\d+)"/>', ch)
        body = ''.join('\n\t\t\t\t<Component Index="%d" ObjectRef="%s"/>' % (i, r) for i, (_, r) in enumerate([(0, cid)] + [(0, r) for _, r in refs]))
        ch2 = re.sub(r'(<Components Version="1">)\s*(?:<Component Index="\d+" ObjectRef="\d+"/>\s*)*(</Components>)', lambda m: m.group(1) + body + '\n\t\t\t' + m.group(2), ch)
        text = text[:cm.start()] + ch2 + text[cm.end():]
        comp = cid
    cx = obj(text, comp).group(0)
    lp = [p for p in comp_params(text, cx) if p[2] == 'Level'][0]
    pm = obj(text, lp[1]); pb = pm.group(0)
    v0s = '%.12g' % v0
    pb2 = re.sub(r'<StartKeyframe>[^<]*', '<StartKeyframe>-91445760000000000,%s,0,0,0,0,0,0' % v0s, pb)
    pb2 = re.sub(r'<CurrentValue>[^<]*', '<CurrentValue>' + repr(float(v0)), pb2)
    pb2 = re.sub(r'\s*<Keyframes>[^<]*</Keyframes>', '', pb2)
    if kf: pb2 = pb2.replace('<Name>Level</Name>', '<Keyframes>%s</Keyframes>\n\t\t<Name>Level</Name>' % format_keys(kf), 1)
    return text[:pm.start()] + pb2 + text[pm.end():]


# ---- decode5: track-level fader, track effects, track balance ---------------------------------------------------
def track_chain(text, track_index):
    """chain ObjectID of the AudioClipTrack with Index track_index (0 = A1)."""
    for m in re.finditer(r'\n\t<AudioClipTrack ObjectU?ID="[^"]+".*?\n\t</AudioClipTrack>', text, re.S):
        x = m.group(0)
        if isinstance(track_index, str):   # decode6: 'uid:<first chars of the track ObjectUID>' picks a track of ONE sequence; an int is the FIRST track with that Index in the file
            ok = re.match(r'\s*<AudioClipTrack ObjectUID="%s' % re.escape(track_index[4:]), x) is not None
        else:
            ok = re.search(r'</TrackItems>.*?<Index>%d</Index>' % track_index, x, re.S) or re.search(r'<Index>%d</Index>' % track_index, x)
        if ok:
            c = re.search(r'<AudioTrack[^>]*>\s*<ComponentOwner[^>]*>\s*<Components ObjectRef="(\d+)"', x)
            if c: return c.group(1)
    raise KeyError('track %s' % track_index)

def _chain_param(text, chain_id, comp_tag, pname):
    for r in re.findall(r'<Component Index="\d+" ObjectRef="(\d+)"/>', obj(text, chain_id).group(0)):
        cx = obj(text, r)
        if cx.group(0).lstrip().startswith('<' + comp_tag):
            for i, pid, nm, cv in comp_params(text, cx.group(0)):
                if nm == pname: return pid
    raise KeyError(pname)

def set_track_fader(text, track_index, db):
    """AudioFader 'Volume' of the track = linear amplitude (0 dB = 1.0, UpperBound 5.623 = +15 dB). Verified by render."""
    pid = _chain_param(text, track_chain(text, track_index), 'AudioFader', 'Volume')
    pm = obj(text, pid); pb = pm.group(0); v = 10 ** (db / 20.0)
    pb = re.sub(r'\s*<StartKeyframe>[^<]*</StartKeyframe>', '', pb); pb = re.sub(r'\s*<CurrentValue>[^<]*</CurrentValue>', '', pb)
    pb = pb.replace('<Name>Volume</Name>', '<StartKeyframe>-91445760000000000,%.12g,0,0,0,0,0,0</StartKeyframe>\n\t\t<CurrentValue>%r</CurrentValue>\n\t\t<Name>Volume</Name>' % (v, v), 1)
    return text[:pm.start()] + pb + text[pm.end():]

def add_track_effect(text, track_index, ttext, tcomp_id, values=None, units=False):
    """Add an effect (from a template project) to a TRACK chain, in front of fader and meter."""
    return add_effect(text, None, ttext, tcomp_id, values=values, units=units, chain_id=track_chain(text, track_index), front=True)


# ---- decode5: pick one channel of a multichannel recorder WAV for a timeline clip ------------------------------------
def set_source_channel(text, item_id, k):
    """Re-point the per-use AudioClip of AudioClipTrackItem item_id at channel k (0-based) of its master clip.
    Recorder WAV (N ch) = N mono AudioClips in the MasterClip, each with its own Source (AudioMediaSource) and Markers.
    Edits: per-use AudioClip Source + MarkerOwner/Markers + its SecondaryContent/Content + SecondaryIndex (omitted for 0);
    SubClip/OrigChGrp."""
    item = obj(text, item_id).group(0)
    sub_id = re.search(r'<SubClip ObjectRef="(\d+)"', item).group(1)
    sm = obj(text, sub_id); sx = sm.group(0)
    uid = re.search(r'<MasterClip ObjectURef="([^"]+)"', sx).group(1)
    mm = re.search(r'<MasterClip ObjectUID="%s".*?</MasterClip>' % re.escape(uid), text, re.S).group(0)
    mclip = {int(i): r for i, r in re.findall(r'<Clip Index="(\d+)" ObjectRef="(\d+)"/>', mm)}
    if k not in mclip: raise KeyError('master clip has no channel %d' % k)
    mx = obj(text, mclip[k]).group(0)
    src = re.search(r'<Source ObjectRef="(\d+)"', mx).group(1)
    mk = re.search(r'<MarkerOwner Version="1">\s*<Markers ObjectRef="(\d+)"', mx).group(1)
    clip_id = re.search(r'<Clip ObjectRef="(\d+)"', sx).group(1)
    um = obj(text, clip_id); ux = um.group(0)
    sec = re.search(r'<SecondaryContentItem Index="0" ObjectRef="(\d+)"', ux).group(1)
    ux2 = re.sub(r'(<MarkerOwner Version="1">\s*<Markers ObjectRef=")\d+', r'\g<1>' + mk, ux)
    ux2 = re.sub(r'(<Clip Version="\d+">.*?<Source ObjectRef=")\d+', r'\g<1>' + src, ux2, count=1, flags=re.S)
    ux2 = re.sub(r'\s*<SecondaryIndex>\d+</SecondaryIndex>', '', ux2)
    if k: ux2 = ux2.replace('</AudioChannelLayout>', '</AudioChannelLayout>\n\t\t<SecondaryIndex>%d</SecondaryIndex>' % k, 1)
    cm = obj(text, sec); cx = re.sub(r'(<Content ObjectRef=")\d+', r'\g<1>' + src, cm.group(0))
    sx2 = re.sub(r'<OrigChGrp>\d+</OrigChGrp>', '<OrigChGrp>%d</OrigChGrp>' % k, sx)
    edits = sorted([(um.start(), um.end(), ux2), (cm.start(), cm.end(), cx), (sm.start(), sm.end(), sx2)], key=lambda e: -e[0])
    for a, b, r in edits: text = text[:a] + r + text[b:]
    return text


# ---- decode5: strip all effects (and Essential Sound tags) from a clip -------------------------------------------------
_ES_PROP = re.compile(r'\s*<((?:ESP\.|MZ\.EssentialSound|MZ\.AudioCategorization)[^>]*)>[^<]*</\1>')
def strip_clip(text, item_id, drop_tags=True, keep_intrinsic=True):
    """Remove every non-intrinsic component (effects) from the clip chain, keeping Volume / Channel Volume (<Intrinsic>true), and
    optionally the Essential Sound tags (ESP.*, MZ.EssentialSound.*, MZ.AudioCategorization.*) on the item. Blob carriers of removed
    components are handed to another user of the same hash, so no OpaqueData reference dangles. Returns (text, n_removed)."""
    item = obj(text, item_id).group(0)
    cid = re.search(r'<Components ObjectRef="(\d+)"', item).group(1)
    ch = obj(text, cid).group(0)
    rem = []
    for r in re.findall(r'<Component Index="\d+" ObjectRef="(\d+)"/>', ch):
        cx = obj(text, r).group(0)
        # Enhance Speech 7f446972 is marked Intrinsic too: keep only the built-in Volume / Channel Volume (match name 'Internal ...')
        if keep_intrinsic and '<Intrinsic>true</Intrinsic>' in cx and not re.search(r'<FilterMatchName>(?!Internal)', cx): continue
        rem.append(r)
    # decode6: Essential Sound Enhance Speech keeps a pre-render stage on the item: PreRenderComponentChain (9d9d83e3 model component),
    # PreRenderMix (a ref to the Enhance Speech component in the main chain) and PreRenderSourceItem (AudioPreviewItem). All go.
    pre_drop = []
    pc = re.search(r'\s*<PreRenderComponentChain ObjectRef="(\d+)"/>', item)
    if pc:
        pre_drop.append(pc.group(1))
        rem += re.findall(r'<Component Index="\d+" ObjectRef="(\d+)"/>', obj(text, pc.group(1)).group(0))
        ps = re.search(r'\s*<PreRenderSourceItem ObjectRef="(\d+)"/>', item)
        if ps: pre_drop.append(ps.group(1))
        im = obj(text, item_id)
        x = re.sub(r'\s*<PreRender(?:ComponentChain|Mix|SourceItem) ObjectRef="\d+"/>', '', im.group(0))
        text = text[:im.start()] + x + text[im.end():]
    for r in rem:
        cx = obj(text, r)
        for tag in ('OpaqueData', 'ChannelMapData'):
            m = re.search(r'<%s Encoding="base64" BinaryHash="([^"]+)">([^<]*\S[^<]*)</%s>' % (tag, tag), cx.group(0))
            if not m: continue
            h = m.group(1)
            users = [u for u in re.finditer(r'<%s Encoding="base64" BinaryHash="%s"/>' % (tag, re.escape(h)), text)]
            users = [u for u in users if not (cx.start() <= u.start() < cx.end())]
            if users:   # hand the data over (users inside other removed components are fine to pick: they go away too, so prefer survivors)
                surv = [u for u in users if not any((obj(text, q).start() <= u.start() < obj(text, q).end()) for q in rem)]
                u = (surv or users)[0]
                full = '<%s Encoding="base64" BinaryHash="%s">%s\n\t\t</%s>' % (tag, h, m.group(2), tag)
                text = text[:u.start()] + full + text[u.end():]
    # remove components + their params, then renumber the chain
    for r in rem:
        cx = obj(text, r); pids = re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"', cx.group(0))
        for oid in [r] + pids:
            m = obj(text, oid); text = text[:m.start()] + text[m.end():]
    for oid in pre_drop:
        m = obj(text, oid); text = text[:m.start()] + text[m.end():]
    cm = obj(text, cid); ch = cm.group(0)
    keep = [r for r in re.findall(r'<Component Index="\d+" ObjectRef="(\d+)"/>', ch) if r not in rem]
    body = ''.join('\n\t\t\t\t<Component Index="%d" ObjectRef="%s"/>' % (i, r) for i, r in enumerate(keep))
    ch2 = re.sub(r'(<Components Version="1">)\s*(?:<Component Index="\d+" ObjectRef="\d+"/>\s*)*(</Components>)', lambda m: m.group(1) + body + '\n\t\t\t' + m.group(2), ch)
    text = text[:cm.start()] + ch2 + text[cm.end():]
    if drop_tags:
        im = obj(text, item_id); text = text[:im.start()] + _ES_PROP.sub('', im.group(0)) + text[im.end():]
    return text, len(rem)


def dense_keys(keys, step=0.05):
    """keys [(sec, dB)] -> extra keys every `step` s so each ramp is straight in dB (Premiere's own interpolation between two keys is NOT
    linear in dB or amplitude; with 50 ms spacing the deviation is below 0.1 dB)."""
    out = []
    for i, (s, d) in enumerate(keys):
        out.append((s, d))
        if i + 1 < len(keys) and keys[i + 1][1] != d:
            n = max(1, int(round((keys[i + 1][0] - s) / step)))
            for j in range(1, n): out.append((s + (keys[i + 1][0] - s) * j / n, d + (keys[i + 1][1] - d) * j / n))
    return out

def check_refs(text):
    """every ObjectRef resolves to an ObjectID, every ObjectURef to an ObjectUID, every OpaqueData/ChannelMapData hash has a carrier."""
    ids = set(re.findall(r'ObjectID="(\d+)"', text)); uids = set(re.findall(r'ObjectUID="([^"]+)"', text))
    bad = [r for r in re.findall(r'ObjectRef="(\d+)"', text) if r not in ids] + [r for r in re.findall(r'ObjectURef="([^"]+)"', text) if r not in uids]
    car = set(m.group(1) for m in re.finditer(r'<(?:OpaqueData|ChannelMapData) Encoding="base64" BinaryHash="([^"]+)">[^<]*\S', text))
    ref = set(re.findall(r'<(?:OpaqueData|ChannelMapData) Encoding="base64" BinaryHash="([^"]+)"', text))
    return {'dangling_refs': len(bad), 'hashes_without_carrier': len(ref - car)}


def set_track_balance(text, track_index, balance):
    """Track Balance (AudioTrack/Panner -> StereoToStereoPanProcessor 'Balance' param, 0..1, 0.5 centre)."""
    for m in re.finditer(r'\n\t<AudioClipTrack ObjectU?ID="[^"]+".*?\n\t</AudioClipTrack>', text, re.S):
        x = m.group(0)
        if track_chain(text, track_index) in re.findall(r'<Components ObjectRef="(\d+)"', x):
            pan = re.search(r'<Panner ObjectRef="(\d+)"', x).group(1)
            px = obj(text, pan).group(0)
            pid = [p for p in comp_params(text, px) if p[2] == 'Balance'][0][1]
            pm = obj(text, pid); pb = pm.group(0)
            pb = re.sub(r'<CurrentValue>[^<]*', '<CurrentValue>%r' % float(balance), pb)
            pb = re.sub(r'(<StartKeyframe>[^,]+,)[^,]*', r'\g<1>%r' % float(balance), pb)
            return text[:pm.start()] + pb + text[pm.end():]
    raise KeyError('track %s' % track_index)


# ---- decode6: Essential Sound Enhance Speech by file -------------------------------------------------------------
ES_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates', 'es_template.prproj')

def _comp_by_match(ttext, prefix):
    for m in re.finditer(r'\n\t<AudioFilterComponent ObjectID="(\d+)".*?\n\t</AudioFilterComponent>', ttext, re.S):
        mn = re.search(r'<FilterMatchName>([^<]*)', m.group(0))
        if mn and mn.group(1).startswith(prefix): return m.group(1)
    raise KeyError(prefix)

def add_enhance_speech(text, item_id, mix, ttext=None):
    """Enhance Speech (7f446972, one param 'Mix Amount' 0..1 = % / 100) on a clip. The Enhanced signal is made by a PRE-RENDER stage the clip must carry:
    PreRenderComponentChain (new chain holding the 9d9d83e3 model component), PreRenderMix (-> the Enhance Speech component) and
    PreRenderSourceItem (AudioPreviewItem = cache file path, Premiere/AME fills it). Output = (1-mix) * original + mix * enhanced (render-verified)."""
    import uuid
    ttext = ttext or load(ES_TEMPLATE)
    text, es = add_effect(text, item_id, ttext, _comp_by_match(ttext, '7f446972'))
    text = set_fx(text, es, 'Mix Amount', mix)
    item = obj(text, item_id).group(0)
    st = re.search(r'<Start>(\d+)', item); en = re.search(r'<End>(\d+)', item)
    s0 = int(st.group(1)) if st else 0; e0 = int(en.group(1))
    nid = max_oid(text) + 1
    chain = ('<AudioComponentChain ObjectID="%d" ClassID="3cb131d1-d3c0-47ae-a19a-bdf75ea11674" Version="4">\n\t\t<ComponentChain Version="3">\n\t\t\t<Components Version="1">\n\t\t\t</Components>\n\t\t</ComponentChain>\n'
             '\t\t<AudioChannelLayout>[{"channellabel":100},{"channellabel":101}]</AudioChannelLayout>\n\t\t<FrameRate>5760000</FrameRate>\n\t\t<ChannelType>1</ChannelType>\n\t</AudioComponentChain>') % nid
    prev = ('<AudioPreviewItem ObjectID="%d" ClassID="104414bf-0ec6-4a80-a37e-1d6b2baf6280" Version="3">\n\t\t<Start>%d</Start>\n\t\t<TrackID>0</TrackID>\n\t\t<PreviewID>%s</PreviewID>\n'
            '\t\t<FilePath>/tmp/fxcodec_enhance_%s.cfa</FilePath>\n\t\t<End>%d</End>\n\t</AudioPreviewItem>') % (nid + 1, s0, uuid.uuid4(), uuid.uuid4(), e0)
    text = _append(text, '\n\t' + chain + '\n\t' + prev)
    text, _ = add_effect(text, None, ttext, _comp_by_match(ttext, '9d9d83e3'), chain_id=str(nid))
    m = obj(text, item_id); x = m.group(0)
    x = x.replace('<PreRenderComponentChainHashVersion>1</PreRenderComponentChainHashVersion>',
                  '<PreRenderComponentChainHashVersion>1</PreRenderComponentChainHashVersion>\n\t\t<PreRenderComponentChain ObjectRef="%d"/>\n\t\t<PreRenderMix ObjectRef="%s"/>\n\t\t<PreRenderSourceItem ObjectRef="%d"/>' % (nid, es, nid + 1))
    return text[:m.start()] + x + text[m.end():], es


# ---- CLI ---------------------------------------------------------------------------------------
FX_NAMES = {'peq': '8edcd326', 'geq': '3792d46f', 'dynamics': '1eee85a7', 'dynproc': 'f76dad9c', 'limiter': 'e0b23f05',
            'highpass': 'Internal Highpass', 'lowpass': 'Internal Lowpass', 'channelvolume': 'Internal Channel Volume',
            'deesser': 'ffbe710f', 'multiband': '3981e750', 'denoise': 'c6762838', 'dereverb': 'aeb0b5ea', 'vocalenhancer': '82882adc',
            'volume': 'Internal Volume'}
DEFAULT_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'seeds', 'c5_fx_templates.prproj')

def _trk(v):
    return int(v) if v.isdigit() else v

def _prefix(name):
    return FX_NAMES.get(name.lower(), name)

def _fmt(x):
    return '%.6g' % x

def cli(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='fxcodec.py', description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('list', help='list effects and parameters of a clip')
    p.add_argument('inp'); p.add_argument('--clip', required=True)
    p.add_argument('--units', action='store_true', help='also print display units where known')
    p = sub.add_parser('set', help='set one parameter, write a NEW file')
    p.add_argument('inp'); p.add_argument('out'); p.add_argument('--clip', required=True, help='AudioClipTrackItem ObjectID')
    p.add_argument('--fx', required=True, help='name (%s) or FilterMatchName prefix' % ','.join(FX_NAMES))
    p.add_argument('--param', required=True); p.add_argument('--value', required=True, type=float)
    p.add_argument('--units', action='store_true', help='value is in Hz/dB/ms (see UNITS/UNITS_FN)')
    p.add_argument('--nth', type=int, default=0, help='n-th effect of that kind on the clip')
    p = sub.add_parser('add', help='add an effect from a template project to a clip, write a NEW file')
    p.add_argument('inp'); p.add_argument('out'); p.add_argument('--clip', required=True)
    p.add_argument('--fx', required=True); p.add_argument('--template', default=DEFAULT_TEMPLATE)
    p.add_argument('--set', action='append', default=[], metavar='PARAM=VALUE'); p.add_argument('--units', action='store_true')
    p = sub.add_parser('level', help='clip Level in dB (Internal Volume), new file'); p.add_argument('inp'); p.add_argument('out')
    p.add_argument('--clip', required=True); p.add_argument('--db', type=float, required=True)
    p = sub.add_parser('keys', help='clip Level keyframes, e.g. --key 1:0 --key 2:-20 --key 5:-20 --key 6:0 (seconds in clip : dB)')
    p.add_argument('inp'); p.add_argument('out'); p.add_argument('--clip', required=True)
    p.add_argument('--key', action='append', required=True, metavar='SEC:DB'); p.add_argument('--dense', type=float, default=0, metavar='STEP_S', help='add keys every STEP_S so ramps are straight in dB (0.05 suggested)')
    p = sub.add_parser('fader', help='track fader in dB'); p.add_argument('inp'); p.add_argument('out'); p.add_argument('--track', type=_trk, required=True, help='0 = A1'); p.add_argument('--db', type=float, required=True)
    p = sub.add_parser('track-fx', help='add an effect to a track chain (in front of the fader)'); p.add_argument('inp'); p.add_argument('out')
    p.add_argument('--track', type=_trk, required=True); p.add_argument('--fx', required=True); p.add_argument('--template', default=DEFAULT_TEMPLATE)
    p.add_argument('--set', action='append', default=[], metavar='PARAM=VALUE'); p.add_argument('--units', action='store_true')
    p = sub.add_parser('balance', help='TRACK balance: --pan -100 (left) .. 0 .. +100 (right), or --value 0..1 (0.5 centre)'); p.add_argument('inp'); p.add_argument('out')
    p.add_argument('--track', type=_trk, required=True); p.add_argument('--pan', type=float); p.add_argument('--value', type=float)
    p = sub.add_parser('enhance', help='Essential Sound Enhance Speech: --mix 0..1 (1 = 100 percent)'); p.add_argument('inp'); p.add_argument('out'); p.add_argument('--clip', required=True); p.add_argument('--mix', type=float, required=True)
    p = sub.add_parser('chanmap', help='pick source channel K (0-based) of a multichannel recorder WAV for a clip'); p.add_argument('inp'); p.add_argument('out')
    p.add_argument('--clip', required=True); p.add_argument('--channel', type=int, required=True)
    p = sub.add_parser('strip', help='remove all effects (and Essential Sound tags) from a clip; Volume stays'); p.add_argument('inp'); p.add_argument('out')
    p.add_argument('--clip', required=True); p.add_argument('--keep-tags', action='store_true')
    a = ap.parse_args(argv)
    if a.cmd != 'list' and os.path.abspath(a.inp) == os.path.abspath(a.out):
        sys.exit('OUT must be a new file')
    text = load(a.inp)
    if a.cmd == 'list':
        for k, v in read_fx(text, a.clip).items():
            print(k, 'component', v['component'], 'blob', v['blob'])
            mn = k.split(':', 1)[1]
            if v['blob'] == 'factory':
                print('   (FactoryPreset blob, no ParamList: effect has factory defaults)')
            for n, d in v['params'].items():
                cur = d.get('blob', d['current'])
                extra = ''
                if a.units and cur is not None and n:
                    try: extra = '   = %s' % _fmt(from_norm(mn, n, float(cur)))
                    except Exception: pass
                print('   %2d %-34s blob=%s current=%s%s' % (d['index'], n, d.get('blob'), d['current'], extra))
        return
    if a.cmd in ('level', 'keys', 'fader', 'track-fx', 'chanmap', 'strip', 'balance', 'enhance'):
        if a.cmd == 'level': text = set_clip_level(text, a.clip, db=a.db)
        elif a.cmd == 'keys':
            ks = [tuple(float(x) for x in k.split(':')) for k in a.key]
            text = set_clip_level(text, a.clip, keys=dense_keys(ks, a.dense) if a.dense else ks)
        elif a.cmd == 'fader': text = set_track_fader(text, a.track, a.db)
        elif a.cmd == 'chanmap': text = set_source_channel(text, a.clip, a.channel)
        elif a.cmd == 'enhance': text, _ = add_enhance_speech(text, a.clip, a.mix)
        elif a.cmd == 'balance':
            if (a.pan is None) == (a.value is None): sys.exit('give exactly one of --pan, --value')
            text = set_track_balance(text, a.track, a.value if a.value is not None else 0.5 + a.pan / 200.0)
        elif a.cmd == 'strip': text, n = strip_clip(text, a.clip, drop_tags=not a.keep_tags); print('removed', n, 'components')
        else:
            pre = _prefix(a.fx); tt = load(a.template); tc = None
            for m in re.finditer(r'\n\t<AudioFilterComponent ObjectID="(\d+)"', tt):
                mn = re.search(r'<FilterMatchName>([^<]*)', obj(tt, m.group(1)).group(0))
                if mn and mn.group(1).startswith(pre): tc = m.group(1); break
            if not tc: sys.exit('template has no %s' % a.fx)
            text, cid = add_track_effect(text, a.track, tt, tc)
            for kv in a.set:
                k, v = kv.rsplit('=', 1); text = set_fx(text, cid, k, float(v), units=a.units)
        chk = check_refs(text)
        if chk['dangling_refs'] or chk['hashes_without_carrier']: sys.exit('integrity check failed: %s' % chk)
        save(text, a.out); print(a.cmd, 'ok ->', a.out, chk); return
    pre = _prefix(a.fx)
    if a.cmd == 'set':
        comps = [c for _, c, mn in clip_components(text, a.clip) if mn and mn.startswith(pre)]
        if len(comps) <= a.nth: sys.exit('no %s on clip %s' % (a.fx, a.clip))
        if pre.startswith('1eee85a7'): text = set_dyn_raw(text, comps[a.nth], {a.param: a.value})   # classic Dynamics: raw units (dB, ms, ratio, 0/1 flags)
        else: text = set_fx(text, comps[a.nth], a.param, a.value, units=a.units)
        save(text, a.out); print('set', a.fx, a.param, a.value, '->', a.out)
    else:
        tt = load(a.template)
        tc = None
        for m in re.finditer(r'\n\t<AudioFilterComponent ObjectID="(\d+)"', tt):
            mn = re.search(r'<FilterMatchName>([^<]*)', obj(tt, m.group(1)).group(0))
            if mn and mn.group(1).startswith(pre): tc = m.group(1); break
        if not tc: sys.exit('template has no %s' % a.fx)
        text, cid = add_effect(text, a.clip, tt, tc)
        for kv in a.set:
            k, v = kv.rsplit('=', 1)
            text = set_dyn_raw(text, cid, {k: float(v)}) if pre.startswith('1eee85a7') else set_fx(text, cid, k, float(v), units=a.units)
        save(text, a.out); print('added', a.fx, 'component', cid, '->', a.out)

if __name__ == '__main__':
    cli(sys.argv[1:])
