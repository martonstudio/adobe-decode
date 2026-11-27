#!/usr/bin/env python3
"""Cut-editing operations on a Premiere Pro .prproj, by editing the decompressed XML as text.

Area c2b_cut_editing. Python 3 standard library only (imports fxcodec for load/save/check_refs).
Every operation reads IN, writes a NEW file OUT (refuses to overwrite), checks that every
reference resolves, and prints one line saying what changed. Bytes of untouched objects stay as is.

  c2b_cut_editing.py list   IN [--seq NAME]
  c2b_cut_editing.py place  IN OUT --master NAME --start SEC [--vtrack N] [--atrack N]
                                   [--in SEC] [--out SEC] [--seq NAME]
  c2b_cut_editing.py move   IN OUT --clip ID (--to SEC | --by SEC) [--track N]   (linked items follow)
  c2b_cut_editing.py trim   IN OUT --clip ID [--in-by SEC] [--out-by SEC] [--anchor start|end]
  c2b_cut_editing.py split  IN OUT --clip ID --at SEC
  c2b_cut_editing.py delete IN OUT --clip ID [--ripple] [--no-linked]
  c2b_cut_editing.py unlink IN OUT --clip ID
  c2b_cut_editing.py link   IN OUT --clip ID --clip ID2 [...]
  c2b_cut_editing.py paste  IN OUT --clip SRC --clip TARGET       (paste attributes: target gets SRC's effect chain)
  c2b_cut_editing.py enable IN OUT --clip ID --on|--off
  c2b_cut_editing.py rename IN OUT --clip ID --name TEXT
  c2b_cut_editing.py duplicate IN OUT --clip ID --to SEC [--vtrack N] [--atrack N]
  c2b_cut_editing.py lift    IN OUT --from SEC --to SEC            (all tracks; items split at the edges)
  c2b_cut_editing.py extract IN OUT --from SEC --to SEC            (lift + close the gap)
  c2b_cut_editing.py slip    IN OUT --clip ID --by SEC             (source in/out move, timeline unchanged)
  c2b_cut_editing.py roll    IN OUT --clip ID --by SEC             (cut after the clip moves)
  c2b_cut_editing.py slide   IN OUT --clip ID --by SEC             (clip moves, neighbours follow)
  c2b_cut_editing.py replace IN OUT --clip ID --master NAME [--in SEC]   (same track, start and length)
  c2b_cut_editing.py speed   IN OUT --clip ID --percent P          (negative = reverse; see areas/c2b_cut_editing.md)

--clip = ObjectID of a track item (printed by `list`). Times in seconds; snapped to frames of the
sequence for video items. Status of each operation: see areas/c2b_cut_editing.md.
"""
import argparse, os, re, sys, uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fxcodec as fx

TPS = 254016000000
VTYPE = '228cda18-3625-4d2d-951e-348879e4ed93'
ATYPE = '80b8e3d5-6dca-4195-aefb-cb5f407ab009'
OBJ_RE = re.compile(r'\n\t<(\w+) Object(ID|UID)="([^"]+)"[^>]*>')


class Doc:
    def __init__(self, text):
        self.t = text
        self._ix = None
        self._nid = fx.max_oid(text) + 1

    def ix(self):
        if self._ix is None:
            d = {}
            for m in OBJ_RE.finditer(self.t):
                tag, key = m.group(1), m.group(3)
                e = self.t.find('\n\t</%s>' % tag, m.end())
                if e < 0:
                    # self-closing object
                    e2 = self.t.find('\n', m.end())
                    d[key] = (tag, m.start(), e2)
                    continue
                d[key] = (tag, m.start(), e + len('\n\t</%s>' % tag))
            self._ix = d
        return self._ix

    def get(self, key):
        tag, s, e = self.ix()[str(key)]
        return self.t[s:e]

    def tag(self, key):
        return self.ix()[str(key)][0]

    def set(self, key, new):
        tag, s, e = self.ix()[str(key)]
        self.t = self.t[:s] + new + self.t[e:]
        self._ix = None

    def delete(self, key):
        tag, s, e = self.ix()[str(key)]
        self.t = self.t[:s] + self.t[e:]
        self._ix = None

    def append(self, xml):
        i = self.t.rindex('</PremiereData>')
        self.t = self.t[:i] + xml + self.t[i:]
        self._ix = None

    def new_id(self):
        v = self._nid
        self._nid += 1
        return v

    def node_id(self):
        m = re.search(r'<NextID>(\d+)</NextID>', self.t)
        v = int(m.group(1))
        self.t = self.t[:m.start()] + '<NextID>%d</NextID>' % (v + 1) + self.t[m.end():]
        self._ix = None
        return v

    def by_tag(self, tag):
        return [k for k, (t, s, e) in self.ix().items() if t == tag]

    # ---- sequences
    def seq(self, name=None):
        for k in self.by_tag('Sequence'):
            x = self.get(k)
            n = re.search(r'\n\t\t<Name>([^<]*)</Name>', x)
            if name is None or (n and n.group(1) == name):
                return k
        raise SystemExit('sequence not found: %s' % name)

    def seq_tracks(self, seq):
        """-> {'v': [uid...], 'a': [uid...]} in track order."""
        x = self.get(seq)
        out = {}
        for typ, key in (('v', VTYPE), ('a', ATYPE)):
            m = re.search(r'<First>%s</First>\s*<Second ObjectRef="(\d+)"/>' % key, x)
            g = self.get(m.group(1))
            out[typ] = re.findall(r'<Track Index="\d+" ObjectURef="([^"]+)"', g)
        return out

    def seq_of_track(self, tuid):
        for s in self.by_tag('Sequence'):
            tr = self.seq_tracks(s)
            if tuid in tr['v'] or tuid in tr['a']:
                return s
        raise KeyError(tuid)

    def track_of_item(self, item):
        for tag in ('VideoClipTrack', 'AudioClipTrack'):
            for k in self.by_tag(tag):
                x = self.get(k)
                ci = x.split('<ClipItems')[1].split('</ClipItems>')[0] if '<ClipItems' in x else ''
                if 'ObjectRef="%s"' % item in ci:
                    return k
        raise KeyError('track of item %s' % item)

    def track_items(self, tuid):
        x = self.get(tuid)
        if '<ClipItems' not in x:
            return []
        ci = x.split('<ClipItems')[1].split('</ClipItems>')[0]
        return re.findall(r'<TrackItem Index="\d+" ObjectRef="(\d+)"/>', ci)

    # ---- items
    def times(self, item):
        x = self.get(item)
        s = re.search(r'<Start>(-?\d+)</Start>', x)
        e = re.search(r'<End>(-?\d+)</End>', x)
        return (int(s.group(1)) if s else 0), int(e.group(1))

    def item_info(self, item):
        x = self.get(item)
        sub = re.search(r'<SubClip ObjectRef="(\d+)"', x).group(1)
        sx = self.get(sub)
        clip = re.search(r'<Clip ObjectRef="(\d+)"', sx).group(1)
        cx = self.get(clip)
        s, e = self.times(item)
        return dict(item=item, tag=self.tag(item), sub=sub, clip=clip, start=s, end=e,
                    master=re.search(r'<MasterClip ObjectURef="([^"]+)"', sx).group(1),
                    name=re.search(r'<Name>([^<]*)</Name>', sx).group(1),
                    inp=int(re.search(r'<InPoint>(-?\d+)</InPoint>', cx).group(1)) if '<InPoint>' in cx else 0,
                    outp=int(re.search(r'<OutPoint>(-?\d+)</OutPoint>', cx).group(1)))

    def links(self, item):
        """-> list of (link_oid, [member item ids])"""
        out = []
        for k in self.by_tag('Link'):
            m = re.findall(r'<TrackItem Index="\d+" ObjectRef="(\d+)"/>', self.get(k))
            if str(item) in m:
                out.append((k, m))
        return out

    def partners(self, item):
        p = []
        for k, m in self.links(item):
            p += [x for x in m if x != str(item) and x not in p]
        return p

    def frame_ticks(self, seq):
        x = self.get(self.seq_group(seq, 'v'))
        return int(re.search(r'<FrameRate>(\d+)</FrameRate>', x).group(1))

    def seq_group(self, seq, typ):
        key = VTYPE if typ == 'v' else ATYPE
        return re.search(r'<First>%s</First>\s*<Second ObjectRef="(\d+)"/>' % key, self.get(seq)).group(1)


def snap(ticks, frame):
    return int(round(ticks / frame)) * frame


def set_times(x, start, end):
    x = re.sub(r'\n\s*<Start>-?\d+</Start>', '', x)
    ind = re.search(r'\n(\s*)<End>', x).group(1)
    rep = ('\n%s<Start>%d</Start>' % (ind, start) if start else '') + '\n%s<End>%d</End>' % (ind, end)
    return re.sub(r'\n\s*<End>-?\d+</End>', lambda m: rep, x, count=1)


def set_in_out(x, inp, outp):
    x = re.sub(r'<OutPoint>-?\d+</OutPoint>', '<OutPoint>%d</OutPoint>' % outp, x, count=1)
    if '<InPoint>' in x:
        x = re.sub(r'<InPoint>-?\d+</InPoint>', '<InPoint>%d</InPoint>' % inp, x, count=1)
    else:
        x = re.sub(r'(<OutPoint>-?\d+</OutPoint>)', r'\1\n\t\t\t<InPoint>%d</InPoint>' % inp, x, count=1)
    return x


def write_track_list(d, tuid, items):
    """items: item ids in the order they should appear; rewrites ClipItems/TrackItems of a track."""
    x = d.get(tuid)
    items = sorted(items, key=lambda i: d.times(i)[0])
    lines = ''.join('\n\t\t\t\t\t<TrackItem Index="%d" ObjectRef="%s"/>' % (n, i) for n, i in enumerate(items))
    blk = ('<TrackItems Version="1">' + lines + '\n\t\t\t\t</TrackItems>') if items else ''
    m = re.search(r'(<ClipItems Version="\d+">)(\s*<TrackItems Version="1">.*?</TrackItems>)?', x, re.S)
    if not m:
        raise SystemExit('track without ClipItems')
    new = m.group(1) + (('\n\t\t\t\t' + blk) if blk else '')
    x = x[:m.start()] + new + x[m.end():]
    d.set(tuid, x)


def write_links(d, seq, link_ids):
    x = d.get(seq)
    lines = ''.join('\n\t\t\t\t\t<Link Index="%d" ObjectRef="%s"/>' % (n, i) for n, i in enumerate(link_ids))
    blk = ('<Links Version="1">' + lines + '\n\t\t\t\t</Links>') if link_ids else ''
    m = re.search(r'(<LinkContainer Version="1">)(\s*<Links Version="1">.*?</Links>)?', x, re.S)
    if not m:
        raise SystemExit('sequence without LinkContainer')
    x = x[:m.start()] + m.group(1) + (('\n\t\t\t\t' + blk) if blk else '') + x[m.end():]
    d.set(seq, x)


def seq_links(d, seq):
    x = d.get(seq)
    return re.findall(r'<Link Index="\d+" ObjectRef="(\d+)"/>', x)


def link_xml(oid, items):
    mem = ''.join('\n\t\t\t\t<TrackItem Index="%d" ObjectRef="%s"/>' % (n, i) for n, i in enumerate(items))
    return ('\n\t<Link ObjectID="%s" ClassID="149d4ea5-a7d4-4b34-9bb7-16d783904bf2" Version="1">\n\t\t<TrackItemGroup Version="1">'
            '\n\t\t\t<TrackItems Version="1">%s\n\t\t\t</TrackItems>\n\t\t</TrackItemGroup>\n\t</Link>' % (oid, mem))


def refresh_seq_duration(d, seq):
    """OriginalDuration of the sequence's Audio/VideoSequenceSource = last end over all tracks."""
    end = 0
    tr = d.seq_tracks(seq)
    for t in tr['v'] + tr['a']:
        for i in d.track_items(t):
            end = max(end, d.times(i)[1])
    suid = seq
    for tag in ('AudioSequenceSource', 'VideoSequenceSource'):
        for k in d.by_tag(tag):
            x = d.get(k)
            if 'Sequence ObjectURef="%s"' % suid in x:
                x = re.sub(r'<OriginalDuration>\d+</OriginalDuration>', '<OriginalDuration>%d</OriginalDuration>' % end, x)
                d.set(k, x)
    for k in d.by_tag('MasterClip'):
        x = d.get(k)
        refs = re.findall(r'<Clip Index="\d+" ObjectRef="(\d+)"', x)
        # the sequence's own master clip: its sources are the sequence sources
        for r in refs:
            cx = d.get(r)
            src = re.search(r'<Source ObjectRef="(\d+)"', cx)
            if src and 'Sequence ObjectURef="%s"' % suid in d.get(src.group(1)):
                x = re.sub(r'<MasterClipChangeVersion>(\d+)</MasterClipChangeVersion>',
                           lambda m: '<MasterClipChangeVersion>%d</MasterClipChangeVersion>' % (int(m.group(1)) + 1), x)
                d.set(k, x)
                return end
    return end


# --------------------------------------------------------------------------------- place
def master_streams(d, master):
    """-> dict(uid, name, vclip, aclip, markers, vsrc, asrc, vdur, adur, nch, layout)"""
    uid = None
    for k in d.by_tag('MasterClip'):
        x = d.get(k)
        nm = re.search(r'\n\t\t<Name>([^<]*)</Name>', x)
        if k == master or k.startswith(master) or (nm and nm.group(1) == master):
            if 'Sequence' in ''.join(d.get(r)[:0] for r in []):
                pass
            uid = k
            break
    if uid is None:
        raise SystemExit('master clip not found: %s' % master)
    x = d.get(uid)
    info = dict(uid=uid, name=re.search(r'\n\t\t<Name>([^<]*)</Name>', x).group(1), vclip=None, aclip=None)
    for r in re.findall(r'<Clip Index="\d+" ObjectRef="(\d+)"', x):
        t = d.tag(r)
        cx = d.get(r)
        if t == 'VideoClip':
            info['vclip'] = r
            info['vmarkers'] = re.search(r'<Markers ObjectRef="(\d+)"', cx).group(1)
            info['vsrc'] = re.search(r'<Source ObjectRef="(\d+)"', cx).group(1)
            info['vdur'] = int(re.search(r'<OriginalDuration>(\d+)</OriginalDuration>', d.get(info['vsrc'])).group(1))
        elif t == 'AudioClip':
            info['aclip'] = r
            info['amarkers'] = re.search(r'<Markers ObjectRef="(\d+)"', cx).group(1)
            info['asrc'] = re.search(r'<Source ObjectRef="(\d+)"', cx).group(1)
            info['adur'] = int(re.search(r'<OriginalDuration>(\d+)</OriginalDuration>', d.get(info['asrc'])).group(1))
            info['nch'] = len(re.findall(r'<SecondaryContentItem Index', cx))
            info['layout'] = re.search(r'<AudioChannelLayout>([^<]*)</AudioChannelLayout>', cx).group(1)
            info['label'] = re.search(r'<asl.clip.label.color>([^<]*)<', cx)
    return info


CLIP_PROPS = ('<Properties Version="1">\n\t\t\t\t\t<asl.clip.label.color>6769408</asl.clip.label.color>\n\t\t\t\t\t'
              '<asl.clip.label.name>BE.Prefs.LabelColors.1</asl.clip.label.name>\n\t\t\t\t</Properties>')


def make_use_video(d, ms, inp, outp):
    oid = d.new_id()
    xml = ('\n\t<VideoClip ObjectID="%d" ClassID="9308dbef-2440-4acb-9ab2-953b9a4e82ec" Version="11">\n\t\t<Clip Version="18">'
           '\n\t\t\t<Node Version="1">\n\t\t\t\t%s\n\t\t\t</Node>\n\t\t\t<MarkerOwner Version="1">\n\t\t\t\t<Markers ObjectRef="%s"/>'
           '\n\t\t\t</MarkerOwner>\n\t\t\t<Source ObjectRef="%s"/>\n\t\t\t<OutPoint>%d</OutPoint>%s\n\t\t\t<ClipID>%s</ClipID>'
           '\n\t\t</Clip>\n\t</VideoClip>' % (oid, CLIP_PROPS, ms['vmarkers'], ms['vsrc'], outp,
                                              '\n\t\t\t<InPoint>%d</InPoint>' % inp, uuid.uuid4()))
    return oid, xml


def make_use_audio(d, ms, inp, outp):
    oid = d.new_id()
    secs = []
    for ch in range(ms['nch']):
        sid = d.new_id()
        secs.append((sid, '\n\t<SecondaryContent ObjectID="%d" ClassID="f9d004b5-cb04-4e2f-af6f-64fadc2c4be9" Version="1">'
                          '\n\t\t<Content ObjectRef="%s"/>\n\t\t<ChannelIndex>%d</ChannelIndex>\n\t</SecondaryContent>' % (sid, ms['asrc'], ch)))
    sc = ''.join('\n\t\t\t<SecondaryContentItem Index="%d" ObjectRef="%d"/>' % (n, s[0]) for n, s in enumerate(secs))
    xml = ('\n\t<AudioClip ObjectID="%d" ClassID="b8830d03-de02-41ee-84ec-fe566dc70cd9" Version="8">\n\t\t<Clip Version="18">'
           '\n\t\t\t<Node Version="1">\n\t\t\t\t%s\n\t\t\t</Node>\n\t\t\t<MarkerOwner Version="1">\n\t\t\t\t<Markers ObjectRef="%s"/>'
           '\n\t\t\t</MarkerOwner>\n\t\t\t<Source ObjectRef="%s"/>\n\t\t\t<OutPoint>%d</OutPoint>%s\n\t\t\t<ClipID>%s</ClipID>'
           '\n\t\t</Clip>\n\t\t<SecondaryContents Version="1">%s\n\t\t</SecondaryContents>\n\t\t<AudioChannelLayout>%s</AudioChannelLayout>'
           '\n\t</AudioClip>' % (oid, CLIP_PROPS, ms['amarkers'], ms['asrc'], outp,
                                '\n\t\t\t<InPoint>%d</InPoint>' % inp, uuid.uuid4(), sc, ms['layout']))
    return oid, xml + ''.join(s[1] for s in secs)


def make_subclip(d, clip_oid, ms):
    oid = d.new_id()
    return oid, ('\n\t<SubClip ObjectID="%d" ClassID="e0c58dc9-dbdd-4166-aef7-5db7e3f22e84" Version="6">\n\t\t<Clip ObjectRef="%d"/>'
                 '\n\t\t<MasterClip ObjectURef="%s"/>\n\t\t<Name>%s</Name>\n\t\t<OrigChGrp>0</OrigChGrp>\n\t</SubClip>'
                 % (oid, clip_oid, ms['uid'], ms['name']))


def make_video_item(d, sub, chain, start, end, frame_rect):
    oid = d.new_id()
    node = d.node_id()
    st = ('\n\t\t\t\t<Start>%d</Start>' % start) if start else ''
    return oid, ('\n\t<VideoClipTrackItem ObjectID="%d" ClassID="368b0406-29e3-4923-9fcd-094fbf9a1089" Version="8">\n\t\t<ClipTrackItem Version="8">'
                 '\n\t\t\t<ComponentOwner Version="1">\n\t\t\t\t<Components ObjectRef="%d"/>\n\t\t\t</ComponentOwner>\n\t\t\t<TrackItem Version="4">'
                 '\n\t\t\t\t<Node Version="1">\n\t\t\t\t\t<ID>%d</ID>\n\t\t\t\t</Node>%s\n\t\t\t\t<End>%d</End>\n\t\t\t</TrackItem>'
                 '\n\t\t\t<SubClip ObjectRef="%d"/>\n\t\t</ClipTrackItem>\n\t\t<PixelAspectRatio>1,1</PixelAspectRatio>'
                 '\n\t\t<ToneMapSettings>{"peak":-1,"version":3}</ToneMapSettings>\n\t\t<FrameRect>%s</FrameRect>\n\t</VideoClipTrackItem>'
                 % (oid, chain, node, st, end, sub, frame_rect))


def make_audio_item(d, sub, chain, start, end):
    oid = d.new_id()
    node = d.node_id()
    st = ('\n\t\t\t\t<Start>%d</Start>' % start) if start else ''
    return oid, ('\n\t<AudioClipTrackItem ObjectID="%d" ClassID="064ec682-9ba6-11d5-af2d-9ca32c7d6164" Version="11">\n\t\t<ClipTrackItem Version="8">'
                 '\n\t\t\t<ComponentOwner Version="1">\n\t\t\t\t<Components ObjectRef="%d"/>\n\t\t\t</ComponentOwner>\n\t\t\t<TrackItem Version="4">'
                 '\n\t\t\t\t<Node Version="1">\n\t\t\t\t\t<ID>%d</ID>\n\t\t\t\t</Node>%s\n\t\t\t\t<End>%d</End>\n\t\t\t</TrackItem>'
                 '\n\t\t\t<SubClip ObjectRef="%d"/>\n\t\t</ClipTrackItem>\n\t\t<ID>%s</ID>'
                 '\n\t\t<PreRenderComponentChainHashVersion>1</PreRenderComponentChainHashVersion>\n\t</AudioClipTrackItem>'
                 % (oid, chain, node, st, end, sub, uuid.uuid4()))


def make_video_chain(d):
    oid = d.new_id()
    return oid, ('\n\t<VideoComponentChain ObjectID="%d" ClassID="0970e08a-f58f-4108-b29a-1a717b8e12e2" Version="3">'
                 '\n\t\t<DefaultMotion>true</DefaultMotion>\n\t\t<DefaultOpacity>true</DefaultOpacity>'
                 '\n\t\t<DefaultMotionComponentID>1</DefaultMotionComponentID>\n\t\t<DefaultOpacityComponentID>2</DefaultOpacityComponentID>'
                 '\n\t\t<ComponentChain Version="3">\n\t\t</ComponentChain>\n\t</VideoComponentChain>' % oid)


def make_audio_chain(d, ms):
    oid = d.new_id()
    if ms['nch'] == 1:
        return oid, ('\n\t<AudioComponentChain ObjectID="%d" ClassID="3cb131d1-d3c0-47ae-a19a-bdf75ea11674" Version="4">'
                     '\n\t\t<DefaultVol>true</DefaultVol>\n\t\t<DefaultVolumeComponentID>1</DefaultVolumeComponentID>'
                     '\n\t\t<ComponentChain Version="3">\n\t\t\t<Node Version="1">\n\t\t\t\t<Properties Version="1">'
                     '\n\t\t\t\t\t<MZ.ComponentChain.ActiveComponentID>1</MZ.ComponentChain.ActiveComponentID>'
                     '\n\t\t\t\t\t<MZ.ComponentChain.ActiveComponentParamIndex>4294967295</MZ.ComponentChain.ActiveComponentParamIndex>'
                     '\n\t\t\t\t</Properties>\n\t\t\t</Node>\n\t\t</ComponentChain>\n\t\t<AudioChannelLayout>%s</AudioChannelLayout>'
                     '\n\t</AudioComponentChain>' % (oid, ms['layout']))  # mono variant: UNVERIFIED
    return oid, ('\n\t<AudioComponentChain ObjectID="%d" ClassID="3cb131d1-d3c0-47ae-a19a-bdf75ea11674" Version="4">'
                 '\n\t\t<DefaultVol>true</DefaultVol>\n\t\t<DefaultVolumeComponentID>1</DefaultVolumeComponentID>'
                 '\n\t\t<DefaultChannelVolumeComponentID>2</DefaultChannelVolumeComponentID>'
                 '\n\t\t<ComponentChain Version="3">\n\t\t\t<Node Version="1">\n\t\t\t\t<Properties Version="1">'
                 '\n\t\t\t\t\t<MZ.ComponentChain.ActiveComponentID>1</MZ.ComponentChain.ActiveComponentID>'
                 '\n\t\t\t\t\t<MZ.ComponentChain.ActiveComponentParamIndex>4294967295</MZ.ComponentChain.ActiveComponentParamIndex>'
                 '\n\t\t\t\t</Properties>\n\t\t\t</Node>\n\t\t</ComponentChain>\n\t\t<AudioChannelLayout>%s</AudioChannelLayout>'
                 '\n\t\t<ChannelType>1</ChannelType>\n\t</AudioComponentChain>' % (oid, ms['layout']))


def op_place(d, master, start_s, vtrack=0, atrack=0, in_s=0.0, out_s=None, seqname=None):
    seq = d.seq(seqname)
    frame = d.frame_ticks(seq)
    ms = master_streams(d, master)
    tr = d.seq_tracks(seq)
    dur = ms.get('vdur') or ms.get('adur')
    inp = snap(int(in_s * TPS), frame)
    outp = snap(int(out_s * TPS), frame) if out_s is not None else dur
    length = outp - inp
    start = snap(int(start_s * TPS), frame)
    end = start + length
    fr = re.search(r'<FrameRect>([^<]*)</FrameRect>', d.get(d.seq_group(seq, 'v'))).group(1)
    made = []
    items = {}
    xml = ''
    if ms['vclip']:
        cid, cx = make_use_video(d, ms, inp, outp)
        sid, sx = make_subclip(d, cid, ms)
        chid, chx = make_video_chain(d)
        vid, vx = make_video_item(d, sid, chid, start, end, fr)
        xml += cx + sx + chx + vx
        items['v'] = vid
    if ms['aclip']:
        cid, cx = make_use_audio(d, ms, inp, outp)
        sid, sx = make_subclip(d, cid, ms)
        chid, chx = make_audio_chain(d, ms)
        aid, ax = make_audio_item(d, sid, chid, start, end)
        xml += cx + sx + chx + ax
        items['a'] = aid
    d.append(xml)
    # track lists
    for typ, trk in (('v', vtrack), ('a', atrack)):
        if typ in items:
            tuid = tr[typ][trk]
            write_track_list(d, tuid, d.track_items(tuid) + [str(items[typ])])
    if len(items) == 2:
        lid = d.new_id()
        d.append(link_xml(lid, [items['v'], items['a']]))
        write_links(d, seq, seq_links(d, seq) + [str(lid)])
    refresh_seq_duration(d, seq)
    return 'placed %s at %.3fs, %.3fs long: items %s' % (ms['name'], start / TPS, length / TPS, items)


# --------------------------------------------------------------------------------- list
def op_list(d, seqname=None):
    for s in d.by_tag('Sequence'):
        nm = re.search(r'\n\t\t<Name>([^<]*)</Name>', d.get(s)).group(1)
        if seqname and nm != seqname:
            continue
        print('sequence %s (%s)' % (nm, s[:8]))
        tr = d.seq_tracks(s)
        for typ in ('v', 'a'):
            for n, t in enumerate(tr[typ]):
                its = d.track_items(t)
                if not its:
                    continue
                print('  %s%d track %s' % (typ.upper(), n + 1, t[:8]))
                for i in its:
                    f = d.info_line(i) if hasattr(d, 'info_line') else None
                    inf = d.item_info(i)
                    print('    %s %s  %.3f-%.3f  src %.3f-%.3f  %s  links %s' % (
                        i, inf['tag'].replace('ClipTrackItem', ''), inf['start'] / TPS, inf['end'] / TPS,
                        inf['inp'] / TPS, inf['outp'] / TPS, inf['name'], [x for x in d.partners(i)]))


# --------------------------------------------------------------------------------- main
def finish(d, inp, out, msg):
    chk = fx.check_refs(d.t)
    if chk['dangling_refs'] or chk['hashes_without_carrier']:
        raise SystemExit('refuse to write: %s' % chk)
    if os.path.exists(out):
        raise SystemExit('OUT exists: %s' % out)
    fx.save(d.t, out)
    print('%s -> %s | dangling refs %d' % (msg, out, chk['dangling_refs']))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
    ap.add_argument('op')
    ap.add_argument('inp')
    ap.add_argument('out', nargs='?')
    ap.add_argument('--seq')
    ap.add_argument('--master')
    ap.add_argument('--start', type=float, default=0.0)
    ap.add_argument('--vtrack', type=int, default=0)
    ap.add_argument('--atrack', type=int, default=0)
    ap.add_argument('--in', dest='in_s', type=float, default=0.0)
    ap.add_argument('--out-s', dest='out_s', type=float)
    ap.add_argument('--clip', action='append')
    a, rest = ap.parse_known_args()
    d = Doc(fx.load(a.inp))
    if a.op == 'list':
        return op_list(d, a.seq)
    if not a.out:
        raise SystemExit('OUT required')
    if a.op == 'place':
        msg = op_place(d, a.master, a.start, a.vtrack, a.atrack, a.in_s, a.out_s, a.seq)
    else:
        from c2b_cut_editing_ops import run
        msg = run(d, a, rest)
    finish(d, a.inp, a.out, msg)


if __name__ == '__main__':
    main()
