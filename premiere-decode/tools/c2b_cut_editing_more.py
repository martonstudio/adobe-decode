"""split, duplicate, enable/disable, rename ... of c2b_cut_editing.py (called from c2b_cut_editing_ops.run)."""
import re, uuid
from c2b_cut_editing import *  # noqa: F401,F403
from c2b_cut_editing_ops import family, seq_of_item, overlaps

SHARED = {'VideoMediaSource', 'AudioMediaSource', 'Markers', 'VideoSequenceSource', 'AudioSequenceSource', 'Link',
          'MasterClip', 'Sequence', 'Media'}


def private_set(d, item):
    seen, todo = [], [str(item)]
    while todo:
        o = todo.pop()
        if o in seen:
            continue
        seen.append(o)
        for r in re.findall(r'ObjectRef="(\d+)"', d.get(o)):
            if r in seen or d.tag(r) in SHARED:
                continue
            # the track item is referenced from track lists, links; those are not followed (we only go down)
            todo.append(r)
    return seen


def clone_item(d, item):
    """Deep copy of a track item and every object it owns. New ObjectIDs, ClipID, item ID GUID, Node ID.
    OpaqueData carriers inside the copy become empty references (the original keeps the carrier).
    Returns (new_item_id, {old: new})."""
    ids = private_set(d, item)
    new = {o: str(d.new_id()) for o in ids}
    xml = ''
    for o in ids:
        x = d.get(o)
        x = re.sub(r'ObjectID="%s"' % o, 'ObjectID="%s"' % new[o], x, count=1)
        for a, b in new.items():
            x = x.replace('ObjectRef="%s"' % a, 'ObjectRef="%s"' % b)
        x = re.sub(r'<ClipID>[^<]*</ClipID>', lambda m: '<ClipID>%s</ClipID>' % uuid.uuid4(), x)
        if o == str(item):
            x = re.sub(r'(<ClipTrackItem.*?<ID>)\d+(</ID>)', lambda m: m.group(1) + str(d.node_id()) + m.group(2), x, count=1, flags=re.S) \
                if False else x
            node = d.node_id()
            x = re.sub(r'(<Node Version="1">\s*<ID>)\d+(</ID>)', lambda m: m.group(1) + str(node) + m.group(2), x, count=1)
            x = re.sub(r'(</ClipTrackItem>\s*)(<ID>)[0-9a-f-]{36}(</ID>)', lambda m: m.group(1) + m.group(2) + str(uuid.uuid4()) + m.group(3), x, count=1)
        # carriers -> references
        x = re.sub(r'(<(?:OpaqueData|ChannelMapData) Encoding="base64" BinaryHash="[^"]+")>[^<]*</(?:OpaqueData|ChannelMapData)>',
                   lambda m: m.group(1) + '/>', x)
        xml += x if x.startswith('\n') else '\n' + x
    d.append(xml)
    return new[str(item)], new


def op_split(d, clip, at, linked=True):
    seq = seq_of_item(d, clip)
    frame = d.frame_ticks(seq)
    t = snap(int(at * TPS), frame)
    fam = family(d, clip) if linked else [str(clip)]
    for i in fam:
        s, e = d.times(i)
        if not (s < t < e):
            raise SystemExit('split point %.3fs is outside item %s (%.3f-%.3f)' % (at, i, s / TPS, e / TPS))
    pairs = {}
    for i in fam:
        inf = d.item_info(i)
        off = t - inf['start']
        n, _ = clone_item(d, i)
        ninf = d.item_info(n)
        # first part keeps the original objects: end = t, out = in + off
        d.set(inf['clip'], set_in_out(d.get(inf['clip']), inf['inp'], inf['inp'] + off))
        d.set(i, set_times(d.get(i), inf['start'], t))
        # second part: start = t, in = in + off
        d.set(ninf['clip'], set_in_out(d.get(ninf['clip']), inf['inp'] + off, inf['outp']))
        d.set(n, set_times(d.get(n), t, inf['end']))
        tuid = d.track_of_item(i)
        write_track_list(d, tuid, d.track_items(tuid) + [n])
        pairs[i] = n
    # the second parts form their own link when the originals were linked
    if len(fam) > 1:
        lid = d.new_id()
        d.append(link_xml(lid, [pairs[i] for i in fam]))
        write_links(d, seq, seq_links(d, seq) + [str(lid)])
    return 'split %s at %.3fs: new items %s' % (fam, t / TPS, pairs)


def op_duplicate(d, clip, to, vtrack=None, atrack=None, linked=True):
    seq = seq_of_item(d, clip)
    frame = d.frame_ticks(seq)
    ns = snap(int(to * TPS), frame)
    fam = family(d, clip) if linked else [str(clip)]
    tr = d.seq_tracks(seq)
    pairs = {}
    for i in fam:
        s, e = d.times(i)
        typ = 'v' if d.tag(i).startswith('Video') else 'a'
        tuid = d.track_of_item(i)
        want = vtrack if typ == 'v' else atrack
        if want is not None:
            tuid = tr[typ][want]
        if overlaps(d, tuid, set(), ns, ns + (e - s)):
            raise SystemExit('destination range on the track is occupied')
        n, _ = clone_item(d, i)
        d.set(n, set_times(d.get(n), ns, ns + (e - s)))
        write_track_list(d, tuid, d.track_items(tuid) + [n])
        pairs[i] = n
    if len(fam) > 1:
        lid = d.new_id()
        d.append(link_xml(lid, [pairs[i] for i in fam]))
        write_links(d, seq, seq_links(d, seq) + [str(lid)])
    refresh_seq_duration(d, seq)
    return 'duplicated %s at %.3fs: new items %s' % (fam, ns / TPS, pairs)


def op_enable(d, clip, on):
    x = d.get(clip)
    x = re.sub(r'\n\s*<IsMuted>[^<]*</IsMuted>', '', x)
    if not on:
        x = re.sub(r'(<SubClip ObjectRef="\d+"/>)', lambda m: m.group(1) + '\n\t\t\t<IsMuted>true</IsMuted>', x, count=1)
    d.set(clip, x)
    return '%s %s (ClipTrackItem/IsMuted %s)' % ('enabled' if on else 'disabled', clip, 'removed' if on else 'true')


def op_rename(d, clip, name):
    inf = d.item_info(clip)
    x = d.get(inf['sub'])
    x = re.sub(r'<Name>[^<]*</Name>', lambda m: '<Name>%s</Name>' % name, x, count=1)
    d.set(inf['sub'], x)
    return 'renamed %s: SubClip %s Name = %s' % (clip, inf['sub'], name)


def _src_len(d, inf):
    """length of the media of an item's master clip stream (ticks), from the stream source's OriginalDuration."""
    cx = d.get(inf['clip'])
    src = re.search(r'<Source ObjectRef="(\d+)"', cx).group(1)
    m = re.search(r'<OriginalDuration>(\d+)</OriginalDuration>', d.get(src))
    return int(m.group(1)) if m else None


def _set_item(d, i, start=None, end=None, inp=None, outp=None):
    inf = d.item_info(i)
    s = inf['start'] if start is None else start
    e = inf['end'] if end is None else end
    ni = inf['inp'] if inp is None else inp
    no = inf['outp'] if outp is None else outp
    if ni < 0 or no <= ni or e <= s:
        raise SystemExit('edit leaves item %s with no valid range' % i)
    ln = _src_len(d, inf)
    if ln is not None and no > ln:
        raise SystemExit('edit runs past the end of the media (item %s)' % i)
    d.set(inf['clip'], set_in_out(d.get(inf['clip']), ni, no))
    d.set(i, set_times(d.get(i), s, e))


def _neighbour(d, i, side):
    """contiguous neighbour on the same track: side 'next' (start == end of i) or 'prev' (end == start of i)."""
    s, e = d.times(i)
    for j in d.track_items(d.track_of_item(i)):
        if j == i:
            continue
        s2, e2 = d.times(j)
        if side == 'next' and s2 == e:
            return j
        if side == 'prev' and e2 == s:
            return j
    return None


def op_slip(d, clip, by, linked=True):
    seq = seq_of_item(d, clip)
    dt = snap(int(by * TPS), d.frame_ticks(seq))
    fam = family(d, clip) if linked else [str(clip)]
    for i in fam:
        inf = d.item_info(i)
        _set_item(d, i, inp=inf['inp'] + dt, outp=inf['outp'] + dt)
    return 'slipped %s by %+.3fs (source in/out move, timeline unchanged)' % (fam, dt / TPS)


def op_roll(d, clip, by, linked=True):
    """moves the cut at the END of clip by `by` seconds: clip end and source out, next clip start and source in."""
    seq = seq_of_item(d, clip)
    dt = snap(int(by * TPS), d.frame_ticks(seq))
    fam = family(d, clip) if linked else [str(clip)]
    for i in fam:
        n = _neighbour(d, i, 'next')
        if n is None:
            raise SystemExit('item %s has no contiguous next clip' % i)
        a, b = d.item_info(i), d.item_info(n)
        _set_item(d, i, end=a['end'] + dt, outp=a['outp'] + dt)
        _set_item(d, n, start=b['start'] + dt, inp=b['inp'] + dt)
    return 'rolled the cut after %s by %+.3fs' % (fam, dt / TPS)


def op_slide(d, clip, by, linked=True):
    """moves clip by `by` seconds without changing its source range; previous clip end/out and next clip start/in follow."""
    seq = seq_of_item(d, clip)
    dt = snap(int(by * TPS), d.frame_ticks(seq))
    fam = family(d, clip) if linked else [str(clip)]
    for i in fam:
        p, n = _neighbour(d, i, 'prev'), _neighbour(d, i, 'next')
        if p is None or n is None:
            raise SystemExit('item %s needs a contiguous clip on both sides' % i)
        a, b, c = d.item_info(p), d.item_info(i), d.item_info(n)
        _set_item(d, p, end=a['end'] + dt, outp=a['outp'] + dt)
        _set_item(d, i, start=b['start'] + dt, end=b['end'] + dt)
        _set_item(d, n, start=c['start'] + dt, inp=c['inp'] + dt)
    for tuid in {d.track_of_item(i) for i in fam}:
        write_track_list(d, tuid, d.track_items(tuid))
    return 'slid %s by %+.3fs' % (fam, dt / TPS)


def op_lift(d, t0_s, t1_s, ripple=False, seqname=None):
    """lift (ripple=False) or extract (ripple=True) the range [t0, t1] on every track of the sequence:
    split every item that spans t0 or t1 (V+A families together), delete the items inside, extract shifts later items left."""
    from c2b_cut_editing_ops import op_delete
    seq = d.seq(seqname)
    frame = d.frame_ticks(seq)
    t0, t1 = snap(int(t0_s * TPS), frame), snap(int(t1_s * TPS), frame)
    tr = d.seq_tracks(seq)
    allt = tr['v'] + tr['a']

    def items():
        return [i for t in allt for i in d.track_items(t)]
    for t in (t0, t1):
        for i in items():
            s_, e_ = d.times(i)
            if s_ < t < e_:
                op_split(d, i, t / TPS, True)
                break
        # a split of one family changes the list: repeat until nothing spans t
        while True:
            hit = [i for i in items() if d.times(i)[0] < t < d.times(i)[1]]
            if not hit:
                break
            op_split(d, hit[0], t / TPS, True)
    inside = [i for i in items() if d.times(i)[0] >= t0 and d.times(i)[1] <= t1]
    n = 0
    done = set()
    for i in inside:
        if i in done:
            continue
        fam = family(d, i)
        done.update(fam)
        if all(f in inside for f in fam):
            op_delete(d, i, ripple=False, linked=True)
        else:
            op_delete(d, i, ripple=False, linked=False)
        n += 1
    if ripple:
        gap = t1 - t0
        for t in allt:
            for i in d.track_items(t):
                s_, e_ = d.times(i)
                if s_ >= t1:
                    d.set(i, set_times(d.get(i), s_ - gap, e_ - gap))
            write_track_list(d, t, d.track_items(t))
    refresh_seq_duration(d, seq)
    return '%s %.3f-%.3fs: %d item group(s) removed' % ('extracted' if ripple else 'lifted', t0 / TPS, t1 / TPS, n)


def op_replace(d, clip, master, in_s=0.0):
    """replace one track item with another master clip at the same start and length, same track (Premiere's tool does this as
    delete + overwrite: new track item, new Node ID, the Link of the old item is gone). The linked partner stays."""
    from c2b_cut_editing_ops import op_delete
    seq = seq_of_item(d, clip)
    typ = 'v' if d.tag(clip).startswith('Video') else 'a'
    tuid = d.track_of_item(clip)
    idx = d.seq_tracks(seq)[typ].index(tuid)
    s_, e_ = d.times(clip)
    ms = master_streams(d, master)
    if typ == 'v' and ms['aclip'] and not ms.get('vclip'):
        raise SystemExit('replacement has no picture')
    op_delete(d, clip, ripple=False, linked=False)
    # place only the stream of the track type
    saved = dict(ms)
    start_s, dur_s = s_ / TPS, (e_ - s_) / TPS
    import c2b_cut_editing as C
    orig = C.master_streams
    def only(dd, m):
        r = dict(orig(dd, m))
        if typ == 'v':
            r['aclip'] = None
        else:
            r['vclip'] = None
        return r
    C.master_streams = only
    try:
        msg = C.op_place(d, master, start_s, idx if typ == 'v' else 0, idx if typ == 'a' else 0, in_s, in_s + dur_s)
    finally:
        C.master_streams = orig
    return 'replaced %s by %s: %s' % (clip, master, msg)


def op_speed(d, clip, percent, linked=True, keep_order=False):
    """constant speed. Source range stays (|Out - In|); timeline length = source span / |speed|, snapped to frames.
    Stored: Clip/PlaybackSpeed (after ClipID) on the per-use clips; reverse = negative speed with InPoint > OutPoint.
    Layout from FCP-XML imports (SP2_*), see areas/c2b_cut_editing.md."""
    from c2b_cut_editing_ops import overlaps
    seq = seq_of_item(d, clip)
    frame = d.frame_ticks(seq)
    sp = percent / 100.0
    if sp == 0:
        raise SystemExit('speed 0 is not supported')
    fam = family(d, clip) if linked else [str(clip)]
    for i in fam:
        inf = d.item_info(i)
        span = abs(inf['outp'] - inf['inp'])
        lo = min(inf['inp'], inf['outp'])
        hi = lo + span
        newlen = snap(int(round(span / abs(sp))), frame)
        ns, ne = inf['start'], inf['start'] + newlen
        hit = overlaps(d, d.track_of_item(i), set(fam), ns, ne)
        if hit:
            raise SystemExit('new length overlaps item %s' % hit)
        cx = d.get(inf['clip'])
        cx = re.sub(r'\n\s*<PlaybackSpeed>[^<]*</PlaybackSpeed>', '', cx)
        a, b = (hi, lo) if (sp < 0 and not keep_order) else (lo, hi)
        cx = set_in_out(cx, a, b)
        if sp != 1.0:
            cx = re.sub(r'(</ClipID>)', lambda m: m.group(1) + '\n\t\t\t<PlaybackSpeed>%s</PlaybackSpeed>' % repr(sp).rstrip('0').rstrip('.') if False else m.group(1) + '\n\t\t\t<PlaybackSpeed>%s</PlaybackSpeed>' % ('%g' % sp), cx, count=1)
        d.set(inf['clip'], cx)
        d.set(i, set_times(d.get(i), ns, ne))
    refresh_seq_duration(d, seq)
    return 'speed %g percent on %s (timeline length = source span / |speed|)' % (percent, fam)


def run(d, a, o):
    clip = a.clip[0] if a.clip else None
    if a.op == 'speed':
        return op_speed(d, clip, o.percent, not o.no_linked, o.keep_order)
    if a.op == 'replace':
        return op_replace(d, clip, a.master, a.in_s)
    if a.op in ('lift', 'extract'):
        return op_lift(d, o.from_s, o.to, a.op == 'extract', a.seq)
    if a.op == 'slip':
        return op_slip(d, clip, o.by, not o.no_linked)
    if a.op == 'roll':
        return op_roll(d, clip, o.by, not o.no_linked)
    if a.op == 'slide':
        return op_slide(d, clip, o.by, not o.no_linked)
    if a.op == 'enable':
        return op_enable(d, clip, not o.off)
    if a.op == 'rename':
        return op_rename(d, clip, o.name)
    if a.op == 'split':
        return op_split(d, clip, o.at, not o.no_linked)
    if a.op == 'duplicate':
        return op_duplicate(d, clip, o.to, a.vtrack if a.vtrack else None, a.atrack if a.atrack else None, not o.no_linked)
    raise SystemExit('unknown or not yet implemented operation: %s' % a.op)
