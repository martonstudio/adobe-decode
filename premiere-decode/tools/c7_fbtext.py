#!/usr/bin/env python3
"""c7_fbtext: change the text of a Premiere FlatBuffers text blob (Source Text of a graphic written by Premiere, caption Block
FormattedTextData) and keep the buffer valid when the string length changes.

Blob layout (read from Premiere-made blobs): u64 byteLength (= len(blob) - 12 ... see below), u32 0x11223344, then a FlatBuffer
that starts at byte 12 (root uoffset at byte 12; all offsets are relative to the word's own position, FlatBuffers rules).
The text is a FlatBuffers string (u32 length, bytes, NUL, padding to 4). Changing its padded size shifts everything after it:
every uoffset that crosses the string and every table-to-vtable soffset that crosses it is corrected. Which words are offsets is
found by walking the table graph from the root (a 4-byte field is an offset when it lands on a table, string or vector).
Oracle: tests/c7_graphics_captions has Premiere-made blobs with the same layout and different text lengths; the self-test
(`python3 c7_fbtext.py selftest A.prproj B.prproj`) rebuilds one from the other and compares bytes.
"""
import struct, sys, re, gzip, base64

def u16(b, p): return struct.unpack_from('<H', b, p)[0]
def u32(b, p): return struct.unpack_from('<I', b, p)[0]
def i32(b, p): return struct.unpack_from('<i', b, p)[0]

def is_string(b, q):
    if q % 4 or q + 4 > len(b): return False
    n = u32(b, q)
    return 0 <= n < 100000 and q + 4 + n < len(b) and b[q + 4 + n] == 0

def table_info(b, q):
    """(vtable pos, vtable size, table size, [slot offsets]) or None"""
    if q % 4 or q + 4 > len(b): return None
    vt = q - i32(b, q)
    if vt < 0 or vt + 4 > len(b): return None
    vs, ts = u16(b, vt), u16(b, vt + 2)
    if vs < 4 or vs % 2 or vt + vs > len(b) or ts < 4 or q + ts > len(b): return None
    offs = [u16(b, vt + 4 + 2 * i) for i in range((vs - 4) // 2)]
    if any(o and (o < 4 or o + 1 > ts) for o in offs): return None
    return vt, vs, ts, offs

def walk(b):
    """returns (uoffset word positions, tables [(q, vt)])"""
    uoffs, tables, seen = [], [], set()
    def visit(q):
        if q in seen: return
        info = table_info(b, q)
        if not info: return
        seen.add(q)
        vt, vs, ts, offs = info
        tables.append((q, vt))
        srt = sorted(set(o for o in offs if o) | {ts})
        for o in offs:
            if not o: continue
            sz = min(x for x in srt if x > o) - o
            p = q + o
            if sz >= 4 and (sz == 4 or sz > 4) and p % 4 == 0:
                v = u32(b, p)
                t = p + v
                if v and v % 4 == 0 and 4 <= v < len(b) and t < len(b):
                    if table_info(b, t) and t not in seen:
                        uoffs.append(p); visit(t); continue
                    if is_string(b, t) and not table_info(b, t):
                        uoffs.append(p); continue
                    # vector of offsets
                    n = u32(b, t) if t + 4 <= len(b) else 0
                    if 0 < n < 64 and t + 4 + 4 * n <= len(b) and all(
                            (t + 4 + 4 * i + u32(b, t + 4 + 4 * i)) < len(b) and u32(b, t + 4 + 4 * i) % 4 == 0 and
                            (table_info(b, t + 4 + 4 * i + u32(b, t + 4 + 4 * i)) or is_string(b, t + 4 + 4 * i + u32(b, t + 4 + 4 * i)))
                            for i in range(n)):
                        uoffs.append(p)
                        for i in range(n):
                            ep = t + 4 + 4 * i
                            uoffs.append(ep)
                            tt = ep + u32(b, ep)
                            if table_info(b, tt): visit(tt)
    root = 12 + u32(b, 12)
    visit(root)
    uoffs.append(12)
    return sorted(set(uoffs)), tables

def scan(b, X):
    """words that must be corrected when bytes are inserted at X: uoffsets crossing X and soffsets (table, vtable) crossing X"""
    uoffs, tables = [], []
    n = len(b)
    for p in range(12, n - 3, 4):
        v = u32(b, p)
        t = p + v
        if p < X <= t < n and v % 4 == 0 and v >= 4 and (table_info(b, t) or is_string(b, t) or is_vec(b, t)):
            uoffs.append(p)
        s = i32(b, p)
        if s != 0 and p > 4:
            vt = p - s
            if 0 < vt < n - 4 and vt % 2 == 0 and ((p < X <= vt) or (vt < X <= p)):
                info = table_info(b, p)
                if info and info[0] == vt:
                    tables.append((p, vt))
    return uoffs, tables

def is_vec(b, t):
    if t + 4 > len(b): return False
    n = u32(b, t)
    return 0 < n < 4096 and t + 4 + 4 * n <= len(b)

def strings(b):
    """[(position, text)] of every length-prefixed printable string in the blob"""
    out = []
    for q in range(12, len(b) - 5, 2):
        n = u32(b, q)
        if 1 <= n < 2000 and q + 4 + n < len(b) and b[q + 4 + n] == 0:
            try:
                tx = b[q + 4:q + 4 + n].decode('utf-8')
            except UnicodeDecodeError:
                continue
            if tx.isprintable():
                out.append((q, tx))
    return out

def find_text(b, text):
    n = len(text.encode('utf-8'))
    pat = struct.pack('<I', n) + text.encode('utf-8') + b'\0'
    i = b.find(pat)
    return i

def set_text(b, old, new):
    """replace the string `old` by `new` in blob b (bytes) and fix offsets; returns new blob"""
    b = bytearray(b)
    q = find_text(bytes(b), old)
    if q < 0: raise ValueError('text %r not found' % old)
    def end_of(n):
        # the string is followed by a 2-aligned vtable whose table is 4-aligned: its end is the first e >= q+4+n+1 with e % 4 == 2
        e = q + 4 + n + 1
        while e % 4 != 2:
            e += 1
        return e
    nb = new.encode('utf-8')
    X = end_of(len(old.encode()))    # first byte after the old padded string
    X2 = end_of(len(nb))
    olds = X - q; news = X2 - q
    delta = news - olds
    uoffs, tables = scan(bytes(b), X)
    out = bytearray(b[:q]) + struct.pack('<I', len(nb)) + nb + b'\0' * (X2 - q - 4 - len(nb)) + b[X:]
    def newpos(p): return p if p < X else p + delta
    # uoffsets (forward, relative to the word)
    for p in uoffs:
        t = p + u32(b, p)
        nt = t if t < X else t + delta
        struct.pack_into('<I', out, newpos(p), nt - newpos(p))
    # table -> vtable soffsets (signed, vtable = table - soffset)
    for (tq, vt) in tables:
        struct.pack_into('<i', out, newpos(tq), newpos(tq) - newpos(vt))
    # total length header
    struct.pack_into('<Q', out, 0, len(out) - 12 - 0)
    return bytes(out)

def blobs_of(path, tag='StartKeyframeValue'):
    t = gzip.decompress(open(path, 'rb').read()).decode()
    return [(h, base64.b64decode(d)) for h, d in re.findall(r'<%s Encoding="base64" BinaryHash="([^"]+)">([^<]+)<' % tag, t)]

if __name__ == '__main__':
    if sys.argv[1] == 'selftest':
        # usage: selftest A.prproj IDXA oldtext  B.prproj IDXB newtext [tag]
        A, ia, olda, B, ib, newb = sys.argv[2:8]
        tag = sys.argv[8] if len(sys.argv) > 8 else 'StartKeyframeValue'
        ba = blobs_of(A, tag)[int(ia)][1]; bb = blobs_of(B, tag)[int(ib)][1]
        r = set_text(ba, olda, newb)
        print('lengths: rebuilt', len(r), 'premiere', len(bb), 'identical' if r == bb else 'DIFFERENT')
        if r != bb:
            d = [(i, r[i], bb[i]) for i in range(min(len(r), len(bb))) if r[i] != bb[i]]
            print(len(d), d[:20])
