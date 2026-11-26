#!/usr/bin/env python3
"""Compare two .prproj files object by object, to see what one action in Premiere writes.

    prproj_compare.py BEFORE.prproj AFTER.prproj [--full] [--class NAME] [--ignore-view]

Premiere renumbers ObjectIDs on every save, so a text diff of two saves is noise. This tool
matches objects by content instead: each object gets a fingerprint of its own text with every
reference replaced by the fingerprint of the object it points to. Objects whose fingerprint
exists in both files are the same and are not shown. The rest are reported as:

    added     only in AFTER
    removed   only in BEFORE
    changed   paired with the most similar leftover object of the same class; changed lines shown

Options:
    --full          print whole bodies of added and removed objects (default: first 40 lines)
    --class NAME    only report objects of this class (element name), may repeat
    --ignore-view   skip view-state noise: properties named MZ.*, TL.*, Monitor.*, the
                    ProjectViewState, and the Created/Modified build stamps

Reads only. Works on gzip .prproj and on decompressed XML.
"""
import collections, difflib, gzip, hashlib, re, sys

OBJ = re.compile(r'\n\t<([A-Za-z0-9_.]+)((?: [A-Za-z]+="[^"]*")*)\s*(?:/>|>(.*?)\n\t</\1>)', re.S)
REF = re.compile(r'Object(U?)Ref="([^"]*)"')
VIEW = re.compile(r'^\s*<(MZ\.|TL\.|Monitor\.|BuildVersion\.|HSL\.|AMM\.)[^>]*>.*$', re.M)


def load(path):
    raw = open(path, "rb").read()
    text = (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8")
    return text[text.index("<PremiereData"):]


class Project:
    def __init__(self, path, ignore_view):
        self.objs = {}                      # key -> (class, attrs, body)
        self.order = []
        for m in OBJ.finditer(load(path)):
            cls, attrs, body = m.group(1), m.group(2), m.group(3) or ""
            uid = re.search(r'ObjectUID="([^"]*)"', attrs)
            oid = re.search(r'ObjectID="([^"]*)"', attrs)
            if not (uid or oid):
                continue                    # the root pointer <Project ObjectRef="1"/>
            if ignore_view:
                body = VIEW.sub("", body)
                if cls == "ProjectViewState":
                    body = ""
            key = ("U", uid.group(1)) if uid else ("I", oid.group(1))
            self.objs[key] = (cls, re.sub(r' Object(ID|UID)="[^"]*"', "", attrs), body)
            self.order.append(key)
        self.fp = {}
        for key in self.order:
            self.fingerprint(key, ())

    def fingerprint(self, key, stack):
        if key in self.fp:
            return self.fp[key]
        if key not in self.objs:
            return "dangling"
        if key in stack:
            return "cycle"
        cls, attrs, body = self.objs[key]

        def sub(m):
            return 'Ref="%s"' % self.fingerprint(("U" if m.group(1) else "I", m.group(2)), stack + (key,))
        h = hashlib.sha1((cls + attrs + REF.sub(sub, body)).encode()).hexdigest()[:16]
        if "cycle" not in h and not stack:
            self.fp[key] = h
        return h

    def shown(self, key):
        """Body with references made readable: Ref -> <class of the target>."""
        cls, attrs, body = self.objs[key]

        def sub(m):
            t = self.objs.get(("U" if m.group(1) else "I", m.group(2)))
            return 'Ref=<%s>' % (t[0] if t else "dangling")
        return [l for l in REF.sub(sub, body).split("\n") if l.strip()]


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    classes = [argv[i + 1] for i, a in enumerate(argv) if a == "--class"]
    args = [a for a in args if a not in classes]
    if len(args) != 2:
        raise SystemExit(__doc__)
    full, ignore_view = "--full" in argv, "--ignore-view" in argv
    a, b = Project(args[0], ignore_view), Project(args[1], ignore_view)
    fa = collections.Counter(a.fingerprint(k, ()) for k in a.order)
    fb = collections.Counter(b.fingerprint(k, ()) for k in b.order)
    only_a = [k for k in a.order if fb[a.fingerprint(k, ())] == 0]
    only_b = [k for k in b.order if fa[b.fingerprint(k, ())] == 0]
    ca = collections.Counter(a.objs[k][0] for k in a.order)
    cb = collections.Counter(b.objs[k][0] for k in b.order)
    print(f"objects {len(a.order)} -> {len(b.order)}; class counts changed:",
          {c: (ca[c], cb[c]) for c in sorted(set(ca) | set(cb)) if ca[c] != cb[c]} or "none")
    # pair leftovers: same UID first, then most similar of the same class
    pairs, used = [], set()
    for kb in only_b:
        cls = b.objs[kb][0]
        cands = [ka for ka in only_a if ka not in used and a.objs[ka][0] == cls]
        if not cands:
            continue
        if kb in cands:
            best = kb
        else:
            tb = "\n".join(b.shown(kb))
            best = max(cands, key=lambda ka: difflib.SequenceMatcher(None, "\n".join(a.shown(ka)), tb).quick_ratio())
        pairs.append((best, kb)); used.add(best)
    paired_b = {kb for _, kb in pairs}
    want = lambda cls: not classes or cls in classes
    n = 0
    for ka, kb in pairs:
        cls = b.objs[kb][0]
        la, lb = a.shown(ka), b.shown(kb)
        diff = [l for l in difflib.unified_diff(la, lb, lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
        if not diff or not want(cls):
            continue                        # differs only through what it points to
        n += 1
        print(f"\nchanged <{cls}> {kb[1][:36]}")
        for l in diff:
            print("  " + l[0] + " " + l[1:].strip()[:400])
    for label, keys, proj in (("added", [k for k in only_b if k not in paired_b], b),
                              ("removed", [k for k in only_a if k not in used], a)):
        for k in keys:
            cls = proj.objs[k][0]
            if not want(cls):
                continue
            n += 1
            lines = proj.shown(k)
            print(f"\n{label} <{cls}{proj.objs[k][1][:80]}> {k[1][:36]}")
            for l in (lines if full else lines[:40]):
                print("    " + l.strip()[:400])
            if not full and len(lines) > 40:
                print(f"    ... {len(lines) - 40} more lines (--full)")
    print(f"\n{n} objects reported")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
