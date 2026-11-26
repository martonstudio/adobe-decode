#!/usr/bin/env python3
"""c5_audio.py: audio operations by file that fxcodec.py does not do (area c5_audio).
Usage: python3 c5_audio.py <operation> IN.prproj OUT.prproj [options]     (OUT must be a new file; IN is never written)
Operations:
  materialize --clip ID        turn Premiere's default clip chain (DefaultVol, no <Components>) into the explicit chain
                               Premiere itself writes when the first effect is applied (Volume ID 1, Channel Volume ID 2)
  add-fx --clip ID --fx NAME [--set P=V ...] [--units] [--template T.prproj]
                               materialize if needed, then fxcodec.add_effect. USE THIS instead of `fxcodec.py add` on
                               clips straight from Premiere (fxcodec add orphans the component on a default chain)
  inspect IN                   print sequences' audio tracks, clip ids, components, transitions
Imports helpers from fxcodec.py (not modified). Python 3 standard library only.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fxcodec as fx

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TEMPLATE = os.path.join(HERE, '..', 'tests', 'c5_audio', 'templates', 'fx_templates.prproj')


def chain_id_of(text, item):
    return re.search(r'<Components ObjectRef="(\d+)"', fx.obj(text, item).group(0)).group(1)


def is_default_chain(text, item):
    c = fx.obj(text, chain_id_of(text, item)).group(0)
    return '<DefaultVol>true' in c or '<Components Version="1">' not in c


def _set_comp_id(text, comp, n):
    m = fx.obj(text, comp)
    x = re.sub(r'(</Params>\s*)<ID>\d+</ID>', lambda k: k.group(1) + '<ID>%d</ID>' % n, m.group(0), count=1)
    return text[:m.start()] + x + text[m.end():]


def _template_comp(ttext, name):
    for m in re.finditer(r'\n\t<AudioFilterComponent ObjectID="(\d+)".*?\n\t</AudioFilterComponent>', ttext, re.S):
        mn = re.search(r'<FilterMatchName>([^<]*)', m.group(0))
        if mn and mn.group(1) == name and '<Intrinsic>true' in m.group(0):
            return m.group(1)
    raise KeyError(name)


def materialize(text, item, ttext):
    """Explicit Volume (ID 1) + Channel Volume (ID 2) components and no Default* flags, as Premiere writes after the first
    effect is applied. Stereo clips only (template components are the stereo ones). No-op if already explicit."""
    if not is_default_chain(text, item):
        return text, False
    cid = chain_id_of(text, item)
    m = fx.obj(text, cid); ch = m.group(0)
    ch = re.sub(r'\s*<DefaultVol>[^<]*</DefaultVol>|\s*<DefaultVolumeComponentID>[^<]*</DefaultVolumeComponentID>|\s*<DefaultChannelVolumeComponentID>[^<]*</DefaultChannelVolumeComponentID>', '', ch)
    if '<Components Version="1">' not in ch:
        ch = ch.replace('</Node>', '</Node>\n\t\t\t<Components Version="1">\n\t\t\t</Components>', 1)
    text = text[:m.start()] + ch + text[m.end():]
    for n, name in ((1, 'Internal Volume Stereo'), (2, 'Internal Channel Volume Stereo')):
        text, comp = fx.add_effect(text, item, ttext, _template_comp(ttext, name))
        text = _set_comp_id(text, comp, n)
    return text, True


def add_fx(text, item, fxname, ttext, sets=(), units=False):
    text, mat = materialize(text, item, ttext)
    pre = fx._prefix(fxname)
    tc = None
    for m in re.finditer(r'\n\t<AudioFilterComponent ObjectID="(\d+)"', ttext):
        mn = re.search(r'<FilterMatchName>([^<]*)', fx.obj(ttext, m.group(1)).group(0))
        if mn and mn.group(1).startswith(pre) and not (pre.startswith('Internal') and '<Intrinsic>true' in fx.obj(ttext, m.group(1)).group(0)):
            tc = m.group(1); break
    if not tc:
        raise SystemExit('template has no %s' % fxname)
    text, cid = fx.add_effect(text, item, ttext, tc)
    for kv in sets:
        k, v = kv.rsplit('=', 1)
        text = fx.set_dyn_raw(text, cid, {k: float(v)}) if pre.startswith('1eee85a7') else fx.set_fx(text, cid, k, float(v), units=units)
    return text, cid, mat


def inspect(text):
    for m in re.finditer(r'\n\t<AudioClipTrack ObjectUID="([^"]+)".*?\n\t</AudioClipTrack>', text, re.S):
        items = re.findall(r'<TrackItem Index="\d+" ObjectRef="(\d+)"/>', m.group(0))
        print('track', m.group(1)[:8], 'items', items)
        for it in items:
            try:
                comps = [(mn or '?')[:24] for _, _, mn in fx.clip_components(text, it)]
            except Exception:
                comps = ['(no chain)']
            print('   clip', it, 'default-chain' if is_default_chain(text, it) else 'explicit', comps)


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='c5_audio.py', description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('inspect'); p.add_argument('inp')
    p = sub.add_parser('materialize'); p.add_argument('inp'); p.add_argument('out'); p.add_argument('--clip', required=True)
    p.add_argument('--template', default=DEFAULT_TEMPLATE)
    p = sub.add_parser('add-fx'); p.add_argument('inp'); p.add_argument('out'); p.add_argument('--clip', required=True)
    p.add_argument('--fx', required=True); p.add_argument('--template', default=DEFAULT_TEMPLATE)
    p.add_argument('--set', action='append', default=[]); p.add_argument('--units', action='store_true')
    for name in OPS:
        p = sub.add_parser(name); OPS[name][0](p)
    a = ap.parse_args(argv)
    if a.cmd == 'inspect':
        return inspect(fx.load(a.inp))
    if os.path.abspath(a.inp) == os.path.abspath(a.out) or os.path.exists(a.out):
        sys.exit('OUT must be a new file')
    text = fx.load(a.inp)
    if a.cmd == 'materialize':
        text, did = materialize(text, a.clip, fx.load(a.template)); msg = 'materialized clip %s: %s' % (a.clip, did)
    elif a.cmd == 'add-fx':
        text, cid, did = add_fx(text, a.clip, a.fx, fx.load(a.template), a.set, a.units)
        msg = 'added %s component %s to clip %s (chain materialized: %s)' % (a.fx, cid, a.clip, did)
    else:
        text, msg = OPS[a.cmd][1](text, a)
    chk = fx.check_refs(text)
    if chk['dangling_refs'] or chk['hashes_without_carrier']:
        sys.exit('integrity check failed: %s' % chk)
    fx.save(text, a.out)
    print(msg, '->', a.out, chk)


OPS = {}   # later operations register here: name -> (add_arguments(parser), run(text, args) -> (text, message))

if __name__ == '__main__':
    main(sys.argv[1:])
