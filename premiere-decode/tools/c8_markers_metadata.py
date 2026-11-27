#!/usr/bin/env python3
"""Markers (sequence, project item/source clip), colour labels and metadata by file. Python 3 stdlib only.

    c8_markers_metadata.py list IN.prproj
    c8_markers_metadata.py add-marker IN OUT (--seq NAME|UID | --item NAME) --time SEC --name N
            [--comment C] [--color 0..7 | --argb N] [--type Comment|Chapter|Segmentation|WebLink|FlashCuePoint]
            [--duration SEC] [--guid G] [--fps 25] [--keep-version]
    c8_markers_metadata.py update-marker IN OUT --guid G [--name N] [--comment C] [--color I|--argb N]
            [--type T] [--time SEC] [--duration SEC] [--fps F]
    c8_markers_metadata.py delete-marker IN OUT --guid G
    c8_markers_metadata.py clip-label IN OUT --track-item OID --index 0..15     (one timeline use only)
    c8_markers_metadata.py log-note IN OUT --item NAME --text T     (project-panel Log Note)
    c8_markers_metadata.py color-label IN OUT --item NAME --index 0..15      (see areas/c8_markers_metadata.md)

Edits the decompressed XML as text; bytes not touched stay as they are. OUT must not exist.
--item NAME = the project item (source clip) NAME or the ClipProjectItem ObjectUID; the marker goes on the
Markers object of the video MasterClip's clip (the one Premiere shows as source markers).
"""
import argparse, gzip, json, os, random, re, sys, uuid

TICKS = 254016000000
# colour index (add_marker color / color_index) -> 32-bit number in mCuePointList (ABGR packed, A = ff). Premiere-made.
COLORS = [4281828977, 4281740498, 4289825711, 4280578025, 4281049552, 4294967295, 4294741314, 4292277273]
COLOR_NAMES = ['Green', 'Red', 'Purple', 'Orange', 'Yellow', 'White', 'Blue', 'Cyan']
TYPES = ['Comment', 'Chapter', 'Segmentation', 'WebLink', 'FlashCuePoint']


def load(p):
    return gzip.open(p).read().decode('utf-8')


def save(t, p):
    if os.path.exists(p):
        sys.exit('refuse: %s exists' % p)
    open(p, 'wb').write(gzip.compress(t.encode('utf-8'), mtime=0))


def max_oid(t):
    return max(int(x) for x in re.findall(r'\n\t<\w+ ObjectID="(\d+)"', t))


def check_refs(t):
    ids = set(re.findall(r'ObjectID="(\d+)"', t)); uids = set(re.findall(r'ObjectUID="([^"]+)"', t))
    bad = [r for r in re.findall(r'ObjectRef="(\d+)"', t) if r not in ids]
    bad += [r for r in re.findall(r'ObjectURef="([^"]+)"', t) if r not in uids]
    return len(bad)


def obj_span(t, oid):
    m = re.search(r'\n\t<(\w+) ObjectID="%s"[^>]*?(/>|>.*?\n\t</\1>)' % oid, t, re.S)
    if not m:
        raise KeyError(oid)
    return m


def uobj_span(t, uid):
    m = re.search(r'\n\t<(\w+) ObjectUID="%s"[^>]*>.*?\n\t</\1>' % re.escape(uid), t, re.S)
    if not m:
        raise KeyError(uid)
    return m


def dva(d):
    """DVAMarker element text. Keys alphabetical as Premiere writes them."""
    s = json.dumps({'DVAMarker': d}, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def parse_dva(text):
    s = text.replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')
    return json.loads(s)['DVAMarker']


def color_of(d):
    for c in d.get('mCuePointList', []):
        if c.get('mKey', '').startswith('keywordExtDVAv1_'):
            return json.loads(c['mValue']).get('color')


def build_dva(guid, name, comment, start, dur, mtype, argb, key=None):
    d = {'mComment': comment, 'mCuePointList': [{'mKey': 'keywordExtDVAv1_' + (key or str(uuid.uuid4())),
                                                 'mValue': json.dumps({'color': argb}, separators=(',', ':'))}],
         'mMarkerID': guid, 'mName': name, 'mStartTime': {'ticks': start}, 'mType': mtype}
    if dur:
        d['mDuration'] = {'ticks': dur}
    return d


def snap(sec, fps):
    """seconds -> ticks, rounded to a frame when fps is given (Premiere stores frame-snapped times)."""
    if fps:
        frame = TICKS / float(fps)
        return int(round(int(sec * fps + 0.5) * frame))
    return int(round(sec * TICKS))


def owners(t):
    """[(label, Markers ObjectID or None, container)] for every sequence and every video clip of a master clip."""
    out = []
    for m in re.finditer(r'\n\t<Sequence ObjectUID="([^"]+)".*?\n\t</Sequence>', t, re.S):
        nm = re.search(r'<Name>([^<]*)</Name>', m.group(0))
        mo = re.search(r'<MarkerOwner Version="1">\s*<Markers ObjectRef="(\d+)"', m.group(0))
        out.append(('seq:%s' % (nm.group(1) if nm else m.group(1)), mo.group(1) if mo else None, m.group(1)))
    for m in re.finditer(r'\n\t<VideoClip ObjectID="(\d+)".*?\n\t</VideoClip>', t, re.S):
        mo = re.search(r'<MarkerOwner Version="1">\s*<Markers ObjectRef="(\d+)"', m.group(0))
        if mo:
            out.append(('videoclip:%s' % m.group(1), mo.group(1), None))
    return out


def markers_of(t, mid):
    m = obj_span(t, mid).group(0)
    res = []
    for g, r in re.findall(r'<First>([^<]+)</First>\s*<Second ObjectRef="(\d+)"/>', m):
        mk = obj_span(t, r).group(0)
        d = parse_dva(re.search(r'<DVAMarker>(.*?)</DVAMarker>', mk, re.S).group(1))
        res.append((g, r, d))
    return res


def cmd_list(a):
    t = load(a.IN)
    for label, mid, _ in owners(t):
        if not mid:
            print(label, 'no MarkerOwner'); continue
        for g, r, d in markers_of(t, mid):
            print(label, 'Markers', mid, 'Marker', r, g, d['mType'], repr(d['mName']), repr(d['mComment']),
                  d['mStartTime']['ticks'], d.get('mDuration', {}).get('ticks', '-'), color_of(d))


def rewrite_list(t, mid, entries):
    """Replace the <Markers Version="1"> list of Markers object mid by entries [(guid, oid)] sorted by guid.
    An empty list removes the list element (as in a Markers object without markers)."""
    m = obj_span(t, mid)
    body = m.group(0)
    body = re.sub(r'\n\t\t<Markers Version="1">.*?\n\t\t</Markers>', '', body, count=1, flags=re.S)
    if entries:
        lst = '\n\t\t<Markers Version="1">' + ''.join(
            '\n\t\t\t<Marker Version="1" Index="%d">\n\t\t\t\t<First>%s</First>\n\t\t\t\t<Second ObjectRef="%s"/>\n\t\t\t</Marker>'
            % (i, g, o) for i, (g, o) in enumerate(sorted(entries))) + '\n\t\t</Markers>'
        k = body.index('\n\t\t<ByGUID>')
        body = body[:k] + lst + body[k:]
    return t[:m.start()] + body + t[m.end():]


def marker_object(oid, d):
    return ('\n\t<Marker ObjectID="%d" ClassID="a45508e0-3ff7-4d04-90a7-2e0dfff4c910" Version="3">\n'
            '\t\t<DVAMarker>%s</DVAMarker>\n\t</Marker>' % (oid, dva(d)))


def append_objs(t, xml):
    i = t.rindex('\n</PremiereData>')
    return t[:i] + xml + t[i:]


def new_markers_object(oid):
    return ('\n\t<Markers ObjectID="%d" ClassID="bee50706-b524-416c-9f03-b596ce5f6866" Version="4">\n'
            '\t\t<ByGUID>byGUID</ByGUID>\n\t\t<LastMetadataState>00000000-0000-0000-0000-000000000000</LastMetadataState>\n'
            '\t\t<LastContentState>00000000-0000-0000-0000-000000000000</LastContentState>\n\t</Markers>' % oid)


def seq_fps(t, suid):
    s = uobj_span(t, suid).group(0)
    m = re.search(r'<VideoTrackGroup ObjectRef="(\d+)"', s) or re.search(r'<TrackGroups.*?ObjectRef="(\d+)"', s, re.S)
    return None


def find_owner(t, a):
    """returns (t, Markers ObjectID, MasterClip uid or None). Creates the sequence's MarkerOwner/Markers when missing."""
    if a.seq:
        for m in re.finditer(r'\n\t<Sequence ObjectUID="([^"]+)".*?\n\t</Sequence>', t, re.S):
            nm = re.search(r'<Name>([^<]*)</Name>', m.group(0))
            if a.seq in (m.group(1), nm.group(1) if nm else None):
                mo = re.search(r'<MarkerOwner Version="1">\s*<Markers ObjectRef="(\d+)"', m.group(0))
                if mo:
                    return t, mo.group(1)
                new = max_oid(t) + 1
                body = m.group(0)
                k = body.index('\n\t\t<PersistentGroupContainer')
                body = body[:k] + '\n\t\t<MarkerOwner Version="1">\n\t\t\t<Markers ObjectRef="%d"/>\n\t\t</MarkerOwner>' % new + body[k:]
                t = t[:m.start()] + body + t[m.end():]
                return append_objs(t, new_markers_object(new)), str(new)
        sys.exit('sequence not found: %s' % a.seq)
    # project item: ClipProjectItem (Name or uid) -> MasterClip -> Clips -> video clip -> MarkerOwner
    for m in re.finditer(r'\n\t<ClipProjectItem ObjectUID="([^"]+)".*?\n\t</ClipProjectItem>', t, re.S):
        nm = re.search(r'<Name>([^<]*)</Name>', m.group(0))
        if a.item in (m.group(1), nm.group(1) if nm else None):
            mc = re.search(r'<MasterClip ObjectURef="([^"]+)"', m.group(0)).group(1)
            mcs = uobj_span(t, mc).group(0)
            for r in re.findall(r'<Clip Index="\d+" ObjectRef="(\d+)"', mcs):
                c = obj_span(t, r).group(0)
                if c.lstrip().startswith('<VideoClip'):
                    mo = re.search(r'<MarkerOwner Version="1">\s*<Markers ObjectRef="(\d+)"', c)
                    if mo:
                        return t, mo.group(1)
            # audio-only item: first clip
            c = obj_span(t, re.findall(r'<Clip Index="\d+" ObjectRef="(\d+)"', mcs)[0]).group(0)
            return t, re.search(r'<MarkerOwner Version="1">\s*<Markers ObjectRef="(\d+)"', c).group(1)
    sys.exit('project item not found: %s' % a.item)


def master_bump(t, a, mid):
    """raise MasterClipChangeVersion of the MasterClip that owns this Markers object (Premiere does on every marker add).
    For a sequence the MasterClip is the one of the sequence's ClipProjectItem."""
    return t


def pick_color(a, default=0):
    if a.argb is not None:
        return a.argb
    c = default if a.color is None else a.color
    if not 0 <= c <= 7:
        sys.exit('color index 0..7')
    return COLORS[c]


def cmd_add(a):
    t = load(a.IN)
    if a.type not in TYPES:
        sys.exit('type one of %s' % TYPES)
    t, mid = find_owner(t, a)
    guid = a.guid or str(uuid.uuid4())
    start = snap(a.time, a.fps); dur = snap(a.duration, a.fps) if a.duration else 0
    d = build_dva(guid, a.name, a.comment, start, dur, a.type, pick_color(a))
    oid = max_oid(t) + 1
    cur = [(g, r) for g, r, _ in markers_of(t, mid)]
    t = rewrite_list(t, mid, cur + [(guid, str(oid))])
    t = append_objs(t, marker_object(oid, d))
    assert check_refs(t) == 0, 'dangling refs'
    save(t, a.OUT)
    print('added marker %s (%s %r at %d ticks, dur %d) to Markers %s; refs ok' % (guid, a.type, a.name, start, dur, mid))


def cmd_update(a):
    t = load(a.IN)
    for label, mid, _ in owners(t):
        if not mid:
            continue
        for g, r, d in markers_of(t, mid):
            if g == a.guid:
                if a.name is not None: d['mName'] = a.name
                if a.comment is not None: d['mComment'] = a.comment
                if a.type is not None: d['mType'] = a.type
                if a.time is not None: d['mStartTime'] = {'ticks': snap(a.time, a.fps)}
                if a.duration is not None:
                    if a.duration: d['mDuration'] = {'ticks': snap(a.duration, a.fps)}
                    else: d.pop('mDuration', None)
                if a.color is not None or a.argb is not None:
                    for c in d['mCuePointList']:
                        if c['mKey'].startswith('keywordExtDVAv1_'):
                            c['mValue'] = json.dumps({'color': pick_color(a)}, separators=(',', ':'))
                m = obj_span(t, r)
                body = re.sub(r'<DVAMarker>.*?</DVAMarker>', lambda _m: '<DVAMarker>%s</DVAMarker>' % dva(d), m.group(0), flags=re.S)
                t = t[:m.start()] + body + t[m.end():]
                save(t, a.OUT)
                print('updated marker %s in Markers %s (%s)' % (a.guid, mid, label)); return
    sys.exit('guid not found')


def cmd_delete(a):
    t = load(a.IN)
    for label, mid, _ in owners(t):
        if not mid:
            continue
        ms = markers_of(t, mid)
        if any(g == a.guid for g, _, _ in ms):
            oid = [r for g, r, _ in ms if g == a.guid][0]
            t = rewrite_list(t, mid, [(g, r) for g, r, _ in ms if g != a.guid])
            m = obj_span(t, oid); t = t[:m.start()] + t[m.end():]
            assert check_refs(t) == 0
            save(t, a.OUT)
            print('deleted marker %s from Markers %s (%s); %d left' % (a.guid, mid, label, len(ms) - 1)); return
    sys.exit('guid not found')


def cmd_label(a):
    """Colour label of a project item: ClipProjectItem Column.PropertyText.Label and asl.clip.label.name of every clip of its
    MasterClip, value 'BE.Prefs.LabelColors.<index>' (index 0..15). asl.clip.label.color (cached RGB number) is left as is,
    as Premiere's own set_color_label does."""
    if not 0 <= a.index <= 15:
        sys.exit('label index 0..15')
    t = load(a.IN); name = 'BE.Prefs.LabelColors.%d' % a.index; n = 0
    for m in re.finditer(r'\n\t<ClipProjectItem ObjectUID="([^"]+)".*?\n\t</ClipProjectItem>', t, re.S):
        nm = re.search(r'<Name>([^<]*)</Name>', m.group(0))
        if a.item in (m.group(1), nm.group(1) if nm else None):
            body = re.sub(r'(<Column\.PropertyText\.Label>)[^<]*(</)', r'\g<1>%s\g<2>' % name, m.group(0))
            if body == m.group(0) and name not in m.group(0):
                body = body.replace('<Properties Version="1">', '<Properties Version="1">\n\t\t\t\t<Column.PropertyText.Label>%s</Column.PropertyText.Label>' % name, 1)
            t = t[:m.start()] + body + t[m.end():]
            mc = re.search(r'<MasterClip ObjectURef="([^"]+)"', m.group(0)).group(1)
            for r in re.findall(r'<Clip Index="\d+" ObjectRef="(\d+)"', uobj_span(t, mc).group(0)):
                c = obj_span(t, r)
                b2 = re.sub(r'(<asl\.clip\.label\.name>)[^<]*(</)', r'\g<1>%s\g<2>' % name, c.group(0))
                t = t[:c.start()] + b2 + t[c.end():]; n += 1
            assert check_refs(t) == 0
            save(t, a.OUT)
            print('label %s on item %s (%d clips)' % (name, a.item, n)); return
    sys.exit('project item not found')


def cmd_lognote(a):
    """Project-panel Log Note of a project item (set_metadata Column.Intrinsic.LogNote): <LogNote> in the ClipLoggingInfo of the
    item's MasterClip, right after <ClipName>. Premiere also raises MasterClipChangeVersion by 1 (done here)."""
    t = load(a.IN)
    for m in re.finditer(r'\n\t<ClipProjectItem ObjectUID="([^"]+)".*?\n\t</ClipProjectItem>', t, re.S):
        nm = re.search(r'<Name>([^<]*)</Name>', m.group(0))
        if a.item in (m.group(1), nm.group(1) if nm else None):
            mc = re.search(r'<MasterClip ObjectURef="([^"]+)"', m.group(0)).group(1)
            ms = uobj_span(t, mc); body = ms.group(0)
            lid = re.search(r'<LoggingInfo ObjectRef="(\d+)"', body).group(1)
            body = re.sub(r'(<MasterClipChangeVersion>)(\d+)(<)', lambda x: x.group(1) + str(int(x.group(2)) + 1) + x.group(3), body, count=1)
            t = t[:ms.start()] + body + t[ms.end():]
            c = obj_span(t, lid); b = c.group(0)
            esc = a.text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            if '<LogNote>' in b:
                b = re.sub(r'<LogNote>[^<]*</LogNote>', lambda x: '<LogNote>%s</LogNote>' % esc, b, count=1)
            else:
                b = re.sub(r'(</ClipName>)', lambda x: x.group(1) + '\n\t\t<LogNote>%s</LogNote>' % esc, b, count=1)
            t = t[:c.start()] + b + t[c.end():]
            assert check_refs(t) == 0
            save(t, a.OUT)
            print('LogNote %r on item %s (ClipLoggingInfo %s)' % (a.text, a.item, lid)); return
    sys.exit('project item not found')


def cmd_logfield(a):
    """Other Log fields of a project item as children of its ClipLoggingInfo: --field TAG=TEXT (repeatable). Description goes
    BEFORE <ClipName> (as Premiere writes it); every other tag goes right after <ClipName> (Log Note order)."""
    t = load(a.IN)
    for m in re.finditer(r'\n\t<ClipProjectItem ObjectUID="([^"]+)".*?\n\t</ClipProjectItem>', t, re.S):
        nm = re.search(r'<Name>([^<]*)</Name>', m.group(0))
        if a.item in (m.group(1), nm.group(1) if nm else None):
            mc = re.search(r'<MasterClip ObjectURef="([^"]+)"', m.group(0)).group(1)
            ms = uobj_span(t, mc); body = ms.group(0)
            lid = re.search(r'<LoggingInfo ObjectRef="(\d+)"', body).group(1)
            body = re.sub(r'(<MasterClipChangeVersion>)(\d+)(<)', lambda x: x.group(1) + str(int(x.group(2)) + 1) + x.group(3), body, count=1)
            t = t[:ms.start()] + body + t[ms.end():]
            c = obj_span(t, lid); b = c.group(0); props = []
            for f in a.field:
                tag, txt = f.split('=', 1)
                if tag.startswith('Column.'):   # item property in ProjectItem/Node/Properties (like the colour label)
                    props.append((tag, txt)); continue
                esc = txt.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                if '<%s>' % tag in b:
                    b = re.sub(r'<%s>[^<]*</%s>' % (tag, tag), lambda x: '<%s>%s</%s>' % (tag, esc, tag), b, count=1)
                elif tag == 'Description':
                    b = re.sub(r'(<ClipName>)', lambda x: '<Description>%s</Description>\n\t\t' % esc + x.group(1), b, count=1)
                else:
                    b = re.sub(r'(</ClipName>)', lambda x: x.group(1) + '\n\t\t<%s>%s</%s>' % (tag, esc, tag), b, count=1)
            t = t[:c.start()] + b + t[c.end():]
            for tag, txt in props:
                esc = txt.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                pm = re.search(r'\n\t<ClipProjectItem ObjectUID="%s".*?\n\t</ClipProjectItem>' % re.escape(m.group(1)), t, re.S)
                pb = pm.group(0)
                if '<%s>' % tag in pb:
                    pb2 = re.sub(r'<%s>[^<]*</%s>' % (tag, tag), lambda x: '<%s>%s</%s>' % (tag, esc, tag), pb, count=1)
                else:
                    pb2 = pb.replace('</Properties>', '\t<%s>%s</%s>\n\t\t\t</Properties>' % (tag, esc, tag), 1)
                t = t[:pm.start()] + pb2 + t[pm.end():]
            assert check_refs(t) == 0
            save(t, a.OUT)
            print('fields %s on item %s (ClipLoggingInfo %s)' % (a.field, a.item, lid)); return
    sys.exit('project item not found')


def cmd_clip_label(a):
    """Colour label of ONE timeline use of a clip: asl.clip.label.name on the per-use VideoClip/AudioClip that the track
    item's SubClip points to (--track-item = ObjectID of the VideoClipTrackItem/AudioClipTrackItem, see `list`/the file).
    The source item's label (Column.PropertyText.Label) and the other uses are untouched."""
    if not 0 <= a.index <= 15:
        sys.exit('label index 0..15')
    t = load(a.IN); name = 'BE.Prefs.LabelColors.%d' % a.index
    ti = obj_span(t, a.track_item).group(0)
    sub = re.search(r'<SubClip ObjectRef="(\d+)"', ti).group(1)
    clip = re.search(r'<Clip ObjectRef="(\d+)"', obj_span(t, sub).group(0)).group(1)
    c = obj_span(t, clip); b = c.group(0)
    if '<asl.clip.label.name>' not in b:
        sys.exit('per-use clip %s has no asl.clip.label.name' % clip)
    b = re.sub(r'(<asl\.clip\.label\.name>)[^<]*(</)', r'\g<1>%s\g<2>' % name, b)
    t = t[:c.start()] + b + t[c.end():]
    assert check_refs(t) == 0
    save(t, a.OUT)
    print('label %s on the use %s (clip %s)' % (name, a.track_item, clip))


def main():
    p = argparse.ArgumentParser(); sp = p.add_subparsers(dest='op', required=True)
    s = sp.add_parser('list'); s.add_argument('IN'); s.set_defaults(f=cmd_list)
    for nm, f in (('add-marker', cmd_add), ('update-marker', cmd_update), ('delete-marker', cmd_delete)):
        s = sp.add_parser(nm); s.add_argument('IN'); s.add_argument('OUT'); s.set_defaults(f=f)
        s.add_argument('--guid'); s.add_argument('--fps', type=float)
        if nm != 'delete-marker':
            s.add_argument('--name'); s.add_argument('--comment'); s.add_argument('--color', type=int); s.add_argument('--argb', type=int)
            s.add_argument('--type'); s.add_argument('--time', type=float); s.add_argument('--duration', type=float)
        if nm == 'add-marker':
            s.add_argument('--seq'); s.add_argument('--item'); s.add_argument('--keep-version', action='store_true')
            s.set_defaults(comment='', type='Comment', duration=0.0)
    s = sp.add_parser('color-label'); s.add_argument('IN'); s.add_argument('OUT'); s.add_argument('--item', required=True)
    s.add_argument('--index', type=int, required=True); s.set_defaults(f=cmd_label)
    s = sp.add_parser('clip-label'); s.add_argument('IN'); s.add_argument('OUT'); s.add_argument('--track-item', required=True, dest='track_item')
    s.add_argument('--index', type=int, required=True); s.set_defaults(f=cmd_clip_label)
    s = sp.add_parser('log-note'); s.add_argument('IN'); s.add_argument('OUT'); s.add_argument('--item', required=True)
    s.add_argument('--text', required=True); s.set_defaults(f=cmd_lognote)
    s = sp.add_parser('log-field'); s.add_argument('IN'); s.add_argument('OUT'); s.add_argument('--item', required=True)
    s.add_argument('--field', action='append', required=True); s.set_defaults(f=cmd_logfield)
    a = p.parse_args(); a.f(a)


if __name__ == '__main__':
    main()
