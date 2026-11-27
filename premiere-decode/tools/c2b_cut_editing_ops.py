"""Operations of c2b_cut_editing.py other than place/list. Called as run(doc, args, rest)."""
import argparse, re, uuid
from c2b_cut_editing import *  # noqa: F401,F403
import c2b_cut_editing as C


def family(d, item):
    """item + its linked partners (all members of every Link containing it)."""
    out = [str(item)]
    for x in d.partners(item):
        if x not in out:
            out.append(x)
    return out


def seq_of_item(d, item):
    return d.seq_of_track(d.track_of_item(item))


def overlaps(d, tuid, skip, start, end):
    for i in d.track_items(tuid):
        if i in skip:
            continue
        s, e = d.times(i)
        if s < end and start < e:
            return i
    return None


def shift_item(d, item, new_start):
    s, e = d.times(item)
    d.set(item, set_times(d.get(item), new_start, new_start + (e - s)))


def op_move(d, clip, to=None, by=None, track=None, linked=True):
    seq = seq_of_item(d, clip)
    frame = d.frame_ticks(seq)
    s0, e0 = d.times(clip)
    ns = snap(int(to * TPS), frame) if to is not None else s0 + snap(int(by * TPS), frame)
    delta = ns - s0
    fam = family(d, clip) if linked else [str(clip)]
    moved = {}
    for i in fam:
        s, e = d.times(i)
        moved[i] = (s + delta, e + delta)
    # collision check on each own track
    for i, (s, e) in moved.items():
        tuid = d.track_of_item(i)
        if i == str(clip) and track is not None:
            tr = d.seq_tracks(seq)['v' if d.tag(i).startswith('Video') else 'a']
            tuid = tr[track]
        hit = overlaps(d, tuid, set(fam), s, e)
        if hit:
            raise SystemExit('destination overlaps item %s on its track' % hit)
    for i, (s, e) in moved.items():
        d.set(i, set_times(d.get(i), s, e))
    if track is not None:
        old = d.track_of_item(clip)
        typ = 'v' if d.tag(clip).startswith('Video') else 'a'
        new = d.seq_tracks(seq)[typ][track]
        if new != old:
            write_track_list(d, old, [x for x in d.track_items(old) if x != str(clip)])
            write_track_list(d, new, d.track_items(new) + [str(clip)])
    for tuid in {d.track_of_item(i) for i in fam}:
        write_track_list(d, tuid, d.track_items(tuid))
    refresh_seq_duration(d, seq)
    return 'moved %s by %+.3fs to start %.3fs (family %s)%s' % (clip, delta / TPS, ns / TPS, fam,
                                                              '' if track is None else ' track index %d' % track)


def op_trim(d, clip, in_by=0.0, out_by=0.0, anchor='start', linked=True):
    """in_by: source in point moves later by this many seconds; out_by: source out moves by this (negative = earlier).
    anchor start: timeline start stays, end follows; anchor end: end stays, start follows (ripple-free edge trim)."""
    seq = seq_of_item(d, clip)
    frame = d.frame_ticks(seq)
    fam = family(d, clip) if linked else [str(clip)]
    di, do = snap(int(in_by * TPS), frame), snap(int(out_by * TPS), frame)
    for i in fam:
        inf = d.item_info(i)
        ni, no = inf['inp'] + di, inf['outp'] + do
        if no <= ni:
            raise SystemExit('trim leaves no duration')
        dur = no - ni
        if anchor == 'start':
            ns, ne = inf['start'], inf['start'] + dur
        else:
            ns, ne = inf['end'] - dur, inf['end']
        d.set(inf['clip'], set_in_out(d.get(inf['clip']), ni, no))
        d.set(i, set_times(d.get(i), ns, ne))
        tuid = d.track_of_item(i)
        hit = overlaps(d, tuid, set(fam), ns, ne)
        if hit:
            raise SystemExit('trim overlaps item %s' % hit)
        write_track_list(d, tuid, d.track_items(tuid))
    refresh_seq_duration(d, seq)
    return 'trimmed %s: source in %+.3fs, out %+.3fs, anchor %s (family %s)' % (clip, di / TPS, do / TPS, anchor, fam)


def drop_item(d, item):
    """remove the item and the objects only it owns (SubClip, per-use Clip, SecondaryContents, component chain). Track
    lists and links are the caller's job."""
    x = d.get(item)
    inf = d.item_info(item)
    chain = re.search(r'<Components ObjectRef="(\d+)"', x).group(1)
    cx = d.get(inf['clip'])
    gone = [item, inf['sub'], inf['clip'], chain] + re.findall(r'<SecondaryContentItem Index="\d+" ObjectRef="(\d+)"', cx)
    # components and their params owned by the chain
    chx = d.get(chain)
    comps = re.findall(r'<Component Index="\d+" ObjectRef="(\d+)"', chx)
    for c in comps:
        gone.append(c)
        gone += re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"', d.get(c))
    for g in gone:
        d.delete(g)
    return gone


def op_delete(d, clip, ripple=False, linked=True):
    seq = seq_of_item(d, clip)
    fam = family(d, clip) if linked else [str(clip)]
    info = {}
    for i in fam:
        tuid = d.track_of_item(i)
        s, e = d.times(i)
        info[i] = (tuid, s, e)
    # links: remove the deleted items from every link; drop links that end up with < 2 members
    for i in fam:
        for lid, mem in d.links(i):
            rest = [m for m in mem if m not in fam]
            if len(rest) < 2:
                links = [l for l in seq_links(d, seq) if l != lid]
                write_links(d, seq, links)
                d.delete(lid)
            else:
                d.set(lid, re.sub(r'<TrackItems Version="1">.*?</TrackItems>', lambda m: '<TrackItems Version="1">' + ''.join(
                    '\n\t\t\t\t<TrackItem Index="%d" ObjectRef="%s"/>' % (n, r) for n, r in enumerate(rest)) + '\n\t\t\t</TrackItems>', d.get(lid), flags=re.S))
    for i in fam:
        tuid = info[i][0]
        write_track_list(d, tuid, [x for x in d.track_items(tuid) if x != i])
    gone = 0
    for i in fam:
        gone += len(drop_item(d, i))
    if ripple:
        tr = d.seq_tracks(seq)
        for i, (tuid, s, e) in info.items():
            gap = e - s
            for it in d.track_items(tuid):
                ss, ee = d.times(it)
                if ss >= e:
                    d.set(it, set_times(d.get(it), ss - gap, ee - gap))
            write_track_list(d, tuid, d.track_items(tuid))
    refresh_seq_duration(d, seq)
    return '%s %s (%d objects removed)' % ('ripple deleted' if ripple else 'deleted', fam, gone)


def op_unlink(d, clip):
    seq = seq_of_item(d, clip)
    ls = d.links(clip)
    if not ls:
        raise SystemExit('item has no link')
    links = seq_links(d, seq)
    for lid, mem in ls:
        links = [l for l in links if l != lid]
        d.delete(lid)
    write_links(d, seq, links)
    return 'unlinked %s (links removed: %s)' % (clip, [l for l, m in ls])


def op_link(d, clips):
    seq = seq_of_item(d, clips[0])
    for c in clips:
        if d.links(c):
            raise SystemExit('item %s is already linked' % c)
    lid = d.new_id()
    d.append(link_xml(lid, clips))
    write_links(d, seq, seq_links(d, seq) + [str(lid)])
    return 'linked %s in Link %d' % (clips, lid)


def op_paste(d, src, tgt):
    """Paste attributes: the target item gets a copy of the source item's component chain
    (every referenced object cloned under new ObjectIDs; the old target chain is deleted)."""
    if d.tag(src) != d.tag(tgt):
        raise SystemExit('source and target must be the same track type')
    ref = lambda i: re.search(r'<Components ObjectRef="(\d+)"', d.get(i)).group(1)
    sch, tch = ref(src), ref(tgt)
    seen, todo = [], [sch]
    while todo:
        k = todo.pop()
        if k in seen:
            continue
        seen.append(k)
        todo += re.findall(r'ObjectRef="(\d+)"', d.get(k))
    new = {k: str(d.new_id()) for k in seen}
    for k in seen:
        x = d.get(k)
        x = re.sub(r'(<\w+ ObjectID=")%s(")' % k, lambda m: m.group(1) + new[k] + m.group(2), x, count=1)
        x = re.sub(r' ObjectUID="[^"]*"', lambda m: ' ObjectUID="%s"' % uuid.uuid4(), x, count=1)
        x = re.sub(r'ObjectRef="(\d+)"', lambda m: 'ObjectRef="%s"' % new.get(m.group(1), m.group(1)), x)
        d.append(x)
    d.set(tgt, d.get(tgt).replace('<Components ObjectRef="%s"' % tch, '<Components ObjectRef="%s"' % new[sch], 1))
    old = [tch]
    for r in re.findall(r'ObjectRef="(\d+)"', d.get(tch)):
        old.append(r)
    for k in old:
        d.delete(k)
    return 'pasted attributes %s -> %s (%d objects cloned, %d old deleted)' % (src, tgt, len(seen), len(old))


def run(d, a, rest):
    p = argparse.ArgumentParser()
    p.add_argument('--to', type=float)
    p.add_argument('--by', type=float)
    p.add_argument('--track', type=int)
    p.add_argument('--in-by', type=float, default=0.0)
    p.add_argument('--out-by', type=float, default=0.0)
    p.add_argument('--anchor', default='start')
    p.add_argument('--at', type=float)
    p.add_argument('--ripple', action='store_true')
    p.add_argument('--no-linked', action='store_true')
    p.add_argument('--name')
    p.add_argument('--percent', type=float)
    p.add_argument('--keep-order', action='store_true')
    p.add_argument('--from', dest='from_s', type=float)
    p.add_argument('--on', action='store_true')
    p.add_argument('--off', action='store_true')
    o = p.parse_args(rest)
    clip = a.clip[0] if a.clip else None
    if a.op == 'move':
        return op_move(d, clip, o.to, o.by, o.track, not o.no_linked)
    if a.op == 'trim':
        return op_trim(d, clip, o.in_by, o.out_by, o.anchor, not o.no_linked)
    if a.op == 'delete':
        return op_delete(d, clip, o.ripple, not o.no_linked)
    if a.op == 'unlink':
        return op_unlink(d, clip)
    if a.op == 'link':
        return op_link(d, a.clip)
    if a.op == 'paste':
        return op_paste(d, a.clip[0], a.clip[1])
    try:
        import c2b_cut_editing_more as M
    except ImportError:
        M = None
    if M and hasattr(M, 'run'):
        return M.run(d, a, o)
    raise SystemExit('unknown or not yet implemented operation: %s' % a.op)
