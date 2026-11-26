#!/usr/bin/env python3
"""Inventory of the video effect components in a saved .prproj (read only).

    python3 c9_video_effects_inv.py IN.prproj OUT.json [--clip-names]

Writes one entry per distinct match name: match name, display name, component fields, and every parameter
(index, name, ClassID, type, ParameterControlType, ParameterID, default = StartKeyframe value text, bounds,
whether a blob/ref sits in the component). Standard library only.
"""
import gzip, re, sys, json

CLS = {'fe47129e-6c94-4fc0-95d5-c056a517aaf3': 'float', 'cc12343e-f113-4d3b-ae05-b287db77d461': 'bool',
       '6e02e8bb-2569-46b2-8ab1-4ab11c43e9c8': 'int/enum', 'ca81d347-309b-44d2-acc7-1c572efb973c': 'point'}


def main(inp, out):
    t = gzip.open(inp).read().decode('utf-8')
    objs = {m.group(2): m.group(0) for m in re.finditer(r'\n\t<(\w+) ObjectID="(\d+)"[^>]*>.*?\n\t</\1>', t, re.S)}
    res = {}
    for oid, x in objs.items():
        if not x.lstrip().startswith('<VideoFilterComponent'):
            continue
        mn = re.search(r'<MatchName>([^<]*)', x)
        if not mn:
            continue
        mn = mn.group(1)
        dn = re.search(r'<DisplayName>([^<]*)', x)
        e = res.setdefault(mn, {'match_name': mn, 'display_name': dn.group(1) if dn else None, 'instances': 0,
                                'component_tags': sorted(set(re.findall(r'<(\w+)[ >/]', re.sub(r'<Params.*?</Params>', '', x, flags=re.S)))),
                                'component_oid_example': oid})
        e['instances'] += 1
        if 'params' in e:
            continue
        ps = []
        for pi, r in re.findall(r'<Param Index="(\d+)" ObjectRef="(\d+)"', x):
            px = objs[r]
            cls = re.search(r'ClassID="([^"]+)"', px).group(1)
            g = lambda tag: (re.search(r'<%s>([^<]*)' % tag, px) or [None, None])[1]
            sk = g('StartKeyframe')
            d = {'index': int(pi), 'name': g('Name'), 'class_id': cls, 'type': CLS.get(cls, 'other:' + px.lstrip()[1:px.lstrip().index(' ')]),
                 'element': px.lstrip()[1:px.lstrip().index(' ')], 'control_type': g('ParameterControlType'), 'parameter_id': g('ParameterID'),
                 'default': sk.split(',')[1] if sk else None, 'start_keyframe': sk, 'lower': g('LowerBound'), 'upper': g('UpperBound'),
                 'lower_ui': g('LowerUIBound'), 'upper_ui': g('UpperUIBound')}
            ex = sorted(set(re.findall(r'<(\w+)[ >/]', px)) - {'Name', 'ParameterControlType', 'ParameterID', 'StartKeyframe', 'LowerBound', 'UpperBound', 'LowerUIBound', 'UpperUIBound', 'IsTimeVarying', 'Keyframes'} - {d['element']})
            if ex:
                d['other_tags'] = ex
            ps.append(d)
        e['params'] = ps
        e['intrinsic'] = '<Intrinsic>true' in x
        e['has_blob'] = 'BinaryHash' in x
        e['video_filter_type'] = (re.search(r'<VideoFilterType>(\d+)', x) or [None, None])[1]
    json.dump(sorted(res.values(), key=lambda e: e['match_name']), open(out, 'w'), indent=1)
    print('%d distinct video effects, %d parameters' % (len(res), sum(len(e.get('params', [])) for e in res.values())))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
