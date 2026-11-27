#!/usr/bin/env python3
"""Sequences and tracks of a .prproj, edited as text (every byte not touched stays as it is).

    python3 c2a_sequences_tracks.py <operation> IN.prproj OUT.prproj [options]
    python3 c2a_sequences_tracks.py list IN.prproj

OUT must not exist; IN is never written. Each operation prints one line. Every operation runs a
reference check (every ObjectRef / ObjectURef resolves) and refuses to write on a dangling one.
Select the sequence with --seq NAME (default: the first sequence in the file).

Operations (see areas/c2a_sequences_tracks.md for status of each):
    add-track        --kind video|audio [--count N] [--name TEXT]
    rename-track     --kind K --track I --name TEXT          (MZ.TrackName; I is 0-based within the kind)
    lock-track       --kind K --track I --value 0|1          (Track/IsLocked)
    mute-track       --kind audio --track I --value 0|1      (AudioFader "Mute" param)
    hide-track       --kind video --track I --value 0|1      (VideoClipTrack/IsMuted = eye off)
    target-track     --kind K --track I --value 0|1          (MZ.TrackTargeted)
    set-pixel-aspect --value N:D                              (VideoTrackGroup PixelAspectRatio; 40:33 = DV widescreen)
    set-in-out       [--in SEC] [--out SEC] | --clear        (Sequence MZ.InPoint / MZ.OutPoint, ticks)
    set-zero-point   --seconds S
    set-display      [--video CODE] [--audio CODE]
    rename-seq       --name TEXT
    dup-seq          --name TEXT [--in SEC] [--out SEC]      (clone of the sequence with new ids and GUIDs; --in/--out keep only that range, like create_subsequence)
    delete-seq
"""
import gzip, os, re, sys, uuid, secrets

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fxcodec as fx

TPS = 254016000000
VID_GRP = '228cda18-3625-4d2d-951e-348879e4ed93'
AUD_GRP = '80b8e3d5-6dca-4195-aefb-cb5f407ab009'
DAT_GRP = 'd8143ffe-eec4-4d2a-a909-d5f7bf094dc5'

TOP = re.compile(r'\n\t<(\w+) (ObjectID|ObjectUID)="([^"]+)"[^>]*?(?:/>|>.*?\n\t</\1>)', re.S)
REF = re.compile(r'Object(?:U)?Ref="([^"]+)"')


class Doc:
    def __init__(self, text):
        self.t = text

    # ---- object access
    def find(self, key):
        m = re.search(r'\n\t<(\w+) ObjectU?ID="%s"[^>]*?(?:/>|>.*?\n\t</\1>)' % re.escape(key), self.t, re.S)
        if not m:
            raise KeyError(key)
        return m

    def body(self, key):
        return self.find(key).group(0)

    def sub(self, key, fn):
        m = self.find(key)
        new = fn(m.group(0))
        self.t = self.t[:m.start()] + new + self.t[m.end():]

    def append(self, xml):
        self.t = fx._append(self.t, xml)

    def next_oid(self):
        return fx.max_oid(self.t) + 1

    # ---- sequences
    def sequences(self):
        return [(m.group(3), m) for m in TOP.finditer(self.t) if m.group(1) == 'Sequence']

    def seq(self, name=None):
        for k, m in self.sequences():
            nm = re.search(r'\n\t\t<Name>([^<]*)</Name>', m.group(0))
            if name is None or (nm and nm.group(1) == name) or k == name:
                return k
        raise SystemExit('sequence not found: %r' % name)

    def group(self, seq, kind):
        gid = {'video': VID_GRP, 'audio': AUD_GRP, 'data': DAT_GRP}[kind]
        m = re.search(r'<First>%s</First>\s*<Second ObjectRef="(\d+)"/>' % gid, self.body(seq))
        return m.group(1)

    def tracks(self, seq, kind):
        g = self.body(self.group(seq, kind))
        return [u for _, u in re.findall(r'<Track Index="(\d+)" ObjectURef="([^"]+)"/>', g)]


def set_prop(body, name, value):
    """set or insert a property in the first Track/Node/Properties (or Node/Properties) block of body"""
    pat = re.compile(r'<%s>[^<]*</%s>' % (re.escape(name), re.escape(name)))
    if pat.search(body):
        return pat.sub('<%s>%s</%s>' % (name, value, name), body, count=1)
    m = re.search(r'(\n(\t+)<Properties Version="1">)(.*?)(\n\t+</Properties>)', body, re.S)
    ind = m.group(2) + '\t'
    return body[:m.end(3)] + '\n%s<%s>%s</%s>' % (ind, name, value, name) + body[m.end(3):]


def del_prop(body, name):
    return re.sub(r'\n\t*<%s>[^<]*</%s>' % (re.escape(name), re.escape(name)), '', body, count=1)


# ---- generic clone of a reachable object set ---------------------------------------------------
def closure(doc, roots, stop_tags=()):
    idx = {m.group(3): m for m in TOP.finditer(doc.t)}
    seen, order, stack = set(), [], list(roots)
    while stack:
        k = stack.pop()
        if k in seen or k not in idx:
            continue
        if idx[k].group(1) in stop_tags and k not in roots:
            continue
        seen.add(k)
        order.append(k)
        stack += REF.findall(idx[k].group(0))
    return order, idx


def clone_objects(doc, roots, stop_tags=(), regen_guid_tags=(), extra_map=None):
    """clone every object reachable from roots (not crossing stop_tags). Returns (mapping old->new key, xml)."""
    order, idx = closure(doc, roots, stop_tags)
    nid = doc.next_oid()
    mp = dict(extra_map or {})
    for k in order:
        if idx[k].group(2) == 'ObjectID':
            mp[k] = str(nid); nid += 1
        else:
            mp[k] = str(uuid.uuid4())
    guids = {}
    out = []
    for k in order:
        b = idx[k].group(0)
        b = re.sub(r'(Object(?:U)?(?:ID|Ref))="([^"]+)"', lambda m: '%s="%s"' % (m.group(1), mp.get(m.group(2), m.group(2))), b)
        for tag in regen_guid_tags:
            b = re.sub(r'(<%s>)([0-9a-f-]{36})(</%s>)' % (tag, tag),
                       lambda m: m.group(1) + guids.setdefault(m.group(2), str(uuid.uuid4())) + m.group(3), b)
        out.append(b)
    return mp, ''.join(out)


# ---- operations ---------------------------------------------------------------------------------
def _templates():
    import json
    return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'c2a_sequences_tracks_templates.json')))


def op_add_track(doc, a):
    """video: clone of the last video track. audio: --type stereo|mono|51 (default stereo) built from templates
    that were cut from Premiere-made tracks (add_tracks audio_tracks / audio_mono_tracks / audio_51_tracks)."""
    seq = doc.seq(a.get('seq'))
    kind = a['kind']
    gk = doc.group(seq, kind)
    n_added = 0
    for _ in range(int(a.get('count', 1))):
        trk = doc.tracks(seq, kind)
        if not trk:
            raise SystemExit('no track of this kind in the sequence to take the id block from')
        g = doc.body(gk)
        nxt = int(re.search(r'<NextTrackID>(\d+)</NextTrackID>', g).group(1))
        idx = len(trk)
        if kind == 'video':
            t_uid = trk[-1]
            stops = ('VideoClipTrackItem', 'TransitionItem')
            mp, xml = clone_objects(doc, [t_uid], stop_tags=stops)
            new_uid = mp[t_uid]
            xml = re.sub(r'\n\t*<TrackItems Version="1">.*?</TrackItems>', '', xml, flags=re.S)
            xml = re.sub(r'<Index>\d+</Index>', '<Index>%d</Index>' % idx, xml)
            xml = re.sub(r'(<Track Version="4">.*?<Index>\d+</Index>\s*<ID>)\d+(</ID>)', lambda m: m.group(1) + str(nxt) + m.group(2), xml, count=1, flags=re.S)
            for pn in ('IsLocked', 'IsMuted', 'MZ.TrackName', 'CM.KeyframeMode', 'MZ.SourceTrackState', 'MZ.SourceTrackNumber'):
                xml = del_prop(xml, pn)
            xml = re.sub(r'(<MZ\.TrackTargeted>)\d(</MZ\.TrackTargeted>)', r'\g<1>0\g<2>', xml)
        else:
            tpl = _templates()[a.get('type', 'stereo')]
            nid = doc.next_oid()
            ids = {}
            for i, (tag, kk, b) in enumerate(tpl):
                if kk == 'ObjectID':
                    ids['{O%d}' % i] = str(nid); nid += 1
                else:
                    ids['{O%d}' % i] = str(uuid.uuid4())
            # panner id block of this sequence: same as its existing audio tracks
            pb = re.search(r'<NextPannerID>(\d+)</NextPannerID>', doc.body(trk[-1]))
            xs = []
            for tag, kk, b in tpl:
                for k_, v_ in ids.items():
                    b = b.replace(k_, v_)
                b = b.replace('{IDX}', str(idx)).replace('{TID}', str(nxt)).replace('{GUID}', str(uuid.uuid4()))
                if pb and tag == 'AudioClipTrack':
                    b = re.sub(r'<NextPannerID>\d+</NextPannerID>', '<NextPannerID>%s</NextPannerID>' % pb.group(1), b)
                if pb and 'PanProcessor' in tag:
                    b = re.sub(r'(<Component Version="7">.*?<ID>)\d+(</ID>)', lambda m: m.group(1) + str(int(pb.group(1)) + 1) + m.group(2), b, count=1, flags=re.S)
                xs.append(b)
            xml = ''.join(xs)
            new_uid = ids['{O0}']
        if a.get('name'):
            first = xml.split('\n\t</')[0]
            xml = set_prop(first, 'MZ.TrackName', a['name']) + xml[len(first):]
        doc.append(xml)
        doc.sub(gk, lambda b: b.replace('</Tracks>', '\t<Track Index="%d" ObjectURef="%s"/>\n\t\t\t</Tracks>' % (idx, new_uid), 1)
                .replace('<NextTrackID>%d</NextTrackID>' % nxt, '<NextTrackID>%d</NextTrackID>' % (nxt + 1)))
        if kind == 'audio':
            gb = doc.body(gk)
            mt = re.search(r'<MasterTrack ObjectRef="(\d+)"/>', gb).group(1)
            inl = re.search(r'<Inlet ObjectRef="(\d+)"/>', doc.body(mt)).group(1)
            doc.sub(inl, lambda b: b.replace('</Sources>', '\t<Source Index="%d" ObjectURef="%s"/>\n\t\t</Sources>' % (idx, new_uid), 1))
        n_added += 1
    if kind == 'audio':   # a sequence that is not 48 kHz carries FrameRate on every track, chain and fader
        tick = int(re.search(r'<TrackGroup Version="1">.*?<FrameRate>(\d+)</FrameRate>', doc.body(gk), re.S).group(1))
        if tick != 5292000:
            op_set_audio_rate(doc, {'seq': seq, 'rate': str(TPS // tick)})
    return 'added %d %s track(s) to sequence %s (now %d)' % (n_added, kind + (' ' + a.get('type', 'stereo') if kind == 'audio' else ''), seq[:8], len(doc.tracks(seq, kind)))


def _track(doc, a):
    seq = doc.seq(a.get('seq'))
    return doc.tracks(seq, a['kind'])[int(a['track'])]


def op_rename_track(doc, a):
    u = _track(doc, a)
    doc.sub(u, lambda b: set_prop(b, 'MZ.TrackName', a['name']))
    return 'renamed %s track %s to %r' % (a['kind'], a['track'], a['name'])


def op_target_track(doc, a):
    u = _track(doc, a)
    doc.sub(u, lambda b: set_prop(b, 'MZ.TrackTargeted', int(a['value'])))
    return 'MZ.TrackTargeted=%s on %s track %s' % (a['value'], a['kind'], a['track'])


def op_lock_track(doc, a):
    u = _track(doc, a)

    def f(b):
        b = re.sub(r'\n\t*<IsLocked>[^<]*</IsLocked>', '', b)
        if int(a['value']):
            b = re.sub(r'(\n(\t+)<ID>\d+</ID>)(?=\n\t*</Track>)', lambda m: m.group(1) + '\n%s<IsLocked>true</IsLocked>' % m.group(2), b, count=1)
        return b
    doc.sub(u, f)
    return 'IsLocked=%s on %s track %s' % (a['value'], a['kind'], a['track'])


def op_hide_track(doc, a):
    u = _track(doc, a)
    return _is_muted(doc, u, a)


def _is_muted(doc, u, a):
    def f(b):
        b = re.sub(r'\n\t*<IsMuted>[^<]*</IsMuted>', '', b)
        if int(a['value']):
            b = re.sub(r'(\n(\t+)<IsLocked>[^<]*</IsLocked>)?(?=\n\t*</Track>)', lambda m: (m.group(1) or '') + '\n\t\t\t\t<IsMuted>true</IsMuted>', b, count=1)
        return b
    doc.sub(u, f)
    return 'IsMuted=%s on %s track %s' % (a['value'], a['kind'], a['track'])


def op_mute_track(doc, a):
    u = _track(doc, a)
    comps = doc.body(re.search(r'<Components ObjectRef="(\d+)"/>', doc.body(u)).group(1))
    fader = None
    for cid in re.findall(r'<Component Index="\d+" ObjectRef="(\d+)"/>', comps):
        if doc.find(cid).group(1) == 'AudioFader':
            fader = cid
    params = dict((i, p) for i, p in re.findall(r'<Param Index="(\d+)" ObjectRef="(\d+)"/>', doc.body(fader)))
    pm = params['1']
    assert '<Name>Mute</Name>' in doc.body(pm)

    def f(b):
        b = re.sub(r'\n\t*<StartKeyframe>[^<]*</StartKeyframe>\n\t*<CurrentValue>[^<]*</CurrentValue>', '', b)
        if int(a['value']):
            b = b.replace('\n\t\t<Name>Mute</Name>', '\n\t\t<StartKeyframe>-91445760000000000,true,0,0,0,0,0,0</StartKeyframe>\n\t\t<CurrentValue>true</CurrentValue>\n\t\t<Name>Mute</Name>', 1)
        return b
    doc.sub(pm, f)
    return 'audio track %s Mute=%s' % (a['track'], a['value'])


def op_set_in_out(doc, a):
    seq = doc.seq(a.get('seq'))

    def f(b):
        for nm in ('MZ.InPoint', 'MZ.OutPoint'):
            b = del_prop(b, nm)
        if not a.get('clear'):
            if a.get('in') is not None:
                b = set_prop(b, 'MZ.InPoint', int(round(float(a['in']) * TPS)))
            if a.get('out') is not None:
                b = set_prop(b, 'MZ.OutPoint', int(round(float(a['out']) * TPS)))
        return b
    doc.sub(seq, f)
    return 'sequence in/out set (%s, %s)' % (a.get('in'), a.get('out'))


def op_rename_seq(doc, a):
    """Premiere's rename writes Sequence/Name, MasterClip/Name and ClipLoggingInfo/ClipName (not ClipProjectItem/Name)"""
    seq = doc.seq(a.get('seq'))
    cpi, master, keep, idx = seq_set(doc, seq)
    doc.sub(seq, lambda b: re.sub(r'(\n\t\t<Name>)[^<]*(</Name>)', lambda m: m.group(1) + a['name'] + m.group(2), b, count=1))
    doc.sub(master, lambda b: re.sub(r'(\n\t\t<Name>)[^<]*(</Name>)', lambda m: m.group(1) + a['name'] + m.group(2), b, count=1))
    for k in keep:
        if idx[k].group(1) == 'ClipLoggingInfo':
            doc.sub(k, lambda b: re.sub(r'<ClipName>[^<]*</ClipName>', '<ClipName>%s</ClipName>' % a['name'], b))
    return 'renamed sequence %s to %r' % (seq[:8], a['name'])


OPS = {'add-track': op_add_track, 'rename-track': op_rename_track, 'target-track': op_target_track,
       'lock-track': op_lock_track, 'hide-track': op_hide_track, 'mute-track': op_mute_track,
       'set-in-out': op_set_in_out, 'rename-seq': op_rename_seq}


def seq_item_chain(doc, seq):
    """(ClipProjectItem uid, MasterClip uid) of a sequence, found through its Audio/VideoSequenceSource"""
    srcs = [m.group(3) for m in TOP.finditer(doc.t) if m.group(1) in ('AudioSequenceSource', 'VideoSequenceSource')
            and ('ObjectURef="%s"' % seq) in m.group(0)]
    clips = [m.group(3) for m in TOP.finditer(doc.t) if m.group(1) in ('AudioClip', 'VideoClip')
             and any(('ObjectRef="%s"' % s_) in m.group(0) for s_ in srcs)]
    masters = [m.group(3) for m in TOP.finditer(doc.t) if m.group(1) == 'MasterClip'
               and any(('ObjectRef="%s"' % c) in m.group(0) for c in clips)]
    if len(masters) != 1:
        raise SystemExit('cannot find the MasterClip of the sequence (%d candidates)' % len(masters))
    cpi = [m.group(3) for m in TOP.finditer(doc.t) if m.group(1) == 'ClipProjectItem'
           and ('ObjectURef="%s"' % masters[0]) in m.group(0)]
    if len(cpi) != 1:
        raise SystemExit('cannot find the ClipProjectItem of the sequence')
    return cpi[0], masters[0]


SHARED_TAGS = ('AudioMediaSource', 'VideoMediaSource', 'Media')


def seq_set(doc, seq):
    """objects that belong to a sequence: its ClipProjectItem, MasterClip and everything below, not the source media
    (MasterClips of other items, media sources, Markers of source media are shared)"""
    cpi, master = seq_item_chain(doc, seq)
    idx = {m.group(3): m for m in TOP.finditer(doc.t)}
    own_markers = set(re.findall(r'<Markers ObjectRef="(\d+)"', idx[seq].group(0)))
    seen, keep, stack = set(), [], [cpi]
    while stack:
        k = stack.pop()
        if k in seen or k not in idx:
            continue
        tag = idx[k].group(1)
        if k != cpi and (tag in SHARED_TAGS or (tag == 'MasterClip' and k != master) or (tag == 'Markers' and k not in own_markers)):
            continue
        seen.add(k); keep.append(k)
        stack += REF.findall(idx[k].group(0))
    return cpi, master, keep, idx


def trim_copy(doc, mp, items, newseq, a):
    """dup-seq with --in / --out (seconds): the copy holds only that range, as create_subsequence does with a sequence in/out
    set. Track items get Start/End shifted by -in and cut to the range; their Video/AudioClip InPoint moves by the cut-off head,
    OutPoint = InPoint + new duration; the copy's MZ.ZeroPoint = in, MZ.WorkOutPoint = out - in, no MZ.InPoint/OutPoint."""
    lo = int(round(float(a.get('in') or 0) * TPS))
    seqb = doc.body(newseq)
    hi = int(round(float(a['out']) * TPS)) if a.get('out') is not None else int(re.search(r'<MZ\.WorkOutPoint>(\d+)<', seqb).group(1))
    if hi <= lo:
        raise SystemExit('--out must be after --in')
    n = 0
    for k, tag in items:
        if tag not in ('VideoClipTrackItem', 'AudioClipTrackItem'):
            continue
        nk = mp[k]
        b = doc.body(nk)
        st = re.search(r'<TrackItem Version="4">.*?</TrackItem>', b, re.S).group(0)
        s_ = re.search(r'<Start>(-?\d+)</Start>', st)
        s0 = int(s_.group(1)) if s_ else 0
        e0 = int(re.search(r'<End>(-?\d+)</End>', st).group(1))
        if e0 <= lo or s0 >= hi:
            raise SystemExit('refusing: track item %s lies outside the range (dropping items is not implemented)' % nk)
        if re.search(r'<(?:Speed|Reverse|TimeRemap)', b):
            raise SystemExit('refusing: track item %s has speed / time remap' % nk)
        ns, ne = max(s0, lo) - lo, min(e0, hi) - lo
        st2 = re.sub(r'\n\t*<Start>-?\d+</Start>', '', st)
        ind = re.search(r'\n(\t*)<End>', st2).group(1)
        if ns:
            st2 = st2.replace('\n%s<End>' % ind, '\n%s<Start>%d</Start>\n%s<End>' % (ind, ns, ind), 1)
        st2 = re.sub(r'<End>-?\d+</End>', '<End>%d</End>' % ne, st2)
        doc.sub(nk, lambda x: x.replace(st, st2, 1))
        sub = re.search(r'<SubClip ObjectRef="(\d+)"', b).group(1)
        clip = re.search(r'<Clip ObjectRef="(\d+)"', doc.body(sub)).group(1)
        head = max(s0, lo) - s0

        def fclip(c):
            i = re.search(r'<InPoint>(-?\d+)</InPoint>', c)
            i0 = int(i.group(1)) if i else 0
            ni = i0 + head
            if i:
                c = c.replace(i.group(0), '<InPoint>%d</InPoint>' % ni, 1)
            else:
                c = re.sub(r'(<Source ObjectRef="\d+"/>)', lambda m: m.group(1) + '\n\t\t\t<InPoint>%d</InPoint>' % ni, c, count=1)
            o = '<OutPoint>%d</OutPoint>' % (ni + ne - ns)
            return re.sub(r'<OutPoint>-?\d+</OutPoint>', o, c, count=1) if '<OutPoint>' in c else c.replace('<InPoint>', o + '\n\t\t\t<InPoint>', 1)
        doc.sub(clip, fclip)
        n += 1

    def fseq(b):
        b = re.sub(r'\n\t*<MZ\.(?:InPoint|OutPoint)>[^<]*</MZ\.(?:InPoint|OutPoint)>', '', b)
        b = set_prop(b, 'MZ.ZeroPoint', lo)
        return set_prop(b, 'MZ.WorkOutPoint', hi - lo)
    doc.sub(newseq, fseq)
    return n


def op_dup_seq(doc, a):
    """clone a sequence with its project item. --from FILE takes the sequence out of ANOTHER project (new-seq: a sequence
    without media, used as a template); then the target's root bin receives the item."""
    src = Doc(fx.load(a['from'])) if a.get('from') else doc
    seq = src.seq(a.get('seq'))
    new_name = a['name']
    old_name = re.search(r'\n\t\t<Name>([^<]*)</Name>', src.body(seq)).group(1)
    cpi, master, keep, idx = seq_set(src, seq)
    if a.get('from'):
        for k in keep:
            if any(('Ref="%s"' % x) not in '' for x in []): pass
        ext = set(r for k in keep for r in REF.findall(idx[k].group(0))) - set(keep)
        if ext:
            raise SystemExit('template sequence refers to %d objects outside itself (media); use a sequence without clips' % len(ext))
    nid = doc.next_oid()
    mp = {}
    for k in keep:
        if idx[k].group(2) == 'ObjectID':
            mp[k] = str(nid); nid += 1
        else:
            mp[k] = str(uuid.uuid4())
    guids = {}

    def newguid(g):
        return guids.setdefault(g, str(uuid.uuid4()))
    # panner ids: each sequence of a project owns a block, a copy takes the next lower one (unverified rule)
    nxt = [int(x) for x in re.findall(r'<NextPannerID>(\d+)</NextPannerID>', doc.t)]
    mine = [int(x) for k in keep for x in re.findall(r'<NextPannerID>(\d+)</NextPannerID>', idx[k].group(0))]
    delta = (max(mine) - (min(nxt) - 1)) if (mine and nxt and not a.get('from')) else 0
    nodeid = int(re.search(r'<NextID>(\d+)</NextID>', doc.t).group(1))
    out = []
    for k in keep:
        b = idx[k].group(0)
        tag = idx[k].group(1)
        b = re.sub(r'(Object(?:U)?(?:ID|Ref))="([^"]+)"', lambda m: '%s="%s"' % (m.group(1), mp.get(m.group(2), m.group(2))), b)
        b = re.sub(r'<(ClipID|ID)>([0-9a-f]{8}-[0-9a-f-]{27})</\1>', lambda m: '<%s>%s</%s>' % (m.group(1), newguid(m.group(2)), m.group(1)), b)
        if tag in ('Markers', 'Marker'):
            b = re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', lambda m: mp.get(m.group(0)) or newguid(m.group(0)), b)
        if delta and tag in ('AudioClipTrack', 'AudioMixTrack', 'StereoToStereoPanProcessor', 'DefaultPanProcessor'):
            b = re.sub(r'<(NextPannerID|ID)>(4294\d{6})</\1>', lambda m: '<%s>%d</%s>' % (m.group(1), int(m.group(2)) - delta, m.group(1)), b)
        if tag == 'Sequence':
            b = re.sub(r'\n\t*<HSL\.TimelinePatchingAndTargeting\.[^>]*>[^<]*</HSL\.TimelinePatchingAndTargeting\.[^>]*>', '', b)
            b = re.sub(r'(\n\t\t<Name>)[^<]*(</Name>)', lambda m: m.group(1) + new_name + m.group(2), b, count=1)
        if tag in ('VideoClipTrack', 'AudioClipTrack'):
            b = re.sub(r'\n\t*<MZ\.SourceTrack(?:State|Number)>[^<]*</MZ\.SourceTrack(?:State|Number)>', '', b)
        if tag == 'MasterClip':
            b = re.sub(r'(\n\t\t<Name>)[^<]*(</Name>)', lambda m: m.group(1) + new_name + m.group(2), b, count=1)
        if tag == 'ClipProjectItem':
            b = re.sub(r'(\n\t\t\t<Name>)[^<]*(</Name>)', lambda m: m.group(1) + new_name + m.group(2), b, count=1)
            if not a.get('from') and '<ID>' not in b.split('</Node>')[0]:
                b = b.replace('\n\t\t\t</Node>', '\n\t\t\t\t<ID>%d</ID>\n\t\t\t</Node>' % nodeid, 1)
        if tag == 'ClipLoggingInfo':
            b = re.sub(r'<ClipName>[^<]*</ClipName>', '<ClipName>%s</ClipName>' % new_name, b)
        out.append(b)
    if not a.get('from'):
        doc.t = doc.t.replace('<NextID>%d</NextID>' % nodeid, '<NextID>%d</NextID>' % (nodeid + 1), 1)
    doc.append(''.join(out))
    if a.get('in') is not None or a.get('out') is not None:
        trim_copy(doc, mp, [(k, idx[k].group(1)) for k in keep], mp[seq], a)
    new_cpi = mp[cpi]
    for m in TOP.finditer(doc.t):
        if (m.group(1) in ('RootProjectItem', 'BinProjectItem') and ('ObjectURef="%s"' % cpi) in m.group(0) and not a.get('from')) or (a.get('from') and m.group(1) == 'RootProjectItem'):
            def addi(b):
                its = re.findall(r'<Item Index="(\d+)" ObjectURef', b)
                n = max(int(x) for x in its) + 1 if its else 0
                lst = list(re.finditer(r'\n(\t+)<Item Index="\d+" ObjectURef="[^"]+"/>', b))
                if not lst:
                    return b.replace('<ProjectItemContainer Version="1">', '<ProjectItemContainer Version="1">\n\t\t\t<Items Version="1">\n\t\t\t\t<Item Index="0" ObjectURef="%s"/>\n\t\t\t</Items>' % new_cpi, 1)
                last = lst[-1]
                return b[:last.end()] + '\n%s<Item Index="%d" ObjectURef="%s"/>' % (last.group(1), n, new_cpi) + b[last.end():]
            doc.sub(m.group(3), addi)
            break
    else:
        raise SystemExit('the original ClipProjectItem is not in a bin')
    return 'duplicated sequence %r as %r: %d objects cloned, new sequence uid %s, new project item %s' % (old_name, new_name, len(keep), mp[seq], new_cpi[:8])


def op_delete_seq(doc, a):
    seq = doc.seq(a.get('seq'))
    cpi, master, keep, idx = seq_set(doc, seq)
    gone = set(keep)
    for k, m in idx.items():
        if k in gone:
            continue
        body = m.group(0)
        if m.group(1) == 'Project':
            # the Project's <Column Index ObjectRef> list holds stale ids of column objects Premiere never writes; they only
            # collide with real object ids, so they are not references into the sequence (they are dropped below)
            body = re.sub(r'<Column Index="\d+" ObjectRef="\d+"/>', '', body)
        for r in REF.findall(body):
            if r in gone and not (m.group(1) in ('RootProjectItem', 'BinProjectItem') and r == cpi):
                raise SystemExit('refusing: %s %s still refers to %s (%s)' % (m.group(1), k[:8], r[:8], idx[r].group(1)))
    for k in keep:
        m = doc.find(k)
        doc.t = doc.t[:m.start()] + doc.t[m.end():]
    doc.t = re.sub(r'\n\t*<Column Index="\d+" ObjectRef="(\d+)"/>', lambda m: '' if m.group(1) in gone else m.group(0), doc.t)
    for m in TOP.finditer(doc.t):
        if m.group(1) in ('RootProjectItem', 'BinProjectItem') and ('ObjectURef="%s"' % cpi) in m.group(0):
            def rm(b):
                b = re.sub(r'\n\t*<Item Index="\d+" ObjectURef="%s"/>' % re.escape(cpi), '', b)
                c = [0]

                def ren(mm):
                    c[0] += 1
                    return '<Item Index="%d" ObjectURef="%s"/>' % (c[0] - 1, mm.group(1))
                return re.sub(r'<Item Index="\d+" ObjectURef="([^"]+)"/>', ren, b)
            doc.sub(m.group(3), rm)
            break
    doc.t = re.sub(r'\n\t*<MZ\.PrefixKey\.OpenSequenceGuidList\.\d+>%s</MZ\.PrefixKey\.OpenSequenceGuidList\.\d+>' % re.escape(seq), '', doc.t)
    return 'deleted sequence %s: %d objects removed' % (seq[:8], len(keep))


def op_set_zero_point(doc, a):
    seq = doc.seq(a.get('seq'))
    doc.sub(seq, lambda b: set_prop(b, 'MZ.ZeroPoint', int(round(float(a['seconds']) * TPS))))
    return 'MZ.ZeroPoint set to %s s' % a['seconds']


def op_set_display(doc, a):
    seq = doc.seq(a.get('seq'))

    def f(b):
        if a.get('video'):
            b = set_prop(b, 'MZ.Sequence.VideoTimeDisplayFormat', int(a['video']))
        if a.get('audio'):
            b = set_prop(b, 'MZ.Sequence.AudioTimeDisplayFormat', int(a['audio']))
        return b
    doc.sub(seq, f)
    return 'display format video=%s audio=%s' % (a.get('video'), a.get('audio'))


OPS.update({'dup-seq': op_dup_seq, 'new-seq': op_dup_seq, 'delete-seq': op_delete_seq, 'set-zero-point': op_set_zero_point, 'set-display': op_set_display})


def _seq_objects(doc, seq, tags):
    """objects of the given tags that belong to the sequence's track groups (not the master clip graph)"""
    out = []
    for kind in ('video', 'audio'):
        gk = doc.group(seq, kind)
        out.append(gk)
        for u in doc.tracks(seq, kind):
            out.append(u)
            for r in re.findall(r'<TrackItem Index="\d+" ObjectRef="(\d+)"/>', doc.body(u)):
                out.append(r)
    return out


def op_delete_track(doc, a):
    seq = doc.seq(a.get('seq'))
    kind = a['kind']
    gk = doc.group(seq, kind)
    trk = doc.tracks(seq, kind)
    i = int(a['track'])
    u = trk[i]
    b = doc.body(u)
    if re.search(r'<TrackItem Index', b):
        raise SystemExit('track holds clips; remove the clips first')
    # objects owned by the track: its component chain, panner and their components
    idx = {m.group(3): m for m in TOP.finditer(doc.t)}
    seen, stack = set(), [u]
    while stack:
        k = stack.pop()
        if k in seen or k not in idx:
            continue
        seen.add(k)
        stack += REF.findall(idx[k].group(0))
    for k in seen:
        m = doc.find(k)
        doc.t = doc.t[:m.start()] + doc.t[m.end():]
    # group list, renumber
    def regroup(g):
        g = re.sub(r'\n\t*<Track Index="\d+" ObjectURef="%s"/>' % re.escape(u), '', g)
        c = [0]

        def ren(mm):
            c[0] += 1
            return '<Track Index="%d" ObjectURef="%s"/>' % (c[0] - 1, mm.group(1))
        return re.sub(r'<Track Index="\d+" ObjectURef="([^"]+)"/>', ren, g)
    doc.sub(gk, regroup)
    if kind == 'audio':
        mt = re.search(r'<MasterTrack ObjectRef="(\d+)"/>', doc.body(gk)).group(1)
        inl = re.search(r'<Inlet ObjectRef="(\d+)"/>', doc.body(mt)).group(1)

        def resrc(g):
            g = re.sub(r'\n\t*<Source Index="\d+" ObjectURef="%s"/>' % re.escape(u), '', g)
            c = [0]

            def ren(mm):
                c[0] += 1
                return '<Source Index="%d" ObjectURef="%s"/>' % (c[0] - 1, mm.group(1))
            return re.sub(r'<Source Index="\d+" ObjectURef="([^"]+)"/>', ren, g)
        doc.sub(inl, resrc)
    # renumber Index inside the following tracks
    for j, uu in enumerate(doc.tracks(seq, kind)):
        doc.sub(uu, lambda b, j=j: re.sub(r'<Index>\d+</Index>', '<Index>%d</Index>' % j, b))
    return 'deleted %s track %d (%d objects)' % (kind, i, len(seen))


def op_set_frame_rate(doc, a):
    seq = doc.seq(a.get('seq'))
    gk = doc.group(seq, 'video')
    fps = float(a['fps'])
    ntsc = {23.976: 24000 / 1001, 29.97: 30000 / 1001, 59.94: 60000 / 1001}
    exact = ntsc.get(round(fps, 3), fps)
    tick = int(round(TPS / exact))
    doc.sub(gk, lambda b: re.sub(r'(<TrackGroup Version="1">.*?<FrameRate>)\d+(</FrameRate>)', lambda m: m.group(1) + str(tick) + m.group(2), b, count=1, flags=re.S))
    return 'video FrameRate = %d ticks/frame (%s fps)' % (tick, fps)


def op_set_frame_size(doc, a):
    seq = doc.seq(a.get('seq'))
    gk = doc.group(seq, 'video')
    old = re.search(r'<FrameRect>([^<]*)</FrameRect>', doc.body(gk)).group(1)
    new = '0,0,%d,%d' % (int(a['width']), int(a['height']))
    doc.sub(gk, lambda b: b.replace('<FrameRect>%s</FrameRect>' % old, '<FrameRect>%s</FrameRect>' % new, 1))
    n = 0
    for u in doc.tracks(seq, 'video'):
        for r in re.findall(r'<TrackItem Index="\d+" ObjectRef="(\d+)"/>', doc.body(u)):
            if '<FrameRect>%s</FrameRect>' % old in doc.body(r):
                doc.sub(r, lambda b: b.replace('<FrameRect>%s</FrameRect>' % old, '<FrameRect>%s</FrameRect>' % new))
                n += 1
    return 'FrameRect %s -> %s on the track group and %d clip items' % (old, new, n)


def op_set_field_type(doc, a):
    seq = doc.seq(a.get('seq'))
    gk = doc.group(seq, 'video')
    v = int(a['value'])

    def f(b):
        b = re.sub(r'\n\t*<FieldType>\d+</FieldType>', '', b)
        if v:
            b = b.replace('</FrameRect>', '</FrameRect>\n\t\t<FieldType>%d</FieldType>' % v, 1)
        return b
    doc.sub(gk, f)
    return 'FieldType=%d (0 progressive = element absent)' % v


def op_set_audio_rate(doc, a):
    seq = doc.seq(a.get('seq'))
    rate = int(a['rate'])
    tick = TPS // rate
    assert tick * rate == TPS, 'rate must divide 254016000000'
    gk = doc.group(seq, 'audio')
    doc.sub(gk, lambda b: re.sub(r'(<TrackGroup Version="1">.*?<FrameRate>)\d+(</FrameRate>)', lambda m: m.group(1) + str(tick) + m.group(2), b, count=1, flags=re.S))
    for u in doc.tracks(seq, 'audio'):
        def ft(b):
            b = re.sub(r'\n\t*<FrameRate>\d+</FrameRate>(?=\n\t*<ID>)', '', b)
            if rate != 48000:
                b = re.sub(r'(\n(\t+)<Panner ObjectRef="\d+"/>)', lambda m: m.group(1) + '\n%s<FrameRate>%d</FrameRate>' % (m.group(2), tick), b, count=1)
            return b
        doc.sub(u, ft)
        ch = re.search(r'<Components ObjectRef="(\d+)"/>', doc.body(u)).group(1)

        def fc(b):
            b = re.sub(r'\n\t*<FrameRate>\d+</FrameRate>(?=\n\t*<AudioChannelLayout>)', '', b)
            if rate != 48000:
                b = b.replace('\n\t\t<AudioChannelLayout>', '\n\t\t<FrameRate>%d</FrameRate>\n\t\t<AudioChannelLayout>' % tick, 1)
            return b
        doc.sub(ch, fc)
        for cid in re.findall(r'<Component Index="\d+" ObjectRef="(\d+)"/>', doc.body(ch)):
            if doc.find(cid).group(1) in ('AudioFader', 'AudioMeter'):
                doc.sub(cid, lambda b: re.sub(r'(</Component>\s*<FrameRate>)\d+(</FrameRate>)', lambda m: m.group(1) + str(tick) + m.group(2), b, count=1))
    return 'audio sample rate %d Hz: ticks/sample %d' % (rate, tick)


def op_set_work_area(doc, a):
    seq = doc.seq(a.get('seq'))

    def f(b):
        if a.get('in') is not None:
            b = set_prop(b, 'MZ.WorkInPoint', int(round(float(a['in']) * TPS)))
        if a.get('out') is not None:
            b = set_prop(b, 'MZ.WorkOutPoint', int(round(float(a['out']) * TPS)))
        return b
    doc.sub(seq, f)
    return 'work area points set (%s, %s)' % (a.get('in'), a.get('out'))


OPS.update({'delete-track': op_delete_track, 'set-frame-rate': op_set_frame_rate, 'set-frame-size': op_set_frame_size,
            'set-field-type': op_set_field_type, 'set-audio-rate': op_set_audio_rate, 'set-work-area': op_set_work_area})


def op_set_item_in_out(doc, a):
    """source in/out of a project item (Project panel): InPoint/OutPoint on the MasterClip's Video/AudioClips, ticks"""
    cands = [m for m in TOP.finditer(doc.t) if m.group(1) == 'ClipProjectItem' and ('<Name>%s</Name>' % a['item']) in m.group(0)]
    if len(cands) != 1:
        raise SystemExit('item %r: %d matches' % (a['item'], len(cands)))
    master = re.search(r'<MasterClip ObjectURef="([^"]+)"', cands[0].group(0)).group(1)
    n = 0
    for cid in re.findall(r'<Clip Index="\d+" ObjectRef="(\d+)"/>', doc.body(master)):
        if doc.find(cid).group(1) not in ('VideoClip', 'AudioClip'):
            continue

        def f(b):
            b = re.sub(r'\n\t*<(InPoint|OutPoint)>[^<]*</\1>', '', b)
            ins = ''
            if not a.get('clear'):
                if a.get('out') is not None:
                    ins += '\n\t\t\t<OutPoint>%d</OutPoint>' % int(round(float(a['out']) * TPS))
                if a.get('in') is not None:
                    ins += '\n\t\t\t<InPoint>%d</InPoint>' % int(round(float(a['in']) * TPS))
            return re.sub(r'(<Source ObjectRef="\d+"/>)', lambda m: m.group(1) + ins, b, count=1)
        doc.sub(cid, f)
        n += 1
    return 'item in/out set on %d clips of %r' % (n, a['item'])


OPS['set-item-in-out'] = op_set_item_in_out


def op_set_pixel_aspect(doc, a):
    """sequence pixel aspect ratio: VideoTrackGroup/PixelAspectRatio `N,D` right after </TrackGroup>; 1:1 = element absent"""
    seq = doc.seq(a.get('seq'))
    gk = doc.group(seq, 'video')
    n, d = [int(v) for v in a['value'].split(':')]

    def f(b):
        b = re.sub(r'\n\t*<PixelAspectRatio>[^<]*</PixelAspectRatio>', '', b)
        if (n, d) != (1, 1):
            b = b.replace('</TrackGroup>', '</TrackGroup>\n\t\t<PixelAspectRatio>%d,%d</PixelAspectRatio>' % (n, d), 1)
        return b
    doc.sub(gk, f)
    return 'sequence PixelAspectRatio=%d,%d (1:1 = element absent)' % (n, d)


OPS['set-pixel-aspect'] = op_set_pixel_aspect


def parse(argv):
    a, i = {}, 0
    while i < len(argv):
        k = argv[i]
        if not k.startswith('--'):
            raise SystemExit('bad argument ' + k)
        k = k[2:]
        if k == 'clear':
            a[k] = True; i += 1
        else:
            a[k] = argv[i + 1]; i += 2
    return a


def main(argv):
    if len(argv) >= 2 and argv[0] == 'list':
        d = Doc(fx.load(argv[1]))
        for k, m in d.sequences():
            nm = re.search(r'\n\t\t<Name>([^<]*)</Name>', m.group(0)).group(1)
            print('sequence %s %r video tracks %d audio tracks %d' % (k, nm, len(d.tracks(k, 'video')), len(d.tracks(k, 'audio'))))
        return 0
    if len(argv) < 3 or argv[0] not in OPS:
        print(__doc__); return 2
    op, src, dst = argv[:3]
    if os.path.exists(dst):
        raise SystemExit('OUT exists: ' + dst)
    a = parse(argv[3:])
    d = Doc(fx.load(src))
    msg = OPS[op](d, a)
    chk = fx.check_refs(d.t)
    if chk['dangling_refs'] or chk['hashes_without_carrier']:
        raise SystemExit('refusing to write: %s' % chk)
    fx.save(d.t, dst)
    print(msg, '| refs', chk)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
