#!/usr/bin/env python3
"""Nest and unnest by file edit (area c2a_sequences_tracks). Python 3 stdlib; imports c2a_sequences_tracks and c2b_cut_editing.

    python3 c2a_sequences_tracks_nest.py nest   IN OUT --seq SEQ --name NEST
    python3 c2a_sequences_tracks_nest.py unnest IN OUT --seq SEQ --clip ID

nest: every clip of SEQ moves into a new sequence NEST (clone of SEQ made by c2a `dup-seq`), the clips of SEQ are deleted and
      ONE clip of NEST (video item + linked audio item) is placed in SEQ at 0. Clip positions inside NEST are the old
      positions in SEQ (a gap before the first clip stays inside the nest).
unnest: --clip = ObjectID of the nest's video item in SEQ (printed by c2b_cut_editing.py list). The nest pair is deleted and
      the clips of the nested sequence are placed in SEQ at nest start + clip start (same track numbers as inside the nest,
      source in/out kept). Refuses a trimmed nest and inner clips that are not linked video+audio pairs of equal times.
OUT must not exist; IN is never written; refuses to write on a dangling reference.
"""
import os, re, sys, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fxcodec as fx
import c2a_sequences_tracks as c2a
import c2b_cut_editing as c2b
import c2b_cut_editing_ops as c2ops

TPS = c2b.TPS
_orig_streams = c2b.master_streams
_MO = re.compile(r'\n\t\t\t<MarkerOwner Version="1">\n\t\t\t\t<Markers ObjectRef="NOMARK"/>\n\t\t\t</MarkerOwner>')


def master_streams(d, master):
    """as c2b.master_streams, but a sequence's master clip has no Markers object (Premiere-made): use the NOMARK placeholder"""
    uid = None
    for k in d.by_tag('MasterClip'):
        nm = re.search(r'\n\t\t<Name>([^<]*)</Name>', d.get(k))
        if k == master or (nm and nm.group(1) == master):
            uid = k
            break
    if uid is None:
        raise SystemExit('master clip not found: %s' % master)
    x = d.get(uid)
    info = dict(uid=uid, name=re.search(r'\n\t\t<Name>([^<]*)</Name>', x).group(1), vclip=None, aclip=None)
    for r in re.findall(r'<Clip Index="\d+" ObjectRef="(\d+)"', x):
        t, cx = d.tag(r), d.get(r)
        mk = re.search(r'<Markers ObjectRef="(\d+)"', cx)
        if t == 'VideoClip':
            info['vclip'] = r
            info['vmarkers'] = mk.group(1) if mk else 'NOMARK'
            info['vsrc'] = re.search(r'<Source ObjectRef="(\d+)"', cx).group(1)
            info['vdur'] = int(re.search(r'<OriginalDuration>(\d+)</OriginalDuration>', d.get(info['vsrc'])).group(1))
        elif t == 'AudioClip':
            info['aclip'] = r
            info['amarkers'] = mk.group(1) if mk else 'NOMARK'
            info['asrc'] = re.search(r'<Source ObjectRef="(\d+)"', cx).group(1)
            info['adur'] = int(re.search(r'<OriginalDuration>(\d+)</OriginalDuration>', d.get(info['asrc'])).group(1))
            info['nch'] = len(re.findall(r'<SecondaryContentItem Index', cx))
            info['layout'] = re.search(r'<AudioChannelLayout>([^<]*)</AudioChannelLayout>', cx).group(1)
    return info


def _strip(fn):
    def w(d, ms, inp, outp):
        oid, xml = fn(d, ms, inp, outp)
        return oid, _MO.sub('', xml)
    return w


c2b.master_streams = master_streams
c2b.make_use_video = _strip(c2b.make_use_video)
c2b.make_use_audio = _strip(c2b.make_use_audio)


def _items(d, seq):
    tr = d.seq_tracks(seq)
    out = []
    for typ in ('v', 'a'):
        for n, t in enumerate(tr[typ]):
            for i in d.track_items(t):
                out.append((typ, n, i))
    return out


def op_nest(text, seqname, nestname):
    d = c2b.Doc(text)
    seq = d.seq(seqname)
    items = _items(d, seq)
    if not items:
        raise SystemExit('sequence %s has no clips' % seqname)
    d1 = c2a.Doc(text)
    c2a.op_dup_seq(d1, {'seq': seqname, 'name': nestname})
    d = c2b.Doc(d1.t)
    seq = d.seq(seqname)
    for typ, n, i in items:
        try:
            d.tag(i)
        except KeyError:
            continue                       # removed with its linked partner
        c2ops.op_delete(d, i, ripple=False, linked=True)
    inner = d.seq(nestname)
    end = c2b.refresh_seq_duration(d, inner)
    msg = c2b.op_place(d, nestname, 0.0, 0, 0, 0.0, None, seqname)
    return d.t, 'nested %d items of %s into sequence %s (%.3f s): %s' % (len(items), seqname, nestname, end / TPS, msg)


def _nest_inner(d, item):
    """sequence uid of the nested sequence a track item points at"""
    x = d.get(item)
    sub = re.search(r'<SubClip ObjectRef="(\d+)"', x).group(1)
    mc = re.search(r'<MasterClip ObjectURef="([^"]+)"', d.get(sub)).group(1)
    for r in re.findall(r'<Clip Index="\d+" ObjectRef="(\d+)"', d.get(mc)):
        src = re.search(r'<Source ObjectRef="(\d+)"', d.get(r))
        sx = d.get(src.group(1)) if src else ''
        m = re.search(r'<Sequence ObjectURef="([^"]+)"', sx)
        if m:
            return m.group(1)
    raise SystemExit('item %s is not a nested sequence' % item)


def op_unnest(text, seqname, clip):
    d = c2b.Doc(text)
    seq = d.seq(seqname)
    inner = _nest_inner(d, clip)
    inf = d.item_info(clip)
    nstart = inf['start']
    fam = [str(clip)] + [str(p) for p in d.partners(clip)]
    last = 0
    pairs = []
    itr = d.seq_tracks(inner)
    for n, t in enumerate(itr['v']):
        for i in d.track_items(t):
            ii = d.item_info(i)
            last = max(last, ii['end'])
            pr = [p for p in d.partners(i) if d.item_info(p)['tag'].startswith('Audio')]
            if len(pr) != 1:
                raise SystemExit('refuse: inner clip %s is not a linked video+audio pair' % i)
            ai = d.item_info(pr[0])
            if (ai['start'], ai['end'], ai['inp'], ai['outp']) != (ii['start'], ii['end'], ii['inp'], ii['outp']):
                raise SystemExit('refuse: inner clip %s and its audio differ in time' % i)
            an = [k for k, tt in enumerate(itr['a']) if pr[0] in d.track_items(tt)][0]
            pairs.append((n, an, ii))
    for t in itr['a']:
        for i in d.track_items(t):
            last = max(last, d.item_info(i)['end'])
    if inf['inp'] != 0 or abs(inf['outp'] - last) > 1:
        raise SystemExit('refuse: nest clip is trimmed (in %d out %d, nested sequence ends %d)' % (inf['inp'], inf['outp'], last))
    for i in fam:
        try:
            d.tag(i)
        except KeyError:
            continue
        c2ops.op_delete(d, i, ripple=False, linked=True)
    for vn, an, ii in pairs:
        c2b.op_place(d, ii['name'], (nstart + ii['start']) / TPS, vn, an, ii['inp'] / TPS, ii['outp'] / TPS, seqname)
    c2b.refresh_seq_duration(d, d.seq(seqname))
    return d.t, 'unnested sequence into %s: nest pair %s removed, %d inner clip pairs placed' % (seqname, fam, len(pairs))


def main(argv):
    if len(argv) < 3 or argv[0] not in ('nest', 'unnest'):
        print(__doc__); return 2
    op, src, dst = argv[:3]
    opt = dict(zip([a[2:] for a in argv[3::2]], argv[4::2]))
    if os.path.exists(dst):
        raise SystemExit('OUT exists: ' + dst)
    text = fx.load(src)
    if op == 'nest':
        t, msg = op_nest(text, opt['seq'], opt['name'])
    else:
        t, msg = op_unnest(text, opt['seq'], opt['clip'])
    chk = fx.check_refs(t)
    if chk['dangling_refs'] or chk['hashes_without_carrier']:
        raise SystemExit('refusing to write: %s' % chk)
    fx.save(t, dst)
    print(msg, '| refs', chk)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
