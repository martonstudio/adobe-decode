#!/usr/bin/env python3
"""Edit a Premiere Pro .prproj by patching the decompressed XML text in place.

No whole-file XML re-serialisation: only the top-level objects an operation touches
are rewritten (as text), everything else stays byte-identical. Output is always a NEW
file; the input is never written.

Usage:
  prproj_edit.py list  IN [--seq NAME]
  prproj_edit.py move  IN OUT --clip ID (--to SEC | --by FRAMES)
  prproj_edit.py trim  IN OUT --clip ID (--in-by FRAMES | --out-by FRAMES) [--anchor start|end]
  prproj_edit.py fade-remove IN OUT --clip ID --side head|tail
  prproj_edit.py fade-add    IN OUT --clip ID --side head|tail (--frames N | --seconds S)
  prproj_edit.py check IN OUT          (self-checks OUT and diffs it against IN)

--clip is the ObjectID of the clip track item, as printed by `list`.
trim: --in-by +N moves the source in point N frames later; --out-by -N moves the
source out point N frames earlier. With --anchor start (default) the timeline start
stays and the timeline end follows the new duration; --anchor end keeps the end.
Fades are Constant Power audio transitions, one-sided (head = fade in, tail = fade out).
"""
import argparse, gzip, os, re, sys, uuid
import xml.etree.ElementTree as ET

TPS = 254016000000  # ticks per second
CP_CLASS = '23f687b6-9c5a-42f4-bea1-e7b3e28e7082'  # AudioTransitionTrackItem ClassID
MT_AUDIO = '80b8e3d5-6dca-4195-aefb-cb5f407ab009'

OBJ_RE = re.compile(r'\n\t<([\w.]+) (ObjectID|ObjectUID)="([^"]+)"[^>]*>')


def sec(t):
    return t / TPS


class Proj:
    def __init__(self, path):
        raw = open(path, 'rb').read()
        self.path = path
        self.text = gzip.decompress(raw).decode('utf-8')
        self.objs = {}  # id -> [tag, start, end]  (start at the '\n' before '\t<')
        for m in OBJ_RE.finditer(self.text):
            tag, oid = m.group(1), m.group(3)
            close = '\n\t</%s>' % tag
            e = self.text.find(close, m.end())
            if e < 0:
                raise SystemExit('unterminated object %s %s' % (tag, oid))
            if oid in self.objs:
                raise SystemExit('duplicate id in input: %s' % oid)
            self.objs[oid] = [tag, m.start(), e + len(close)]
        self.edits = {}     # id -> new text (None = delete)
        self.inserts = []   # (after_id, text)
        self._et = {}

    # ---- reading
    def raw(self, oid):
        if oid in self.edits:
            return self.edits[oid]
        _, s, e = self.objs[oid]
        return self.text[s:e]

    def et(self, oid):
        return ET.fromstring(self.raw(oid))

    def tag(self, oid):
        return self.objs[oid][0]

    def sequences(self):
        out = []
        for oid, (tag, s, e) in self.objs.items():
            if tag == 'Sequence':
                out.append((self.et(oid).findtext('Name'), oid))
        return out

    def seq_tracks(self, seq_oid):
        """[(label, track_uid, kind)] for video then audio tracks."""
        x = self.et(seq_oid)
        res = []
        for tg in x.find('TrackGroups'):
            gid = tg.find('Second').get('ObjectRef')
            g = self.et(gid)
            kind = {'VideoTrackGroup': 'V', 'AudioTrackGroup': 'A'}.get(g.tag)
            if not kind:
                continue
            for i, t in enumerate(g.find('TrackGroup/Tracks')):
                res.append(('%s%d' % (kind, i + 1), t.get('ObjectURef'), kind))
        return res

    def frame_ticks(self, seq_oid):
        x = self.et(seq_oid)
        for tg in x.find('TrackGroups'):
            g = self.et(tg.find('Second').get('ObjectRef'))
            if g.tag == 'VideoTrackGroup':
                return int(g.findtext('TrackGroup/FrameRate'))
        return 10160640000

    def track_lists(self, tuid):
        x = self.et(tuid)
        ci = [t.get('ObjectRef') for t in x.findall('ClipTrack/ClipItems/TrackItems/TrackItem')]
        ti = [t.get('ObjectRef') for t in x.findall('ClipTrack/TransitionItems/TrackItems/TrackItem')]
        return ci, ti

    def times(self, oid):
        x = self.et(oid)
        ti = x.find('ClipTrackItem/TrackItem')
        if ti is None:
            ti = x.find('TransitionTrackItem/TrackItem')
        return int(ti.findtext('Start') or 0), int(ti.findtext('End'))

    def clip_info(self, oid):
        x = self.et(oid)
        cti = x.find('ClipTrackItem')
        sub = cti.find('SubClip').get('ObjectRef')
        sx = self.et(sub)
        pu = sx.find('Clip').get('ObjectRef')
        px = self.et(pu)
        st, en = self.times(oid)
        h = cti.find('HeadTransition')
        t = cti.find('TailTransition')
        return dict(id=oid, name=sx.findtext('Name'), start=st, end=en,
                    src_in=int(px.findtext('Clip/InPoint') or 0),
                    src_out=int(px.findtext('Clip/OutPoint')),
                    subclip=sub, perclip=pu, layout=px.findtext('AudioChannelLayout'),
                    head=h.get('ObjectRef') if h is not None else None,
                    tail=t.get('ObjectRef') if t is not None else None,
                    muted=cti.findtext('IsMuted'))

    def find_clip(self, clip_oid):
        """-> (seq_name, seq_oid, track_label, track_uid)"""
        for name, so in self.sequences():
            for label, tu, kind in self.seq_tracks(so):
                ci, _ = self.track_lists(tu)
                if clip_oid in ci:
                    return name, so, label, tu
        raise SystemExit('clip %s is not on any sequence track' % clip_oid)

    def refcount(self, oid):
        n = len(re.findall(r'ObjectRef="%s"' % re.escape(oid), self.text))
        return n

    # ---- writing
    def set(self, oid, text):
        self.edits[oid] = text

    def delete(self, oid):
        self.edits[oid] = None

    def insert_after(self, after_oid, text):
        self.inserts.append((after_oid, text))

    def new_id(self):
        used = [int(k) for k in self.objs if k.isdigit()]
        used += [int(re.search(r'ObjectID="(\d+)"', t).group(1)) for _, t in self.inserts]
        return str(max(used) + 1)

    def render(self):
        pieces, pos = [], 0
        spans = sorted((s, e, oid) for oid, (tag, s, e) in self.objs.items()
                       if oid in self.edits or any(a == oid for a, _ in self.inserts))
        for s, e, oid in spans:
            if s < pos:
                raise SystemExit('overlapping edits')
            pieces.append(self.text[pos:s])
            new = self.edits.get(oid, self.text[s:e])
            if new is not None:
                pieces.append(new)
            for a, t in self.inserts:
                if a == oid:
                    pieces.append(t)
            pos = e
        pieces.append(self.text[pos:])
        return ''.join(pieces)

    def save(self, out):
        if os.path.abspath(out) == os.path.abspath(self.path):
            raise SystemExit('refusing to overwrite the input')
        if os.path.exists(out):
            raise SystemExit('output exists, choose a new name: %s' % out)
        data = self.render().encode('utf-8')
        with open(out, 'xb') as f:
            f.write(gzip.compress(data, compresslevel=6, mtime=0))
        print('wrote', out)


# ---------- text helpers (operate on one object's text)

def set_times(objtext, start, end):
    """Set <Start>/<End> of the first <TrackItem Version=..> block of a track item."""
    m = re.search(r'(<TrackItem Version="\d+">)(.*?)(\n(\t+)</TrackItem>)', objtext, re.S)
    body = m.group(2)
    ind = m.group(4) + '\t'
    body = re.sub(r'\n\t+<Start>\d+</Start>', '', body)
    if start != 0:
        body = re.sub(r'(\n\t+)<End>', r'\1<Start>%d</Start>\1<End>' % start, body, count=1)
    body, n = re.subn(r'<End>\d+</End>', '<End>%d</End>' % end, body, count=1)
    assert n == 1
    return objtext[:m.start(2)] + body + objtext[m.end(2):]


def set_in_out(objtext, src_in, src_out):
    m = re.search(r'(<Clip Version="\d+">)(.*?)(\n\t\t</Clip>)', objtext, re.S)
    body = m.group(2)
    if '<InPoint>' in body:
        body = re.sub(r'<InPoint>\d+</InPoint>', '<InPoint>%d</InPoint>' % src_in, body, count=1)
    else:
        body = body.replace('\n\t\t\t<OutPoint>', '\n\t\t\t<InPoint>%d</InPoint>\n\t\t\t<OutPoint>' % src_in, 1)
    body, n = re.subn(r'<OutPoint>\d+</OutPoint>', '<OutPoint>%d</OutPoint>' % src_out, body, count=1)
    assert n == 1
    return objtext[:m.start(2)] + body + objtext[m.end(2):]


def set_list(tracktext, section, ids):
    """Rewrite ClipItems or TransitionItems TrackItems list of a track object."""
    m = re.search(r'(\n(\t+)<%s Version="\d+">)(.*?)(\n\t+</%s>)' % (section, section), tracktext, re.S)
    ind = m.group(2)
    body = m.group(3)
    body = re.sub(r'\n\t+<TrackItems Version="1">.*?</TrackItems>', '', body, flags=re.S)
    body = re.sub(r'\n\t+<TrackItems Version="1"/>', '', body)
    if ids:
        lst = '\n%s\t<TrackItems Version="1">' % ind + ''.join(
            '\n%s\t\t<TrackItem Index="%d" ObjectRef="%s"/>' % (ind, i, x) for i, x in enumerate(ids)) + \
            '\n%s\t</TrackItems>' % ind
        body = lst + body
    return tracktext[:m.start(3)] + body + tracktext[m.end(3):]


def set_transition_ref(cliptext, side, ref):
    """side 'HeadTransition'/'TailTransition'; ref None removes it. Order: SubClip, Head, Tail, IsMuted."""
    cliptext = re.sub(r'\n\t+<%s ObjectRef="\d+"/>' % side, '', cliptext)
    if ref is None:
        return cliptext
    line = '\n\t\t\t<%s ObjectRef="%s"/>' % (side, ref)
    anchor = re.search(r'\n\t\t\t<SubClip ObjectRef="\d+"/>', cliptext)
    pos = anchor.end()
    if side == 'TailTransition':
        h = re.search(r'\n\t\t\t<HeadTransition ObjectRef="\d+"/>', cliptext)
        if h:
            pos = h.end()
    return cliptext[:pos] + line + cliptext[pos:]


def resort_track(p, tuid):
    ci, ti = p.track_lists(tuid)
    ci2 = sorted(ci, key=lambda o: p.times(o)[0])
    ti2 = sorted(ti, key=lambda o: p.times(o)[0])
    t = p.raw(tuid)
    t = set_list(t, 'ClipItems', ci2)
    t = set_list(t, 'TransitionItems', ti2)
    p.set(tuid, t)


def overlaps(p, tuid, clip_oid, start, end):
    ci, _ = p.track_lists(tuid)
    bad = []
    for o in ci:
        if o == clip_oid:
            continue
        s, e = p.times(o)
        if s < end and start < e:
            bad.append((o, sec(s), sec(e)))
    return bad


# ---------- operations

def op_list(p, seqname=None):
    for name, so in sorted(p.sequences()):
        if seqname and name != seqname:
            continue
        ft = p.frame_ticks(so)
        print('SEQUENCE %s  (uid %s, fps %.3f)' % (name, so, TPS / ft))
        for label, tu, kind in p.seq_tracks(so):
            ci, ti = p.track_lists(tu)
            print('  %s  track %s  %d clips, %d transitions' % (label, tu, len(ci), len(ti)))
            for o in ci:
                c = p.clip_info(o)
                fx = []
                for side in ('head', 'tail'):
                    if c[side]:
                        ts, te = p.times(c[side])
                        tx = p.et(c[side]).find('TransitionTrackItem')
                        fx.append('%s %s %.3f-%.3f' % (side, tx.findtext('MatchName'), sec(ts), sec(te)))
                print('    clip %-6s %-28s tl %8.3f-%8.3f  src %9.3f-%9.3f%s%s' % (
                    o, c['name'][:28], sec(c['start']), sec(c['end']), sec(c['src_in']), sec(c['src_out']),
                    ('  [' + '; '.join(fx) + ']') if fx else '', '  MUTED' if c['muted'] == 'true' else ''))


def op_move(p, clip, to=None, by=None):
    sname, so, label, tu = p.find_clip(clip)
    ft = p.frame_ticks(so)
    c = p.clip_info(clip)
    d = round(to * TPS / ft) * ft - c['start'] if to is not None else by * ft
    ns, ne = c['start'] + d, c['end'] + d
    if ns < 0:
        raise SystemExit('clip would start before 0')
    bad = overlaps(p, tu, clip, ns, ne)
    if bad:
        raise SystemExit('target range %.3f-%.3f overlaps clips %s' % (sec(ns), sec(ne), bad))
    p.set(clip, set_times(p.raw(clip), ns, ne))
    for side in ('head', 'tail'):
        if c[side]:
            ts, te = p.times(c[side])
            p.set(c[side], set_times(p.raw(c[side]), ts + d, te + d))
    resort_track(p, tu)
    print('move %s "%s" on %s/%s: %.3f-%.3f -> %.3f-%.3f' % (
        clip, c['name'], sname, label, sec(c['start']), sec(c['end']), sec(ns), sec(ne)))


def op_trim(p, clip, in_by=0, out_by=0, anchor='start'):
    sname, so, label, tu = p.find_clip(clip)
    ft = p.frame_ticks(so)
    c = p.clip_info(clip)
    if c['end'] - c['start'] != c['src_out'] - c['src_in']:
        raise SystemExit('clip is not at 100%% speed (timeline %d vs source %d ticks); not supported'
                         % (c['end'] - c['start'], c['src_out'] - c['src_in']))
    if p.refcount(c['perclip']) != 1:
        raise SystemExit('per-use clip %s is shared; not supported' % c['perclip'])
    ni, no = c['src_in'] + in_by * ft, c['src_out'] + out_by * ft
    if ni < 0 or no <= ni:
        raise SystemExit('invalid source range')
    dur = no - ni
    if anchor == 'start':
        ns, ne = c['start'], c['start'] + dur
    else:
        ns, ne = c['end'] - dur, c['end']
    if ns < 0:
        raise SystemExit('clip would start before 0')
    for side in ('head', 'tail'):
        if c[side]:
            ts, te = p.times(c[side])
            if te - ts > dur:
                raise SystemExit('%s fade longer than the trimmed clip' % side)
    bad = overlaps(p, tu, clip, ns, ne)
    if bad:
        raise SystemExit('trimmed range %.3f-%.3f overlaps clips %s' % (sec(ns), sec(ne), bad))
    p.set(c['perclip'], set_in_out(p.raw(c['perclip']), ni, no))
    p.set(clip, set_times(p.raw(clip), ns, ne))
    if c['head']:
        ts, te = p.times(c['head'])
        p.set(c['head'], set_times(p.raw(c['head']), ns, ns + (te - ts)))
    if c['tail']:
        ts, te = p.times(c['tail'])
        p.set(c['tail'], set_times(p.raw(c['tail']), ne - (te - ts), ne))
    resort_track(p, tu)
    print('trim %s "%s" on %s/%s: tl %.3f-%.3f -> %.3f-%.3f, src %.3f-%.3f -> %.3f-%.3f' % (
        clip, c['name'], sname, label, sec(c['start']), sec(c['end']), sec(ns), sec(ne),
        sec(c['src_in']), sec(c['src_out']), sec(ni), sec(no)))


def op_fade_remove(p, clip, side):
    sname, so, label, tu = p.find_clip(clip)
    c = p.clip_info(clip)
    tr = c[side]
    if not tr:
        raise SystemExit('clip %s has no %s transition' % (clip, side))
    tx = p.et(tr).find('TransitionTrackItem')
    if tx.findtext('HasOutgoingClip') == 'true' and tx.findtext('HasIncomingClip') == 'true':
        raise SystemExit('transition %s is a two-sided crossfade; not supported' % tr)
    if p.refcount(tr) != 2:  # clip ref + track list ref
        raise SystemExit('transition %s has unexpected references' % tr)
    ts, te = p.times(tr)
    p.set(clip, set_transition_ref(p.raw(clip), 'HeadTransition' if side == 'head' else 'TailTransition', None))
    _, ti = p.track_lists(tu)
    p.set(tu, set_list(p.raw(tu), 'TransitionItems', [x for x in ti if x != tr]))
    p.delete(tr)
    print('fade-remove %s %s fade %s (%s %.3f-%.3f) from %s "%s" on %s/%s' % (
        side, tx.findtext('MatchName'), tr, side, sec(ts), sec(te), clip, c['name'], sname, label))


def op_fade_add(p, clip, side, frames=None, seconds=None):
    sname, so, label, tu = p.find_clip(clip)
    if p.tag(tu) != 'AudioClipTrack':
        raise SystemExit('fades are audio only')
    ft = p.frame_ticks(so)
    c = p.clip_info(clip)
    if c[side]:
        raise SystemExit('clip already has a %s transition (%s); remove it first' % (side, c[side]))
    n = frames * ft if frames is not None else round(seconds * TPS / ft) * ft
    dur = c['end'] - c['start']
    other = c['tail' if side == 'head' else 'head']
    olen = (lambda s, e: e - s)(*p.times(other)) if other else 0
    if n <= 0 or n + olen > dur:
        raise SystemExit('fade length does not fit the clip')
    if side == 'head':
        s, e, out_, in_, al = c['start'], c['start'] + n, 'false', 'true', 0
    else:
        s, e, out_, in_, al = c['end'] - n, c['end'], 'true', 'false', n
    nid = p.new_id()
    lines = ['\n\t<AudioTransitionTrackItem ObjectID="%s" ClassID="%s" Version="4">' % (nid, CP_CLASS),
             '\t\t<TransitionTrackItem Version="3">',
             '\t\t\t<TrackItem Version="4">']
    if s:
        lines.append('\t\t\t\t<Start>%d</Start>' % s)
    lines += ['\t\t\t\t<End>%d</End>' % e,
              '\t\t\t</TrackItem>',
              '\t\t\t<HasOutgoingClip>%s</HasOutgoingClip>' % out_,
              '\t\t\t<HasIncomingClip>%s</HasIncomingClip>' % in_,
              '\t\t\t<DisplayName>Constant Power</DisplayName>',
              '\t\t\t<MatchName>Constant Power</MatchName>',
              '\t\t\t<Alignment>%d</Alignment>' % al,
              '\t\t</TransitionTrackItem>',
              # every transition in the reference project (88) is stereo, also on mono clips: tracks are stereo
              '\t\t<AudioChannelLayout>[{"channellabel":100},{"channellabel":101}]</AudioChannelLayout>',
              '\t</AudioTransitionTrackItem>']
    p.insert_after(clip, '\n'.join(lines))
    p.set(clip, set_transition_ref(p.raw(clip), 'HeadTransition' if side == 'head' else 'TailTransition', nid))
    _, ti = p.track_lists(tu)
    # sort needs times of the new object: compute manually
    keyed = [(p.times(x)[0], x) for x in ti] + [(s, nid)]
    p.set(tu, set_list(p.raw(tu), 'TransitionItems', [x for _, x in sorted(keyed, key=lambda k: k[0])]))
    print('fade-add Constant Power %s %.3f-%.3f (id %s) on %s "%s" %s/%s' % (
        side, sec(s), sec(e), nid, clip, c['name'], sname, label))


# ---------- checks

def check(inp, out):
    ok = True
    a = Proj(inp)
    b = Proj(out)
    raw = open(out, 'rb').read()
    print('gzip header', raw[:4].hex(), 'decompressed', len(b.text), 'bytes')
    R = ET.fromstring(b.text.encode('utf-8'))
    print('well-formed XML: yes')
    top = list(R)
    ids, uids, dup = set(), set(), []
    for e in top:
        for k, s in (('ObjectID', ids), ('ObjectUID', uids)):
            v = e.get(k)
            if v:
                if v in s:
                    dup.append(v)
                s.add(v)
    vs = top[1].find('Node/Properties/ProjectViewState.List')
    nested = set(id(x) for x in vs.iter()) if vs is not None else set()
    nested_ids = {x.get('ObjectID') for x in vs.iter() if x.get('ObjectID')} if vs is not None else set()
    unres = []
    for e in top:
        for x in e.iter():
            if x is e:
                continue
            r, u = x.get('ObjectRef'), x.get('ObjectURef')
            if id(x) in nested:
                if r and r not in nested_ids:
                    unres.append(r)
                continue
            if r and r not in ids:
                unres.append(r)
            if u and u not in uids:
                unres.append(u)
    print('duplicate ids:', dup or 'none')
    print('unresolved refs:', unres[:10] or 'none')
    ok &= not dup and not unres
    # order, overlap, transition attachment on every track of every sequence
    probs = []
    for name, so in b.sequences():
        for label, tu, kind in b.seq_tracks(so):
            ci, ti = b.track_lists(tu)
            cs = [b.times(o) for o in ci]
            if cs != sorted(cs):
                probs.append((name, label, 'clips out of order'))
            for i in range(len(cs) - 1):
                if cs[i][1] > cs[i + 1][0]:
                    probs.append((name, label, 'clip overlap'))
            ts = [b.times(o)[0] for o in ti]
            if ts != sorted(ts):
                probs.append((name, label, 'transitions out of order'))
            attached = set()
            for o in ci:
                c = b.clip_info(o)
                for side in ('head', 'tail'):
                    if c[side]:
                        attached.add(c[side])
                        s, e = b.times(c[side])
                        tx = b.et(c[side]).find('TransitionTrackItem')
                        if tx.findtext('HasOutgoingClip') == 'true' and tx.findtext('HasIncomingClip') == 'true':
                            continue
                        if side == 'head' and s != c['start'] or side == 'tail' and e != c['end']:
                            probs.append((name, label, 'fade %s not at clip %s %s' % (c[side], o, side)))
            if attached != set(ti):
                probs.append((name, label, 'transition list != clip refs', sorted(set(ti) ^ attached)))
    print('track order / overlap / fade attachment problems:', probs or 'none')
    ok &= not probs
    # object-level diff
    added = sorted(set(b.objs) - set(a.objs))
    removed = sorted(set(a.objs) - set(b.objs))
    changed = sorted(o for o in set(a.objs) & set(b.objs) if a.raw(o) != b.raw(o))
    print('objects added:', [(o, b.tag(o)) for o in added])
    print('objects removed:', [(o, a.tag(o)) for o in removed])
    print('objects changed:', [(o, a.tag(o)) for o in changed])
    # text outside objects must be identical
    def gaps(p):
        sp = sorted((s, e) for _, s, e in p.objs.values())
        out, pos = [], 0
        for s, e in sp:
            out.append(p.text[pos:s]); pos = e
        out.append(p.text[pos:])
        return [g for g in out if g != '']
    g_same = gaps(a) == gaps(b)
    print('text between objects identical:', g_same)
    ok &= g_same
    for o in changed:
        la, lb = a.raw(o).split('\n'), b.raw(o).split('\n')
        import difflib
        for line in difflib.unified_diff(la, lb, lineterm='', n=0):
            if line.startswith(('---', '+++', '@@')):
                continue
            print('   %s %s' % (o, line.strip()))
    print('CHECK', 'PASS' if ok else 'FAIL')
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('op', choices=['list', 'move', 'trim', 'fade-remove', 'fade-add', 'check'])
    ap.add_argument('inp')
    ap.add_argument('out', nargs='?')
    ap.add_argument('--seq')
    ap.add_argument('--clip')
    ap.add_argument('--to', type=float)
    ap.add_argument('--by', type=int)
    ap.add_argument('--in-by', type=int, default=0)
    ap.add_argument('--out-by', type=int, default=0)
    ap.add_argument('--anchor', choices=['start', 'end'], default='start')
    ap.add_argument('--side', choices=['head', 'tail'])
    ap.add_argument('--frames', type=int)
    ap.add_argument('--seconds', type=float)
    a = ap.parse_args()
    if a.op == 'check':
        sys.exit(0 if check(a.inp, a.out) else 1)
    p = Proj(a.inp)
    if a.op == 'list':
        op_list(p, a.seq)
        return
    if not a.out:
        raise SystemExit('OUT required')
    if a.op == 'move':
        op_move(p, a.clip, to=a.to, by=a.by)
    elif a.op == 'trim':
        op_trim(p, a.clip, a.in_by, a.out_by, a.anchor)
    elif a.op == 'fade-remove':
        op_fade_remove(p, a.clip, a.side)
    elif a.op == 'fade-add':
        op_fade_add(p, a.clip, a.side, a.frames, a.seconds)
    p.save(a.out)


if __name__ == '__main__':
    main()
