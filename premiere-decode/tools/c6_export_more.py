#!/usr/bin/env python3
"""c6_export_more: read-back helpers for interchange exports (standard library only, read-only).
  c6_export_more.py xml-summary SEQ.xml     per track: clipitems (name, start, end, in, out in frames), sequence rate and duration
  c6_export_more.py omf-summary FILE.omf    header signature, size, encapsulated audio chunks (RIFF/FORM), clip-name strings found
"""
import sys, re, struct
import xml.etree.ElementTree as ET

def xml_summary(path):
    root = ET.parse(path).getroot()
    seq = root.find('.//sequence')
    tb = seq.findtext('rate/timebase'); dur = seq.findtext('duration')
    print('sequence %r timebase %s duration %s frames' % (seq.findtext('name'), tb, dur))
    for kind in ('video', 'audio'):
        media = seq.find('media/' + kind)
        if media is None: continue
        for ti, tr in enumerate(media.findall('track')):
            items = tr.findall('clipitem')
            if not items: continue
            print('%s track %d: %d clipitems' % (kind, ti, len(items)))
            for c in items:
                print('   %-28s start %s end %s in %s out %s' % (c.findtext('name'), c.findtext('start'), c.findtext('end'), c.findtext('in'), c.findtext('out')))

def omf_summary(path):
    b = open(path, 'rb').read()
    print('size', len(b), 'head', b[:16].hex(), repr(b[:24]))
    print('OMFI marker', b.count(b'OMFI'), 'RIFF', b.count(b'RIFF'), 'WAVE', b.count(b'WAVE'), 'FORM', b.count(b'FORM'), 'AIFC', b.count(b'AIFC'))
    names = set(m.group(0).decode('latin1') for m in re.finditer(rb'[A-Za-z0-9_\-\.]{4,60}\.(?:wav|mp4|mov|aif)', b))
    print('clip-name strings:', sorted(names))
    for m in re.finditer(rb'RIFF', b):
        o = m.start(); sz = struct.unpack('<I', b[o+4:o+8])[0]
        if b[o+8:o+12] == b'WAVE':
            fmt = b.find(b'fmt ', o, o + 200)
            ch, sr = struct.unpack('<HI', b[fmt+10:fmt+16]) if fmt > 0 else (0, 0)
            bps = struct.unpack('<H', b[fmt+22:fmt+24])[0] if fmt > 0 else 0
            d = b.find(b'data', o, o + 400)
            dsz = struct.unpack('<I', b[d+4:d+8])[0] if d > 0 else 0
            print('WAVE chunk at %d: %d ch %d Hz %d bit, data %d bytes = %.3f s' % (o, ch, sr, bps, dsz, dsz / (ch * sr * bps / 8.0) if ch and sr and bps else 0))

if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('xml-summary', 'omf-summary'): print(__doc__); sys.exit(2)
    (xml_summary if sys.argv[1] == 'xml-summary' else omf_summary)(sys.argv[2])
