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
DEFAULT_TEMPLATE = os.path.join(HERE, '..', 'seeds', 'c5_fx_templates.prproj')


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


def _reset_levels(text, comp):
    """Set every Level / channel-volume param of a Volume or Channel Volume component to 0 dB (0.17782794): the template's
    values are whatever its author set (the first template had Level 0.3 = +4.5 dB, measured as +8.7 dB on the left channel)."""
    x = fx.obj(text, comp).group(0)
    for r in re.findall(r'<Param Index="(\d+)" ObjectRef="(\d+)"', x):
        if r[0] == '0': continue          # Index 0 = Mute / bypass
        m = fx.obj(text, r[1]); px = m.group(0)
        px = re.sub(r'(<StartKeyframe>-?\d+,)[^,<]*', lambda k: k.group(1) + '0.177827939391', px)
        px = re.sub(r'<CurrentValue>[^<]*', '<CurrentValue>0.17782793939113617', px)
        text = text[:m.start()] + px + text[m.end():]
    return text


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
        text = _reset_levels(text, comp)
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
        p = sub.add_parser(name); p.add_argument('inp'); p.add_argument('out'); OPS[name][0](p)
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


# ---- audio transitions (fades) ------------------------------------------------------------------
# All three types are AudioTransitionTrackItem ClassID 23f687b6-... (the one prproj_edit writes); they differ in
# DisplayName/MatchName and in two trailing fields (captured from Premiere, tests/c5_audio/TR_after.prproj):
#   Constant Power  : no FadeShape fields
#   Constant Gain   : <FadeShapeType>0</FadeShapeType><FadeShapeValue>0</FadeShapeValue>
#   Exponential Fade: <FadeShapeType>0</FadeShapeType><FadeShapeValue>-35</FadeShapeValue>
FADE_TYPES = {'Constant Power': None, 'Constant Gain': 0, 'Exponential Fade': -35}


def _fade_args(p):
    p.add_argument('--clip', required=True); p.add_argument('--side', choices=['head', 'tail'], required=True)
    p.add_argument('--type', choices=list(FADE_TYPES), default='Constant Power'); p.add_argument('--seconds', type=float, required=True)


def _fade_run(text, a):
    import tempfile, prproj_edit as pe
    tmp = tempfile.mkdtemp(); src = os.path.join(tmp, 'in.prproj'); fx.save(text, src)
    pr = pe.Proj(src)
    pe.op_fade_add(pr, a.clip, a.side, seconds=a.seconds)
    after, body = pr.inserts[-1]
    body = body.replace('<DisplayName>Constant Power</DisplayName>', '<DisplayName>%s</DisplayName>' % a.type)
    body = body.replace('<MatchName>Constant Power</MatchName>', '<MatchName>%s</MatchName>' % a.type)
    if FADE_TYPES[a.type] is not None:
        body = body.replace('</AudioChannelLayout>\n\t</AudioTransitionTrackItem>', '</AudioChannelLayout>\n\t\t<FadeShapeType>0</FadeShapeType>\n\t\t<FadeShapeValue>%d</FadeShapeValue>\n\t</AudioTransitionTrackItem>' % FADE_TYPES[a.type])
        assert 'FadeShapeValue' in body
    pr.inserts[-1] = (after, body)
    return pr.render(), 'fade %s %s %.3f s on clip %s' % (a.type, a.side, a.seconds, a.clip)


# ---- track mute ------------------------------------------------------------------------------------
# AudioClipTrack/AudioTrack/ComponentOwner chain -> AudioFader -> param 'Mute' (Index 1). Unmuted: param has only Name + RangeLocked.
# Muted (captured, M_s2_mute.prproj): <StartKeyframe>-91445760000000000,true,0,0,0,0,0,0</StartKeyframe><CurrentValue>true</CurrentValue> before <Name>Mute</Name>.
def _mute_args(p):
    p.add_argument('--track', type=fx._trk, required=True, help='0 = A1, or uid:<chars of the AudioClipTrack ObjectUID>')
    p.add_argument('--mute', choices=['true', 'false'], default='true')


def _mute_run(text, a):
    pid = fx._chain_param(text, fx.track_chain(text, a.track), 'AudioFader', 'Mute')
    pm = fx.obj(text, pid); pb = pm.group(0)
    pb = re.sub(r'\s*<StartKeyframe>[^<]*</StartKeyframe>', '', pb); pb = re.sub(r'\s*<CurrentValue>[^<]*</CurrentValue>', '', pb)
    if a.mute == 'true':
        pb = pb.replace('<Name>Mute</Name>', '<StartKeyframe>-91445760000000000,true,0,0,0,0,0,0</StartKeyframe>\n\t\t<CurrentValue>true</CurrentValue>\n\t\t<Name>Mute</Name>', 1)
    return text[:pm.start()] + pb + text[pm.end():], 'track %s mute %s' % (a.track, a.mute)


# ---- ducking ------------------------------------------------------------------------------------------
# setup_ducking writes ordinary Level keyframes (same XML as fxcodec 'keys'; compared D_s1 (server) with D_keys (this op): same ticks,
# same slopes, values equal to float32). Key list: (0, base), per window (start - fade, base), (start, ducked), (end, ducked), (end + fade, base), (clip end, base).
def _duck_args(p):
    p.add_argument('--clip', required=True); p.add_argument('--base-db', type=float, default=0.0)
    p.add_argument('--window', action='append', required=True, metavar='START:END:DUCKED_DB', help='seconds in the clip; repeatable, non-overlapping')
    p.add_argument('--fade', type=float, default=0.2, help='seconds (server default 0.2)'); p.add_argument('--length', type=float, required=True, help='clip length in seconds')


def _duck_run(text, a):
    keys = [(0.0, a.base_db)]
    for w in sorted(tuple(float(v) for v in x.split(':')) for x in a.window):
        s, e, d = w
        keys += [(max(s - a.fade, 0.0), a.base_db), (s, d), (e, d), (min(e + a.fade, a.length), a.base_db)]
    keys.append((a.length, a.base_db))
    out = []
    for k in keys:
        if not out or k[0] > out[-1][0] or (k[0] == out[-1][0] and k[1] != out[-1][1]): out.append(k)
    text, _ = materialize(text, a.clip, fx.load(DEFAULT_TEMPLATE))   # a clip straight from Premiere has no explicit Volume component to key
    text = fx.set_clip_level(text, a.clip, keys=out)
    cx = fx.obj(text, fx._volume_comp(text, a.clip)).group(0)   # a cloned Level param carries IsTimeVarying false: Premiere then ignores the keys
    pm = fx.obj(text, [p for p in fx.comp_params(text, cx) if p[2] == 'Level'][0][1])
    text = text[:pm.start()] + pm.group(0).replace('<IsTimeVarying>false</IsTimeVarying>', '<IsTimeVarying>true</IsTimeVarying>') + text[pm.end():]
    return text, 'ducking %d windows on clip %s (%d keys)' % (len(a.window), a.clip, len(out))


def _keys_args(p):
    p.add_argument('--clip', required=True)
    p.add_argument('--key', action='append', required=True, metavar='SEC:DB', help='seconds in the clip : dB; repeatable')


def _keys_run(text, a):
    """add_audio_keyframes by file: arbitrary Volume Level keys on a clip (same XML as duck)."""
    keys = sorted(tuple(float(v) for v in k.split(':')) for k in a.key)
    text, _ = materialize(text, a.clip, fx.load(DEFAULT_TEMPLATE))
    text = fx.set_clip_level(text, a.clip, keys=keys)
    cx = fx.obj(text, fx._volume_comp(text, a.clip)).group(0)
    pm = fx.obj(text, [p for p in fx.comp_params(text, cx) if p[2] == 'Level'][0][1])
    text = text[:pm.start()] + pm.group(0).replace('<IsTimeVarying>false</IsTimeVarying>', '<IsTimeVarying>true</IsTimeVarying>') + text[pm.end():]
    return text, 'Level keys on clip %s (%d keys)' % (a.clip, len(keys))


OPS = {'fade': (_fade_args, _fade_run), 'mute-track': (_mute_args, _mute_run), 'duck': (_duck_args, _duck_run), 'keys': (_keys_args, _keys_run)}

if __name__ == '__main__':
    main(sys.argv[1:])
