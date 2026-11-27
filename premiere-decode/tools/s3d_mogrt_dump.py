#!/usr/bin/env python3
"""Read-only: print the Graphic Parameters component of every AE.ADBE Capsule in a .prproj
(PremiereFilterPrivateData decoded, then one line per Param object). Usage: s3d_mogrt_dump.py FILE.prproj"""
import sys, gzip, re, base64, json
t = gzip.open(sys.argv[1]).read().decode('utf8')
for m in re.finditer(r'<VideoFilterComponent [^>]*>.*?</VideoFilterComponent>', t, re.S):
    c = m.group(0)
    if 'AE.ADBE Capsule' not in c: continue
    print('component', re.search(r'ObjectID="(\d+)"', c).group(1))
    b = re.search(r'<PremiereFilterPrivateData[^>]*BinaryHash="([^"]*)"[^>]*>([^<]*)<', c)
    if b:
        raw = base64.b64decode(b.group(2)); s = raw.decode('utf-16-le', 'replace')
        print(' private data hash', b.group(1), 'bytes', len(raw), 'json keys:', re.findall(r'"(\w+)":', s)[:12] if False else '')
        try:
            j = json.loads(s.lstrip('﻿').rstrip('\x00'))
            for p in j['capsuleparams']['capParams']:
                print('  cap', {k: (str(v)[:70]) for k, v in p.items() if k in ('capPropType','capPropName','capPropUIName','capPropDefault','capPropGroupName','capPropIsReadOnly')} or list(p)[:8])
        except Exception as e:
            print(' json parse failed', e, s[:200])
    for pid in re.findall(r'<Param Index="\d+" ObjectRef="(\d+)"', c):
        pm = re.search(r'<(\w*Param) ObjectID="%s" ClassID="([^"]+)".*?\n\t</\1>' % pid, t, re.S)
        if not pm: print('  param', pid, 'NOT FOUND'); continue
        x = pm.group(0)
        nm = re.search(r'<Name>([^<]*)</Name>', x)
        cv = re.search(r'<CurrentValue[^>]*>([^<]{0,60})<', x)
        print('  param', pid, pm.group(1), pm.group(2)[:8], nm.group(1) if nm else '', cv.group(1) if cv else '', 'len', len(x))
