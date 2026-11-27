#!/usr/bin/env python3
"""Sequence audio settings and Bars and Tone, edited as text (bytes not touched stay as they are).

    python3 c2a_sequences_tracks_audio.py channel-type IN OUT --seq NAME --type mono|stereo|5.1|multichannel
    python3 c2a_sequences_tracks_audio.py sample-rate  IN OUT --seq NAME --hz N
    python3 c2a_sequences_tracks_audio.py bars-tone    IN OUT [--seconds S]

OUT must not exist; IN is never written. Every write runs fxcodec.check_refs and refuses on a dangling ref.
channel-type: master AudioMixTrack ChannelType (0 mono, 2 5.1, 3 multichannel; stereo = element absent), every audio
track's Panner replaced (and its Balance-style params), every audio track gets a new ObjectUID, GUID and numeric ID
(NextTrackID raised by the track count), as Premiere does. Mono also changes the sequence's master clip (see op).
sample-rate: reuses c2a_sequences_tracks.op_set_audio_rate (not edited here).
bars-tone: clones the Bars and Tone item objects captured from Premiere (c2a_sequences_tracks_audio_templates.json)
into the project's root bin.
"""
import json, os, re, sys, uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fxcodec as fx
import c2a_sequences_tracks as c2a

TYPES = {'stereo': 1, 'mono': 0, '5.1': 2, 'multichannel': 3}
PAN_CLASS = {
    'stereo': ('StereoToStereoPanProcessor', '7bf86a01-efbe-11d5-abc4-c1ce2b1e9090', '1'),
    'mono': ('StereoToMonoPanProcessor', '5b61de81-eef0-11d5-abc4-c1cf9c9e1f30', '1'),
    '5.1': ('StereoTo51PanProcessor', '52454000-efca-11d5-abc4-c1cf8f1e2ca0', '1'),
    'multichannel': ('StereoTo16ChannelPanProcessor', '1a356806-5dc5-4e2f-914c-d8353e1a6581', '2'),
}
PARAMS = {'stereo': ['Balance'], 'mono': [], '5.1': ['Left-Right', 'Front-Rear', 'Center', 'LFE'], 'multichannel': ['Balance']}
PARAM_CLASS = 'a714635e-a628-4b27-9d59-77eba47dbc1a'


def param_xml(oid, name):
    if name in ('Center', 'LFE'):
        units = '%' if name == 'Center' else 'dB'
        return ('\n\t<AudioComponentParam ObjectID="%s" ClassID="%s" Version="10">\n'
                '\t\t<StartKeyframe>-91445760000000000,0.,0,0,0,0,0,0</StartKeyframe>\n\t\t<CurrentValue>0</CurrentValue>\n'
                '\t\t<Name>%s</Name>\n\t\t<UnitsString>%s</UnitsString>\n\t</AudioComponentParam>' % (oid, PARAM_CLASS, name, units))
    return ('\n\t<AudioComponentParam ObjectID="%s" ClassID="%s" Version="10">\n'
            '\t\t<StartKeyframe>-91445760000000000,0.5,0,0,0,0,0,0</StartKeyframe>\n\t\t<CurrentValue>0.5</CurrentValue>\n'
            '\t\t<Name>%s</Name>\n\t\t<IsInverted>true</IsInverted>\n\t</AudioComponentParam>' % (oid, PARAM_CLASS, name))


def labels(lst):
    return '[' + ','.join('{"channellabel":%d}' % x for x in lst) + ']'


def panner_xml(oid, typ, param_ids, frame_rate):
    tag, cid, ver = PAN_CLASS[typ]
    if param_ids:
        params = '<Params Version="1">' + ''.join('\n\t\t\t\t\t\t<Param Index="%d" ObjectRef="%s"/>' % (i, p) for i, p in enumerate(param_ids)) + '\n\t\t\t\t\t</Params>\n\t\t\t\t\t'
    else:
        params = ''
    out = {'stereo': None, 'mono': labels([0]), '5.1': labels([100, 101, 102, 103, 104, 105]),
           'multichannel': labels([0] * 32)}[typ]

    def comp(ind):
        t = ('<PanProcessor Version="3">\n<AudioComponent Version="3">\n<Component Version="7">\n%s'
             '<ID>4294967280</ID>\n</Component>\n<FrameRate>%s</FrameRate>\n'
             '<AudioChannelLayout>[{"channellabel":100},{"channellabel":101}]</AudioChannelLayout>\n<ChannelType>1</ChannelType>\n'
             '<AudioComponentType>0</AudioComponentType>\n</AudioComponent>\n%s</PanProcessor>')
        return t
    # build with explicit indentation, same as Premiere writes it
    def pp(base):
        i = '\t' * base
        s = i + '<PanProcessor Version="3">\n' + i + '\t<AudioComponent Version="3">\n' + i + '\t\t<Component Version="7">\n'
        if param_ids:
            s += i + '\t\t\t<Params Version="1">\n' + ''.join(i + '\t\t\t\t<Param Index="%d" ObjectRef="%s"/>\n' % (k, p) for k, p in enumerate(param_ids)) + i + '\t\t\t</Params>\n'
        s += i + '\t\t\t<ID>4294967280</ID>\n' + i + '\t\t</Component>\n'
        s += i + '\t\t<FrameRate>%s</FrameRate>\n' % frame_rate
        s += i + '\t\t<AudioChannelLayout>[{"channellabel":100},{"channellabel":101}]</AudioChannelLayout>\n'
        s += i + '\t\t<ChannelType>1</ChannelType>\n' + i + '\t\t<AudioComponentType>0</AudioComponentType>\n' + i + '\t</AudioComponent>\n'
        if out:
            s += i + '\t<OutputAudioChannelLayout>%s</OutputAudioChannelLayout>\n' % out
        s += i + '</PanProcessor>\n'
        return s
    if typ == 'multichannel':
        body = '\t\t<DirectPanProcessor Version="2">\n' + pp(3) + '\t\t\t<Matrix>[[0,[0]],[1,[1]]]</Matrix>\n\t\t</DirectPanProcessor>\n'
    else:
        body = pp(2)
    return '\n\t<%s ObjectID="%s" ClassID="%s" Version="%s">\n%s\t</%s>' % (tag, oid, cid, ver, body, tag)


def cur_type(doc, mix):
    m = re.search(r'<ChannelType>(\d+)</ChannelType>\s*<SubType>', doc.body(mix))
    n = int(m.group(1)) if m else 1
    return {v: k for k, v in TYPES.items()}.get(n, 'stereo')


def op_channel_type(doc, a):
    typ = a['type']
    if typ not in TYPES:
        raise SystemExit('--type mono|stereo|5.1|multichannel')
    seq = doc.seq(a.get('seq'))
    grp = doc.group(seq, 'audio')
    mix = re.search(r'<MasterTrack ObjectRef="(\d+)"/>', doc.body(grp)).group(1)
    old = cur_type(doc, mix)
    if old == typ:
        return 'sequence already %s: nothing written' % typ
    tracks = doc.tracks(seq, 'audio')
    nxt = int(re.search(r'<NextTrackID>(\d+)</NextTrackID>', doc.body(grp)).group(1))
    # master ChannelType
    def fm(b):
        b = re.sub(r'\n\t*<ChannelType>\d+</ChannelType>(?=\s*<SubType>)', '', b)
        if typ != 'stereo':
            b = re.sub(r'(<ID>[^<]*</ID>)(\s*)(<SubType>)', lambda m: '%s%s<ChannelType>%d</ChannelType>%s%s' % (m.group(1), m.group(2), TYPES[typ], m.group(2), m.group(3)), b, count=1)
        return b
    doc.sub(mix, fm)
    rename = {}
    for i, u in enumerate(tracks):
        b = doc.body(u)
        pid = re.search(r'<Panner ObjectRef="(\d+)"/>', b).group(1)
        pb = doc.body(pid)
        fr = re.search(r'<FrameRate>(\d+)</FrameRate>', pb).group(1)
        old_params = re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"/>', pb)
        want = PARAMS[typ]
        new_ids, extra = [], ''
        nid = doc.next_oid()
        for k, name in enumerate(want):
            if k < len(old_params):
                pidk = old_params[k]
                if k == 0 or name in ('Balance',):
                    pass
                new_ids.append(pidk)
                doc.sub(pidk, lambda pb_, name=name: re.sub(r'<Name>[^<]*</Name>', '<Name>%s</Name>' % name, pb_))
            else:
                doc.append(param_xml(nid, name)); new_ids.append(str(nid)); nid += 1
        for dead in old_params[len(want):]:
            m = doc.find(dead); doc.t = doc.t[:m.start()] + doc.t[m.end():]
        doc.sub(pid, lambda pb_: panner_xml(pid, typ, new_ids, fr)[:])
        # panner object replaced wholesale (the match keeps its leading newline)
        # track: new numeric ID, new GUID, no CM.KeyframeMode, new ObjectUID
        newuid = str(uuid.uuid4())
        rename[u] = newuid
        def ft(b, n=nxt + i):
            b = re.sub(r'\n\t*<CM\.KeyframeMode>[^<]*</CM\.KeyframeMode>', '', b)
            b = re.sub(r'(<MediaType>[^<]*</MediaType>\s*<Index>\d+</Index>\s*)<ID>\d+</ID>', lambda m: m.group(1) + '<ID>%d</ID>' % n, b, count=1)
            b = re.sub(r'(<Panner ObjectRef="\d+"/>\s*)<ID>[0-9a-f-]{36}</ID>', lambda m: m.group(1) + '<ID>%s</ID>' % uuid.uuid4(), b, count=1)
            return b
        doc.sub(u, ft)
    doc.sub(grp, lambda b: re.sub(r'<NextTrackID>\d+</NextTrackID>', '<NextTrackID>%d</NextTrackID>' % (nxt + len(tracks)), b))
    for o, n in rename.items():
        doc.t = doc.t.replace(o, n)
    msg = 'channel type %s -> %s on %d audio tracks (master ChannelType, panners, track IDs %d..%d)' % (old, typ, len(tracks), nxt, nxt + len(tracks) - 1)
    if typ == 'mono' or old == 'mono':
        msg += mono_master(doc, seq, typ)
    return msg


def mono_master(doc, seq, typ):
    """the sequence's own master AudioClip: mono = one channel (layout [{0}], second SecondaryContent removed);
    leaving mono restores the stereo layout and a second SecondaryContent (ChannelIndex 1). Verified for stereo -> mono
    against a Premiere-made file; the way back is unverified."""
    srcs = [m.group(3) for m in c2a.TOP.finditer(doc.t) if m.group(1) == 'AudioSequenceSource' and ('ObjectURef="%s"' % seq) in m.group(0)]
    clips = [m.group(3) for m in c2a.TOP.finditer(doc.t) if m.group(1) == 'AudioClip' and any(('<Source ObjectRef="%s"/>' % s_) in m.group(0) for s_ in srcs)]
    if len(clips) != 1:
        return ' | master AudioClip not found (%d): not changed' % len(clips)
    ck = clips[0]
    items = re.findall(r'<SecondaryContentItem Index="(\d+)" ObjectRef="(\d+)"/>', doc.body(ck))
    if typ == 'mono':
        if len(items) < 2:
            return ''
        dead = items[1][1]
        doc.sub(ck, lambda b: re.sub(r'\n\t*<SecondaryContentItem Index="1" ObjectRef="\d+"/>', '', b).replace(
            '<AudioChannelLayout>[{"channellabel":100},{"channellabel":101}]</AudioChannelLayout>', '<AudioChannelLayout>[{"channellabel":0}]</AudioChannelLayout>'))
        m = doc.find(dead); doc.t = doc.t[:m.start()] + doc.t[m.end():]
        return ' | master clip: one channel'
    if len(items) >= 2:
        return ''
    first = doc.body(items[0][1])
    content = re.search(r'<Content ObjectRef="(\d+)"/>', first).group(1)
    nid = doc.next_oid()
    doc.append('\n\t<SecondaryContent ObjectID="%d" ClassID="f9d004b5-cb04-4e2f-af6f-64fadc2c4be9" Version="1">\n\t\t<Content ObjectRef="%s"/>\n\t\t<ChannelIndex>1</ChannelIndex>\n\t</SecondaryContent>' % (nid, content))
    doc.sub(ck, lambda b: b.replace('</SecondaryContents>', '\t<SecondaryContentItem Index="1" ObjectRef="%d"/>\n\t\t</SecondaryContents>' % nid, 1).replace(
        '<AudioChannelLayout>[{"channellabel":0}]</AudioChannelLayout>', '<AudioChannelLayout>[{"channellabel":100},{"channellabel":101}]</AudioChannelLayout>'))
    return ' | master clip: two channels'


def op_sample_rate(doc, a):
    return c2a.op_set_audio_rate(doc, {'seq': a.get('seq'), 'rate': a['hz']})


def op_bars_tone(doc, a):
    tpl = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'c2a_sequences_tracks_audio_templates.json')))
    objs, root = tpl['objects'], tpl['root']
    # the root bin (RootProjectItem) takes the new item
    rb = [m for m in c2a.TOP.finditer(doc.t) if m.group(1) == 'RootProjectItem']
    if len(rb) != 1:
        raise SystemExit('expected one RootProjectItem')
    rk = rb[0].group(3)
    nid = doc.next_oid()
    mp = {}
    for x in objs:
        m = re.match(r'\n\t<(\w+) (ObjectID|ObjectUID)="([^"]+)"', x)
        if m.group(2) == 'ObjectID':
            mp[m.group(3)] = str(nid); nid += 1
        else:
            mp[m.group(3)] = str(uuid.uuid4())
    out = []
    for x in objs:
        x = re.sub(r'(Object(?:U)?(?:ID|Ref))="([^"]+)"', lambda m: '%s="%s"' % (m.group(1), mp.get(m.group(2), m.group(2))), x)
        x = re.sub(r'(<ClipID>)[0-9a-f-]{36}(</ClipID>)', lambda m: m.group(1) + str(uuid.uuid4()) + m.group(2), x)
        out.append(x)
    text = ''.join(out)
    new_uid = mp[root]
    # project-wide item id and position in the root bin
    pid = re.search(r'<NextID>(\d+)</NextID>', doc.t)
    item_id = int(pid.group(1))
    doc.t = doc.t.replace(pid.group(0), '<NextID>%d</NextID>' % (item_id + 1), 1)
    items = re.findall(r'<Item Index="(\d+)" ObjectURef="[^"]+"/>', doc.body(rk))
    pos = len(items)
    text = re.sub(r'(<project\.icon\.view\.grid\.order>)\d+(</project\.icon\.view\.grid\.order>)', lambda m: m.group(1) + str(pos) + m.group(2), text, count=1)
    text = re.sub(r'(<Node Version="1">.*?)<ID>\d+</ID>', lambda m: m.group(1) + '<ID>%d</ID>' % item_id, text, count=1, flags=re.S)
    if a.get('seconds') is not None:
        fr = 8475667200  # ticks per frame, 29.97
        ticks = round(float(a['seconds']) * 254016000000 / fr) * fr
        text = re.sub(r'<OutPoint>\d+</OutPoint>', '<OutPoint>%d</OutPoint>' % ticks, text)
    doc.append(text)
    doc.sub(rk, lambda b: b.replace('\n\t\t\t</Items>', '\n\t\t\t\t<Item Index="%d" ObjectURef="%s"/>\n\t\t\t</Items>' % (pos, new_uid), 1))
    return 'Bars and Tone added to the root bin at index %d (item id %d, %d objects%s)' % (pos, item_id, len(objs), ', %s s' % a['seconds'] if a.get('seconds') is not None else ', default 149 frames 29.97')


OPS = {'channel-type': op_channel_type, 'sample-rate': op_sample_rate, 'bars-tone': op_bars_tone}


def main(argv):
    if len(argv) < 3 or argv[0] not in OPS:
        print(__doc__); return 2
    op, src, dst = argv[:3]
    if os.path.exists(dst):
        raise SystemExit('OUT exists: ' + dst)
    a = c2a.parse(argv[3:])
    d = c2a.Doc(fx.load(src))
    msg = OPS[op](d, a)
    chk = fx.check_refs(d.t)
    if chk['dangling_refs'] or chk['hashes_without_carrier']:
        raise SystemExit('refusing to write: %s' % chk)
    fx.save(d.t, dst)
    print(msg, '| refs', chk)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
