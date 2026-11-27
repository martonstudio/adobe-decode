#!/usr/bin/env python3
"""c1_ingest: Project panel functions by file edit (Premiere closed). Python 3 stdlib only (ffprobe on PATH for add-media and proxy).

    python3 c1_ingest.py <operation> IN.prproj OUT.prproj [options]

Never writes IN; refuses if OUT exists; refuses to write when a reference does not resolve. Edits the XML as text.
Item names: the name shown in the panel (MasterClip/Name); NAME@N picks the Nth match in file order.
    add-media  --template ITEM --file WINPATH --local LOCALPATH [--name N] [--bin BIN] [--frames N]
               clone the import chain of a Premiere-made item of the same kind for another file (ids, GUIDs, FileKey,
               durations from ffprobe, no peak cache). --frames = frame count for an image sequence template.
    relink     --item ITEM --file WINPATH                  change only the path fields of the item's Media objects
    mkbin      --name N [--bin PARENT]                     new bin
    rename     --item ITEM --new NEW                       bin: ProjectItem/Name; clip: MasterClip/Name + ClipName
    move       --item ITEM [--bin TARGET]                  move into a bin (omit --bin = root)
    delete     --item ITEM                                 remove item or bin with contents and chains
    subclip    --template ITEM --name N --tin S --tout S   [--bin BIN]
    smartbin   --name N --operand TEXT                     smart bin (Operator 0)
    interp     --item ITEM [--fps F] [--par N:D] [--field 0|1|2] [--alphaoverride 0|1] [--start SEC]
    start      --item ITEM --start SEC                     start time (Media AlternateStart)
    proxy      --item ITEM --file WINPROXY --local LOCALPROXY   attach;  proxy --item ITEM   detach
    offline    --item ITEM --operand on|off                Media OfflineReason 5
    scratch    --kind capturedvideo|... --file FOLDER|SameAsProject
    ingest     [--operand ACTION] [--ignorealpha 0|1]      IngestSettings Action / Enabled
    import-seq --from SRC.prproj --seq NAME                copy a sequence and everything it reaches from SRC (media already in IN is reused; new media gets a root bin item)
    transfer   --dest FOLDER [--projdir OUTFOLDER]         copy the media files into FOLDER, point every Media path at the copies
    list       IN only: prints items and bins
Windows project folder for RelativePath: --projdir (default C:/adobe_decode/c1_ingest, backslashes).
"""
import gzip, re, sys, os, uuid, json, subprocess, secrets, base64, argparse

TPS = 254016000000

def load(p): return gzip.open(p).read().decode('utf-8')
def save(t, p):
    if os.path.exists(p): sys.exit('refuse: OUT exists: ' + p)
    open(p, 'wb').write(gzip.compress(t.encode('utf-8'), mtime=0))

OBJ = re.compile(r'\n\t<(\w+) Object(U?ID)="([^"]+)"[^>]*?(?:/>|>.*?\n\t</\1>)', re.S)

def objects(t):
    """list of (start, end, tag, kind, key) for top-level objects"""
    return [(m.start() + 1, m.end(), m.group(1), m.group(2), m.group(3)) for m in OBJ.finditer(t)]

def index(t):
    d = {}
    for s, e, tag, kind, key in objects(t):
        d[key] = (s, e, tag)
    return d

def max_oid(t):
    return max(int(x) for x in re.findall(r'\n\t<\w+ ObjectID="(\d+)"', t))

def check_refs(t):
    ids = set(re.findall(r'\n\t<\w+ ObjectID="(\d+)"', t)); uids = set(re.findall(r'\n\t<\w+ ObjectUID="([^"]+)"', t))
    # nested scope (inside Project) has its own ids; count only refs outside the Project object
    pm = re.search(r'\n\t<Project ObjectID="1".*?\n\t</Project>', t, re.S)
    rest = t if not pm else t[:pm.start()] + t[pm.end():]
    bad = [r for r in re.findall(r'ObjectRef="(\d+)"', rest) if r not in ids]
    bad += [r for r in re.findall(r'ObjectURef="([^"]+)"', t) if r not in uids]
    return len(bad)

def next_node_id(t):
    m = re.search(r'<NextID>(\d+)</NextID>', t); v = int(m.group(1))
    return t[:m.start()] + '<NextID>%d</NextID>' % (v + 1) + t[m.end():], v

_IC = {}
def index_cache(t):
    k = (id(t), len(t))
    if k not in _IC: _IC.clear(); _IC[k] = index(t)
    return _IC[k]

def find_item(t, name):
    """ClipProjectItem / BinProjectItem / RootProjectItem whose ProjectItem/Name == name -> (uid, tag)"""
    out = []; nth = None
    if '@' in name: name, nth = name.rsplit('@', 1); nth = int(nth)
    for s, e, tag, kind, key in objects(t):
        if tag in ('ClipProjectItem', 'BinProjectItem') and kind == 'UID':
            m = re.search(r'<Name>([^<]*)</Name>', t[s:e])
            shown = m.group(1) if m else None
            if tag == 'ClipProjectItem':   # the panel shows MasterClip/Name; ProjectItem/Name keeps the first name
                mc = re.search(r'<MasterClip ObjectURef="([^"]+)"', t[s:e])
                if mc:
                    ms, me, _ = index_cache(t)[mc.group(1)]
                    mm = re.search(r'<Name>([^<]*)</Name>', t[ms:me])
                    if mm: shown = mm.group(1)
            if shown == name: out.append((key, tag))
    if nth: out = out[nth - 1:nth]
    if len(out) != 1: sys.exit('item %r: %d matches (use NAME@N, N = 1-based file order)' % (name, len(out)))
    return out[0]

def container_of(t, uid):
    """UID of the bin/root whose Items list holds uid"""
    for s, e, tag, kind, key in objects(t):
        if tag in ('BinProjectItem', 'RootProjectItem') and 'ObjectURef="%s"' % uid in t[s:e]:
            return key
    return None

def add_to_container(t, cont_uid, new_uid):
    s, e, tag = index(t)[cont_uid]
    x = t[s:e]
    n = len(re.findall(r'<Item Index="\d+" ObjectURef', x))
    line = '<Item Index="%d" ObjectURef="%s"/>' % (n, new_uid)
    if '<Items Version="1">' in x:
        x2 = re.sub(r'(</Items>)', lambda m: '\t' + line + '\n\t\t\t' + m.group(1), x, count=1)
    else:  # empty container: no Items element yet
        x2 = re.sub(r'(<ProjectItemContainer Version="1">)(\s*)(</ProjectItemContainer>)',
                    lambda m: m.group(1) + '\n\t\t\t<Items Version="1">\n\t\t\t\t' + line + '\n\t\t\t</Items>\n\t\t' + m.group(3), x, count=1)
        if x2 == x:
            x2 = x.replace('</' + tag + '>', '\t<ProjectItemContainer Version="1">\n\t\t\t<Items Version="1">\n\t\t\t\t' + line + '\n\t\t\t</Items>\n\t\t</ProjectItemContainer>\n\t</' + tag + '>')
    return t[:s] + x2 + t[e:]

def remove_from_container(t, cont_uid, uid):
    s, e, tag = index(t)[cont_uid]
    x = t[s:e]
    x = re.sub(r'\s*<Item Index="\d+" ObjectURef="%s"/>' % re.escape(uid), '', x)
    # renumber
    c = [0]
    def ren(m):
        r = '<Item Index="%d" ObjectURef="%s"/>' % (c[0], m.group(1)); c[0] += 1; return r
    x = re.sub(r'<Item Index="\d+" ObjectURef="([^"]+)"/>', ren, x)
    return t[:s] + x + t[e:]

def closure(t, root_key, idx=None):
    idx = idx or index(t)
    seen = []; todo = [root_key]
    while todo:
        k = todo.pop(0)
        if k in seen: continue
        seen.append(k)
        s, e, tag = idx[k]
        x = t[s:e]
        for r in re.findall(r'ObjectRef="(\d+)"', x) + re.findall(r'ObjectURef="([^"]+)"', x):
            if r in idx and r not in seen: todo.append(r)
    return seen

def probe(local):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', local]))
    return j

def ticks(sec): return int(round(sec * TPS))

def fs_mtime_us(local): return int(os.stat(local).st_mtime * 1e6)

def rand_state():
    h = secrets.token_hex(12)
    return '%s-%s-%s-%s-%s00000024' % (h[:8], h[8:12], h[12:16], h[16:20], h[20:24])

def b64_utf16(s): return base64.b64encode(s.encode('utf-16le')).decode()

def relpath(winpath, proj_dir=None):
    return winpath  # replaced by caller

def win_rel(winpath, proj_win_dir):
    """relative path from the project folder (Windows style), as Premiere writes it"""
    a = winpath.replace('/', '\\').split('\\'); b = proj_win_dir.replace('/', '\\').rstrip('\\').split('\\')
    i = 0
    while i < min(len(a) - 1, len(b)) and a[i].lower() == b[i].lower(): i += 1
    return '..\\' * (len(b) - i) + '\\'.join(a[i:])

def set_tag(x, tag, val, add_after=None):
    pat = re.compile(r'(<%s>)[^<]*(</%s>)' % (tag, tag))
    if pat.search(x): return pat.sub(lambda m: m.group(1) + str(val) + m.group(2), x, count=1)
    if add_after:
        return re.sub(r'(<%s>[^<]*</%s>)' % (add_after, add_after), lambda m: m.group(1) + '\n\t\t<%s>%s</%s>' % (tag, val, tag), x, count=1)
    return x

def drop_tag(x, tag):
    return re.sub(r'\n[ \t]*<%s>[^<]*</%s>' % (tag, tag), '', x)

def op_add_media(t, a):
    idx = index(t)
    tk, tag = find_item(t, a.template)
    if tag != 'ClipProjectItem': sys.exit('template is not a clip')
    keys = closure(t, tk, idx)
    nid = max_oid(t) + 1
    newkey = {}
    for k in keys:
        s, e, tg = idx[k]
        if k.isdigit(): newkey[k] = str(nid); nid += 1
        else: newkey[k] = str(uuid.uuid4())
    blocks = []
    pj = probe(a.local)
    vs = [s for s in pj['streams'] if s['codec_type'] == 'video']; au = [s for s in pj['streams'] if s['codec_type'] == 'audio']
    dur = float(pj['format'].get('duration', 0))
    name = a.name or os.path.basename(a.file.replace('\\', '/'))
    winfile = a.file
    filekey = str(uuid.uuid4()); state = rand_state()
    still_like = any('<IsStill>true' in t[idx[q][0]:idx[q][1]] or '<IsNumberedStills>true' in t[idx[q][0]:idx[q][1]] for q in keys)
    for k in keys:
        s, e, tg = idx[k]
        x = t[s:e]
        def rr(m):
            r = m.group(2)
            if r not in newkey: sys.exit('closure leak: %s %s' % (tg, r))
            return m.group(1) + newkey[r] + '"'
        x = re.sub(r'(ObjectU?Ref=")([^"]+)"', rr, x)
        x = re.sub(r'(^\t<%s Object(?:U?ID)=")[^"]+"' % tg, lambda m: m.group(1) + newkey[k] + '"', x, count=1)
        x = re.sub(r'<ClipID>[^<]+</ClipID>', lambda m: '<ClipID>%s</ClipID>' % uuid.uuid4(), x)
        if tg == 'ClipProjectItem':
            x = set_tag(x, 'Name', name)
            t, node = next_node_id(t)
            x = re.sub(r'(<Node Version="1">.*?<ID>)\d+(</ID>)', lambda m: m.group(1) + str(node) + m.group(2), x, count=1, flags=re.S)
        elif tg == 'MasterClip':
            x = set_tag(x, 'Name', name)
            x = re.sub(r'<MasterClipChangeVersion>\d+', '<MasterClipChangeVersion>1', x)
        elif tg == 'ClipLoggingInfo':
            x = set_tag(x, 'ClipName', name)
            x = set_tag(x, 'MediaOutPoint', ticks(dur))
        elif tg == 'Media':
            pdir = a.projdir
            x = set_tag(x, 'FilePath', winfile); x = set_tag(x, 'ActualMediaFilePath', winfile)
            x = set_tag(x, 'RelativePath', win_rel(winfile, pdir)); x = set_tag(x, 'Title', os.path.basename(winfile.replace('\\', '/')))
            x = set_tag(x, 'FileKey', filekey)
            x = re.sub(r'(<ContentAndMetadataState>)[^<]*(</)', lambda m: m.group(1) + state + m.group(2), x)
            x = re.sub(r'(<ModificationState Encoding="base64" BinaryHash=")[^"]*(">)[^<]*(</ModificationState>)',
                       lambda m: m.group(1) + secrets.token_hex(4) + '-' + '-'.join(secrets.token_hex(2) for _ in range(3)) + '-' + secrets.token_hex(2) + '00000054' + m.group(2) + b64_utf16(state) + m.group(3), x)
            x = drop_tag(x, 'MediaFileHistory0'); x = drop_tag(x, 'MediaFileHistory1')
            if a.mtime == 'local': x = set_tag(x, 'CCFileModTime', fs_mtime_us(a.local))
            elif a.mtime == 'drop': x = drop_tag(x, 'CCFileModTime')
        elif tg == 'Markers':
            x = re.sub(r'(<LastContentState>)[^<]*(</)', lambda m: m.group(1) + state + m.group(2), x)
        elif tg == 'VideoStream':
            if not vs: sys.exit('file has no video, template has')
            v = vs[0]
            x = set_tag(x, 'FrameRect', '0,0,%d,%d' % (v['width'], v['height']))
            if '<IsStill>true' in x:
                pass                      # a still keeps its placeholder duration and the default still frame rate
            elif '<IsNumberedStills>true' in x:
                fr = int(re.search(r'<FrameRate>(\d+)', x).group(1))
                x = set_tag(x, 'Duration', fr * a.frames)
            else:
                n, d = [int(q) for q in v['r_frame_rate'].split('/')]
                fr = TPS * d // n
                nf = int(v['nb_frames']) if v.get('nb_frames', '').isdigit() else round(dur * n / d)
                x = set_tag(x, 'FrameRate', fr)
                x = set_tag(x, 'Duration', fr * nf)
        elif tg == 'AudioStream':
            x = set_tag(x, 'Duration', ticks(float(au[0].get('duration', dur))))
            x = drop_tag(x, 'ConformedAudioPath'); x = drop_tag(x, 'PeakFilePath')
        elif tg == 'VideoMediaSource':
            if '<IsStill>' not in t[idx[k][0]:idx[k][1]] and not still_like:
                x = set_tag(x, 'OriginalDuration', vdur_ticks(vs, dur, a))
        elif tg == 'AudioMediaSource':
            x = set_tag(x, 'OriginalDuration', ticks(float(au[0].get('duration', dur))))
        blocks.append((k, x))
    # insert after the template's last object? append before </PremiereData>
    add = ''.join('\t' + x[1:] if False else x for k, x in blocks)
    i = t.rindex('</PremiereData>')
    t = t[:i] + add.lstrip('\n').join(['\n', '']) + '\n' + t[i:] if False else t[:i] + ''.join(x if x.startswith('\n') else '\n' + x for k, x in blocks).lstrip('\n') + '\n' + t[i:]
    # fix leading tab on first object
    cont = container_of(t, tk) or find_root(t)
    if a.bin:
        cont = find_item(t, a.bin)[0]
    t = add_to_container(t, cont, newkey[tk])
    print('add-media: %s -> %d objects cloned from %r (new item uid %s)' % (name, len(keys), a.template, newkey[tk][:8]))
    return t

def vdur_ticks(vs, dur, a):
    v = vs[0]; n, d = [int(q) for q in v['r_frame_rate'].split('/')]
    nf = int(v['nb_frames']) if v.get('nb_frames', '').isdigit() else round(dur * n / d)
    return TPS * d // n * nf

def find_root(t):
    return re.search(r'<RootProjectItem ObjectURef="([^"]+)"', t).group(1)

def op_relink(t, a):
    uid, tag = find_item(t, a.item)
    idx = index(t)
    keys = closure(t, uid, idx)
    pj = probe(a.local) if a.local else None
    n = 0
    for k in keys:
        s, e, tg = idx[k]
        if tg != 'Media': continue
        x = t[s:e]
        x2 = set_tag(x, 'FilePath', a.file); x2 = set_tag(x2, 'ActualMediaFilePath', a.file)
        x2 = set_tag(x2, 'RelativePath', win_rel(a.file, a.projdir)); x2 = set_tag(x2, 'Title', os.path.basename(a.file.replace('\\', '/')))
        x2 = drop_tag(x2, 'MediaFileHistory0'); x2 = drop_tag(x2, 'MediaFileHistory1')
        t = t[:s] + x2 + t[e:]  # lengths change: re-index
        idx = index(t); n += 1
    print('relink: %d Media objects path fields changed on %r' % (n, a.item))
    return t

def new_uid_block(tag, cls, ver, name, extra=''):
    pass

BIN_CLASS = 'dbfd6653-24da-480e-a35e-ba45e9504e4b'
SMART_CLASS = '16113554-3739-46b3-acd5-df0f05c78161'
QUERY_CLASS = 'e9ea13f2-0f80-4593-8fa6-95e2d3deabb1'

def count_items(t, cont_uid):
    s, e, tag = index(t)[cont_uid]
    return len(re.findall(r'<Item Index="\d+" ObjectURef', t[s:e]))

def append_obj(t, xml):
    i = t.rindex('</PremiereData>')
    if not t[:i].endswith('\n'): xml = '\n' + xml   # other tools write the closing tag directly after the last object; objects must start at line start (check_refs, index)
    return t[:i] + xml + '\n' + t[i:]

def parent_uid(t, a):
    return find_item(t, a.bin)[0] if a.bin else find_root(t)

def op_mkbin(t, a):
    cont = parent_uid(t, a)
    n = count_items(t, cont)
    t, node = next_node_id(t)
    uid = str(uuid.uuid4())
    props = '' if (a.bin) else '\n\t\t\t\t<Properties Version="1">\n\t\t\t\t\t<project.icon.view.grid.order>%d</project.icon.view.grid.order>\n\t\t\t\t</Properties>' % n
    xml = ('\t<BinProjectItem ObjectUID="%s" ClassID="%s" Version="1">\n\t\t<ProjectItem Version="1">\n\t\t\t<Node Version="1">%s\n\t\t\t\t<ID>%d</ID>\n\t\t\t</Node>\n\t\t\t<Name>%s</Name>\n\t\t</ProjectItem>\n\t\t<ProjectItemContainer Version="1">\n\t\t</ProjectItemContainer>\n\t</BinProjectItem>'
           % (uid, BIN_CLASS, props, node, a.name))
    xml = xml.replace('Node Version="1">\n\t\t\t\t<Properties', 'Node Version="1">\n\t\t\t\t<Properties') if props else xml
    t = append_obj(t, xml)
    t = add_to_container(t, cont, uid)
    print('mkbin: bin %r node id %d in %s' % (a.name, node, a.bin or 'root'))
    return t

def op_rename(t, a):
    uid, tag = find_item(t, a.item)
    idx = index(t); s, e, _ = idx[uid]; x = t[s:e]
    if tag == 'BinProjectItem':
        x2 = set_tag(x, 'Name', a.new); t = t[:s] + x2 + t[e:]
        print('rename: bin %r -> %r (ProjectItem/Name)' % (a.item, a.new)); return t
    # clip: what Premiere changes is MasterClip/Name and ClipLoggingInfo/ClipName
    mc = re.search(r'<MasterClip ObjectURef="([^"]+)"', x).group(1)
    for k in closure(t, mc, idx):
        s2, e2, tg = idx[k]
        if tg == 'MasterClip': new = set_tag(t[s2:e2], 'Name', a.new)
        elif tg == 'ClipLoggingInfo': new = set_tag(t[s2:e2], 'ClipName', a.new)
        else: continue
        t = t[:s2] + new + t[e2:]; idx = index(t)
    print('rename: clip %r -> %r (MasterClip/Name, ClipLoggingInfo/ClipName; ProjectItem/Name untouched as Premiere does)' % (a.item, a.new))
    return t

def op_move(t, a):
    uid, tag = find_item(t, a.item)
    old = container_of(t, uid)
    new = parent_uid(t, a)
    t = remove_from_container(t, old, uid)
    t = add_to_container(t, new, uid)
    print('move: %r -> %s' % (a.item, a.bin or 'root'))
    return t

def drop_objects(t, keys):
    idx = index(t)
    spans = sorted((idx[k][0], idx[k][1]) for k in keys if k in idx)
    out = []; pos = 0
    for s, e in spans:
        out.append(t[pos:s].rstrip('\t')); pos = e + (1 if t[e:e+1] == '\n' else 0)
    out.append(t[pos:])
    return ''.join(out)

def op_delete(t, a):
    uid, tag = find_item(t, a.item)
    idx = index(t)
    todel = []
    def walk(u):
        s, e, tg = idx[u]; x = t[s:e]
        if tg == 'BinProjectItem':
            for c in re.findall(r'<Item Index="\d+" ObjectURef="([^"]+)"', x): walk(c)
            todel.append(u)
        else:
            todel.extend(closure(t, u, idx))
    walk(uid)
    todel = list(dict.fromkeys(todel))
    # nothing outside the deleted set may refer into it
    dset = set(todel)
    for k, (s, e, tg) in idx.items():
        if k in dset or tg == 'Project': continue
        for r in re.findall(r'ObjectU?Ref="([^"]+)"', t[s:e]):
            if r in dset and not (tg in ('BinProjectItem', 'RootProjectItem', 'SmartBinProjectItem') and (r == uid or tg == 'SmartBinProjectItem')):
                sys.exit('refuse: %s %s still refers to a deleted object (used on a timeline?)' % (tg, k[:8]))
    cont = container_of(t, uid)
    t = remove_from_container(t, cont, uid)
    for k, (s0, e0, tg0) in list(index(t).items()):      # smart bins list their matches: drop those entries
        if tg0 == 'SmartBinProjectItem':
            for d in todel:
                if 'ObjectURef="%s"' % d in t[index(t)[k][0]:index(t)[k][1]]: t = remove_from_container(t, k, d)
    idx2 = index(t)
    carriers = {}
    for k in todel:
        if k in idx2:
            for m in re.finditer(r'<(\w+) ([^>]*?BinaryHash="([^"]+)"[^>]*)>([^<]+)</\1>', t[idx2[k][0]:idx2[k][1]]): carriers.setdefault(m.group(3), m)
    t = drop_objects(t, todel)
    for h, m in carriers.items():          # a hash whose only carrier was deleted: move the data to the first remaining reference
        if re.search(r'BinaryHash="%s"[^>/]*>\s*[^<\s]' % re.escape(h), t): continue
        ref = re.search(r'<%s ([^>]*?BinaryHash="%s"[^>]*?)/>' % (m.group(1), re.escape(h)), t)
        if ref: t = t[:ref.start()] + '<%s %s>%s</%s>' % (m.group(1), ref.group(1), m.group(4), m.group(1)) + t[ref.end():]
    print('delete: %r and %d objects removed' % (a.item, len(todel)))
    return t

def find_display_name(t, uid):
    idx = index(t); s, e, _ = idx[uid]
    mc = re.search(r'<MasterClip ObjectURef="([^"]+)"', t[s:e]).group(1)
    ms, me, _ = idx[mc]
    return re.search(r'<Name>([^<]*)</Name>', t[ms:me]).group(1)

def op_subclip(t, a):
    """subclip of a clip item: new ClipProjectItem + cloned chain, own Media object (same file, same FileKey/state),
    Content Start/EndBoundary = in/out ticks, MediaIn/OutPoint = in/out ticks"""
    idx = index(t)
    tk, tag = find_item(t, a.template)
    keys = closure(t, tk, idx)
    nid = max_oid(t) + 1
    newkey = {}
    for k in keys:
        if k.isdigit(): newkey[k] = str(nid); nid += 1
        else: newkey[k] = str(uuid.uuid4())
    vsx = [t[idx[k][0]:idx[k][1]] for k in keys if idx[k][2] == 'VideoStream']
    unit = int(re.search(r'<FrameRate>(\d+)', vsx[0]).group(1)) if vsx else 5292000   # frame (video item) or sample (audio-only) in ticks
    a_in, a_out = ticks(a.tin) + unit // 4, ticks(a.tout) + unit // 4              # Premiere stores requested time + 1/4 unit (seen on video and audio)
    blocks = []
    for k in keys:
        s, e, tg = idx[k]; x = t[s:e]
        def rr(m):
            if m.group(2) not in newkey: sys.exit('closure leak')
            return m.group(1) + newkey[m.group(2)] + '"'
        x = re.sub(r'(ObjectU?Ref=")([^"]+)"', rr, x)
        x = re.sub(r'(^\t<%s Object(?:U?ID)=")[^"]+"' % tg, lambda m: m.group(1) + newkey[k] + '"', x, count=1)
        x = re.sub(r'<ClipID>[^<]+</ClipID>', lambda m: '<ClipID>%s</ClipID>' % uuid.uuid4(), x)
        if tg == 'ClipProjectItem':
            t, node = next_node_id(t)
            x = re.sub(r'(<Node Version="1">.*?<ID>)\d+(</ID>)', lambda m: m.group(1) + str(node) + m.group(2), x, count=1, flags=re.S)
            x = re.sub(r'<project.icon.view.grid.order>\d+', '<project.icon.view.grid.order>%d' % count_items(t, container_of(t, tk) or find_root(t)), x)
            x = set_tag(x, 'Name', find_display_name(t, tk)); x = drop_tag(x, 'Column.PropertyText.Label')
        elif tg == 'MasterClip':
            x = set_tag(x, 'Name', a.name); x = re.sub(r'<MasterClipChangeVersion>\d+', '<MasterClipChangeVersion>1', x)
        elif tg == 'ClipLoggingInfo':
            x = set_tag(x, 'ClipName', a.name); x = set_tag(x, 'MediaInPoint', a_in); x = set_tag(x, 'MediaOutPoint', a_out)
        elif tg in ('VideoMediaSource', 'AudioMediaSource'):
            x = re.sub(r'(<Content Version="10">)\s*(</Content>)', lambda m: m.group(1) + '\n\t\t\t\t<StartBoundary>%d</StartBoundary>\n\t\t\t\t<EndBoundary>%d</EndBoundary>\n\t\t\t\t<BoundariesAreHard>false</BoundariesAreHard>\n\t\t\t' % (a_in, a_out) + m.group(2), x)
        elif tg == 'Media':
            x = re.sub(r'(<ModificationState Encoding="base64" BinaryHash="[^"]*")>[^<]*</ModificationState>', r'\1/>', x)
        blocks.append(x)
    for x in blocks: t = append_obj(t, x)
    cont = container_of(t, tk) or find_root(t)
    if a.bin: cont = find_item(t, a.bin)[0]
    t = add_to_container(t, cont, newkey[tk])
    print('subclip: %r from %r in %.3f out %.3f s (%d objects)' % (a.name, a.template, a.tin, a.tout, len(keys)))
    return t

def op_smartbin(t, a):
    cont = find_root(t); n = count_items(t, cont)
    t, node = next_node_id(t)
    uid = str(uuid.uuid4()); q = max_oid(t) + 1
    idx = index(t)
    hits = []
    for k, (s, e, tg) in idx.items():
        if tg == 'ClipProjectItem':
            nm = re.search(r'<Name>([^<]*)</Name>', t[s:e]).group(1)
            mc = re.search(r'<MasterClip ObjectURef="([^"]+)"', t[s:e]).group(1)
            ms, me, _ = idx[mc]; mnm = re.search(r'<Name>([^<]*)</Name>', t[ms:me]).group(1)
            if a.operand.lower() in (mnm + ' ' + nm).lower(): hits.append(k)   # Premiere also matched a subclip by its source name
    items = ''.join('\n\t\t\t\t<Item Index="%d" ObjectURef="%s"/>' % (i, h) for i, h in enumerate(hits))
    cont_xml = ('<ProjectItemContainer Version="1">\n\t\t\t<Items Version="1">%s\n\t\t\t</Items>\n\t\t</ProjectItemContainer>' % items) if hits else '<ProjectItemContainer Version="1">\n\t\t</ProjectItemContainer>'
    xml = ('\t<SmartBinProjectItem ObjectUID="%s" ClassID="%s" Version="2">\n\t\t<BinProjectItem Version="1">\n\t\t<ProjectItem Version="1">\n\t\t\t<Node Version="1">\n\t\t\t\t<Properties Version="1">\n\t\t\t\t\t<project.icon.view.grid.order>%d</project.icon.view.grid.order>\n\t\t\t\t</Properties>\n\t\t\t\t<ID>%d</ID>\n\t\t\t</Node>\n\t\t\t<Name>%s</Name>\n\t\t</ProjectItem>\n\t\t%s\n\t\t</BinProjectItem>\n\t\t<QueryDefinition ObjectRef="%d"/>\n\t</SmartBinProjectItem>'
           % (uid, SMART_CLASS, n, node, a.name, cont_xml, q))
    qd = '\t<QueryDefinition ObjectID="%d" ClassID="%s" Version="3">\n\t\t<Operator>0</Operator>\n\t\t<Operand>%s</Operand>\n\t\t<IsEnabled>true</IsEnabled>\n\t</QueryDefinition>' % (q, QUERY_CLASS, a.operand)
    t = append_obj(t, xml); t = append_obj(t, qd)
    t = add_to_container(t, cont, uid)
    print('smartbin: %r operand %r, %d matches listed' % (a.name, a.operand, len(hits)))
    return t

VS_ORDER = ['FrameRate', 'Duration', 'OverriddenFieldType', 'OverriddenPAR', 'IgnoreAlpha', 'FrameRect', 'CodecType',
            'IsFrameRateOverridden', 'OveriddenFrameRate', 'OriginalColorSpace', 'IsPAROverridden', 'AlphaType',
            'IsIgnoreAlphaOverridden', 'OverriddenIgnoreAlpha', 'IsFieldTypeOverridden', 'FieldTypeIsUncertain',
            'OriginalImageOrientationType']

def put_tag(x, tag, val, order):
    """set <tag> in object text x; if absent insert it after the nearest preceding tag of `order` that is present"""
    pat = re.compile(r'(<%s>)[^<]*(</%s>)' % (tag, tag))
    if pat.search(x): return pat.sub(lambda m: m.group(1) + str(val) + m.group(2), x, count=1)
    i = order.index(tag)
    for prev in reversed(order[:i]):
        m = re.search(r'<%s>[^<]*</%s>' % (prev, prev), x)
        if m: return x[:m.end()] + '\n\t\t<%s>%s</%s>' % (tag, val, tag) + x[m.end():]
    m = re.search(r'<VideoStream [^>]*>', x)
    return x[:m.end()] + '\n\t\t<%s>%s</%s>' % (tag, val, tag) + x[m.end():]

def op_interp(t, a):
    """footage interpretation on the VideoStream of an item: --fps, --par N:D, --alphatype N, --ignorealpha 0|1, --field N (see md)"""
    uid, tag = find_item(t, a.item)
    idx = index(t); n = 0; what = []
    for k in closure(t, uid, idx):
        s, e, tg = idx[k]
        if tg != 'VideoStream': continue
        x = t[s:e]
        if a.fps:
            x = put_tag(x, 'IsFrameRateOverridden', 'true', VS_ORDER); x = put_tag(x, 'OveriddenFrameRate', int(TPS / a.fps), VS_ORDER)
        if a.par:
            nn, dd = a.par.split(':'); x = put_tag(x, 'OverriddenPAR', '%s,%s' % (nn, dd), VS_ORDER); x = put_tag(x, 'IsPAROverridden', 'true', VS_ORDER)
        if a.field is not None:
            x = put_tag(x, 'OverriddenFieldType', a.field, VS_ORDER); x = put_tag(x, 'IsFieldTypeOverridden', 'true', VS_ORDER)
        if a.alphatype is not None: x = put_tag(x, 'AlphaType', a.alphatype, VS_ORDER)
        if a.alphaoverride is not None:
            x = put_tag(x, 'IsIgnoreAlphaOverridden', 'true', VS_ORDER); x = put_tag(x, 'OverriddenIgnoreAlpha', 'true' if a.alphaoverride else 'false', VS_ORDER)
        if a.ignorealpha is not None: x = put_tag(x, 'IgnoreAlpha', 'true' if a.ignorealpha else 'false', VS_ORDER)
        if a.fps and '<Duration>' in x:
            fr = int(re.search(r'<FrameRate>(\d+)', x).group(1)); du = int(re.search(r'<Duration>(\d+)', x).group(1))
            retime = round(du / fr) * int(TPS / a.fps)
        else: retime = None
        t = t[:s] + x + t[e:]; idx = index(t); n += 1
        if retime:
            for k2 in closure(t, uid, idx):
                s2, e2, tg2 = idx[k2]
                if tg2 in ('VideoMediaSource', 'AudioMediaSource'):
                    t = t[:s2] + set_tag(t[s2:e2], 'OriginalDuration', retime) + t[e2:]; idx = index(t)
    if a.start is not None: t = op_start(t, a)
    print('interp: %d VideoStream objects of %r changed' % (n, a.item))
    return t

def op_start(t, a):
    uid, tag = find_item(t, a.item)
    idx = index(t)
    for k2 in closure(t, uid, idx):
        s2, e2, tg2 = idx[k2]
        if tg2 != 'Media': continue
        y = t[s2:e2]
        y = drop_tag(drop_tag(y, 'AlternateStart'), 'UseAlternateStart')
        y = re.sub(r'(<FileKey>[^<]*</FileKey>)', lambda m: m.group(1) + '\n\t\t<AlternateStart>%d</AlternateStart>' % ticks(a.start), y, count=1)
        if '<ConformedAudioRate>' in y: y = re.sub(r'(<ConformedAudioRate>[^<]*</ConformedAudioRate>)', lambda m: m.group(1) + '\n\t\t<UseAlternateStart>true</UseAlternateStart>', y, count=1)
        else: y = re.sub(r'(<AlternateStart>[^<]*</AlternateStart>)', lambda m: m.group(1) + '\n\t\t<UseAlternateStart>true</UseAlternateStart>', y, count=1)
        t = t[:s2] + y + t[e2:]; idx = index(t)
    print('start: %r start time %.3f s on its Media objects' % (a.item, a.start))
    return t

AUDIOPROXY_CLASS = '56e9cdb3-7244-44ff-98a3-f1932ebf202d'

def op_proxy(t, a):
    """--item N --file WINPATH_OF_PROXY --local LOCAL_PROXY : attach; omit --file : detach"""
    uid, tag = find_item(t, a.item)
    idx = index(t); keys = closure(t, uid, idx)
    vms = [k for k in keys if idx[k][2] == 'VideoMediaSource']
    ams = [k for k in keys if idx[k][2] == 'AudioMediaSource']
    if not a.file:                                   # detach
        dead = []
        for k in vms + ams:
            x = t[idx[k][0]:idx[k][1]]
            for r in re.findall(r'<ProxyMedia ObjectURef="([^"]+)"', x): dead += closure(t, r, idx)
            for r in re.findall(r'<AudioProxyItem Index="\d+" ObjectRef="(\d+)"', x): dead.append(r)
        for k in vms + ams:
            s0, e0, _ = index(t)[k]; x = t[s0:e0]
            x = re.sub(r'\n[ \t]*<ProxyMedia ObjectURef="[^"]+"/>', '', x)
            x = re.sub(r'\n[ \t]*<AudioProxies Version="1">.*?</AudioProxies>', '', x, flags=re.S)
            x = re.sub(r'(<Content Version="10">)\s*(</Content>)', r'\1\n\t\t\t\2', x)
            t = t[:s0] + x + t[e0:]
        t = drop_objects(t, list(dict.fromkeys(dead)))
        print('proxy: detached from %r, %d objects removed' % (a.item, len(set(dead)))); return t
    if not vms: sys.exit('item has no video source')
    media = [k for k in keys if idx[k][2] == 'Media'][0]
    mx = t[idx[media][0]:idx[media][1]]
    vsr = re.search(r'<VideoStream ObjectRef="(\d+)"', mx).group(1)
    asr = re.search(r'<AudioStream ObjectRef="(\d+)"', mx)
    pj = probe(a.local); pv = [q for q in pj['streams'] if q['codec_type'] == 'video'][0]
    nid = max_oid(t) + 1
    muid = str(uuid.uuid4()); ids = {}
    ids['vs'] = nid; nid += 1
    if asr: ids['as'] = nid; nid += 1
    # new Media
    pm = mx
    pm = re.sub(r'^\t<Media ObjectUID="[^"]+"', '\t<Media ObjectUID="%s"' % muid, pm)
    pm = re.sub(r'<VideoStream ObjectRef="\d+"/>', '<VideoStream ObjectRef="%d"/>' % ids['vs'], pm)
    if asr: pm = re.sub(r'<AudioStream ObjectRef="\d+"/>', '<AudioStream ObjectRef="%d"/>' % ids['as'], pm)
    st = rand_state()
    pm = set_tag(pm, 'FilePath', a.file); pm = set_tag(pm, 'ActualMediaFilePath', a.file); pm = set_tag(pm, 'Title', os.path.basename(a.file.replace('\\', '/')))
    pm = set_tag(pm, 'RelativePath', win_rel(a.file, a.projdir)); pm = set_tag(pm, 'FileKey', str(uuid.uuid4()))
    pm = re.sub(r'(<ContentAndMetadataState>)[^<]*(</)', lambda m: m.group(1) + st + m.group(2), pm)
    pm = re.sub(r'(<ModificationState Encoding="base64" BinaryHash=")[^"]*(">)[^<]*(</ModificationState>)',
                lambda m: m.group(1) + secrets.token_hex(4) + '-' + '-'.join(secrets.token_hex(2) for _ in range(3)) + '-' + secrets.token_hex(2) + '00000054' + m.group(2) + b64_utf16(st) + m.group(3), pm)
    for tg_ in ('MediaFileHistory0', 'MediaFileHistory1', 'CCFileModTime', 'AlternateStart', 'UseAlternateStart'): pm = drop_tag(pm, tg_)
    pm = re.sub(r'(<ActualMediaFilePath>[^<]*</ActualMediaFilePath>)', r'\1\n\t\t<IsProxy>true</IsProxy>', pm, count=1)
    vx = t[idx[vsr][0]:idx[vsr][1]]
    orig_rect = re.search(r'<FrameRect>([^<]*)</FrameRect>', vx).group(1)
    vx = re.sub(r'^\t<VideoStream ObjectID="\d+"', '\t<VideoStream ObjectID="%d"' % ids['vs'], vx)
    for tg_ in ('IsFrameRateOverridden', 'OveriddenFrameRate', 'OverriddenPAR', 'IsPAROverridden', 'OverriddenFieldType', 'IsFieldTypeOverridden', 'IsIgnoreAlphaOverridden', 'OverriddenIgnoreAlpha'): vx = drop_tag(vx, tg_)
    vx = set_tag(vx, 'FrameRect', '0,0,%d,%d' % (pv['width'], pv['height']))
    vx = re.sub(r'(<OriginalColorSpace>.*?</OriginalColorSpace>)', r'\1\n\t\t<IsFrameRectOverridden>true</IsFrameRectOverridden>\n\t\t<OverriddenFrameRect>%s</OverriddenFrameRect>' % orig_rect, vx, count=1, flags=re.S)
    blocks = [pm, vx]
    if asr:
        ax = t[idx[asr.group(1)][0]:idx[asr.group(1)][1]]
        ax = re.sub(r'^\t<AudioStream ObjectID="\d+"', '\t<AudioStream ObjectID="%d"' % ids['as'], ax)
        pf = os.path.basename(a.file.replace('\\', '/'))
        ax = drop_tag(drop_tag(ax, 'ConformedAudioPath'), 'PeakFilePath')
        blocks.append(ax)
    # audio proxies: one per channel of each audio source
    for k in ams:
        nch = len(re.findall(r'<Content ObjectRef="%s"/>' % k, t)) or 2
        items = []
        for c_ in range(nch):
            o = max_oid(t) + 1 + len(blocks) - 0
            pid = nid; nid += 1
            blocks.append('\t<AudioProxy ObjectID="%d" ClassID="%s" Version="1">\n\t\t<ProxyMedia ObjectURef="%s"/>\n\t\t<ProxyStreamIndex>%d</ProxyStreamIndex>\n\t\t<OriginalSecondaryIndex>%d</OriginalSecondaryIndex>\n\t</AudioProxy>' % (pid, AUDIOPROXY_CLASS, muid, c_, c_))
            items.append('\t\t\t\t\t<AudioProxyItem Index="%d" ObjectRef="%d"/>' % (c_, pid))
        s0, e0, _ = index(t)[k]; x = t[s0:e0]
        x = re.sub(r'(<Content Version="10">)\s*(</Content>)', lambda m: m.group(1) + '\n\t\t\t\t<AudioProxies Version="1">\n' + '\n'.join(items) + '\n\t\t\t\t</AudioProxies>\n\t\t\t' + m.group(2), x)
        t = t[:s0] + x + t[e0:]
    for k in vms:
        s0, e0, _ = index(t)[k]; x = t[s0:e0]
        x = re.sub(r'(<Content Version="10">)\s*(</Content>)', lambda m: m.group(1) + '\n\t\t\t\t<ProxyMedia ObjectURef="%s"/>\n\t\t\t' % muid + m.group(2), x)
        t = t[:s0] + x + t[e0:]
    for b in blocks: t = append_obj(t, b)
    print('proxy: attached %s to %r (%d new objects)' % (a.file, a.item, len(blocks)))
    return t

SCRATCH_TAGS = {'audiopreview': 'AudioPreviewLocation0', 'videopreview': 'VideoPreviewLocation0', 'capturedvideo': 'CapturedVideoLocation0',
                'dvd': 'DVDEncodingLocation0', 'transfer': 'TransferMediaLocation0', 'cclibraries': 'CCLibrariesLocation0',
                'autosave': 'AutoSaveLocation0', 'capsule': 'CapsuleMediaLocation0'}

def op_scratch(t, a):
    """--kind audiopreview|videopreview|capturedvideo|dvd|transfer|cclibraries|autosave|capsule --file FOLDER|SameAsProject"""
    tag = SCRATCH_TAGS[a.kind]
    m = re.search(r'(<%s>)[^<]*(</%s>)' % (tag, tag), t)
    if not m: sys.exit('no %s in ScratchDiskSettings' % tag)
    t = t[:m.start()] + '<%s>%s</%s>' % (tag, a.file, tag) + t[m.end():]
    print('scratch: %s = %s' % (tag, a.file)); return t

def op_ingest(t, a):
    """--operand copy|transcode|create_proxy|copy_and_proxy (Action text as Premiere wrote it) --ignorealpha 0|1 (Enabled)"""
    m = re.search(r'<IngestSettings ObjectID="\d+".*?</IngestSettings>', t, re.S)
    x = m.group(0)
    if a.operand: x = set_tag(x, 'Action', a.operand)
    if a.ignorealpha is not None: x = set_tag(x, 'Enabled', 'true' if a.ignorealpha else 'false')
    t = t[:m.start()] + x + t[m.end():]
    print('ingest: IngestSettings -> %s' % re.sub(r'\s+', ' ', re.sub(r'<[^>]*IngestSettings[^>]*>', '', x)).strip()); return t

def op_offline(t, a):
    """--item ITEM --operand on|off : Media/OfflineReason 5 after FileKey (on) or removed (off); peak/conformed cache paths dropped (on)"""
    uid, tag = find_item(t, a.item)
    idx = index(t); n = 0
    for k in closure(t, uid, idx):
        s, e, tg = idx[k]; x = t[s:e]
        if tg == 'Media':
            x = drop_tag(x, 'OfflineReason')
            if a.operand == 'on':
                x = re.sub(r'(<FileKey>[^<]*</FileKey>)', lambda m: m.group(1) + '\n\t\t<OfflineReason>5</OfflineReason>', x, count=1)
        elif tg == 'AudioStream' and a.operand == 'on':
            x = drop_tag(drop_tag(x, 'ConformedAudioPath'), 'PeakFilePath')
        else: continue
        t = t[:s] + x + t[e:]; idx = index(t); n += 1
    print('offline: %s on %d objects of %r' % (a.operand, n, a.item)); return t

GUID = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'

def media_paths(t, idx, keys):
    return sorted(set(m.group(1).lower() for k in keys if idx[k][2] == 'Media' for m in [re.search(r'<FilePath>([^<]*)</FilePath>', t[idx[k][0]:idx[k][1]])] if m))

def op_import_seq(t, a):
    """copy sequence --seq and everything it reaches from --from SRC into IN (what import_sequences does)"""
    S = load(a.src); si = index(S); ti = index(t)
    root, _ = find_item(S, a.seq)
    cl = closure(S, root, si)
    if not any(si[k][2] == 'Sequence' for k in cl): sys.exit('item %r is not a sequence' % a.seq)
    own_mc = re.search(r'<MasterClip ObjectURef="([^"]+)"', S[si[root][0]:si[root][1]]).group(1)
    own = set(closure(S, own_mc, si)) - {own_mc}
    chains = {}   # master clip uid in SRC -> its media chain
    for k in cl:
        if si[k][2] == 'MasterClip' and k != own_mc: chains[k] = closure(S, k, si)
    # a master whose media files are all in IN already: reuse IN's master
    in_masters = {k: closure(t, k, ti) for k, (s, e, tg) in ti.items() if tg == 'MasterClip'}
    remap = {}      # SRC key -> IN key (reused objects)
    newmasters = []
    for mc, ch in chains.items():
        p = media_paths(S, si, ch); hit = None
        for k, c2 in in_masters.items():
            if media_paths(t, ti, c2) == p and [si[x][2] for x in ch] == [ti[x][2] for x in c2]:
                hit = c2; break
        if hit:
            for x, y in zip(ch, hit): remap[x] = y
            print('import-seq: media %s already in IN, reusing %s' % (p, hit[0][:8]))
        else: newmasters.append(mc)
    copy = [k for k in cl if k not in remap]
    for mc in newmasters:   # the master's own project item
        for k, (s, e, tg) in si.items():
            if tg == 'ClipProjectItem' and 'ObjectURef="%s"' % mc in S[s:e] and k not in copy: copy.append(k)
    nxt = max_oid(t) + 1
    nk = {}
    for k in copy:
        if re.fullmatch(GUID, k): nk[k] = str(uuid.uuid4())
        else: nk[k] = str(nxt); nxt += 1
    allmap = dict(remap); allmap.update(nk)
    def fix(x):
        x = re.sub(r'(Object(?:U?)(?:Ref|ID)=")([^"]+)(")', lambda m: m.group(1) + allmap.get(m.group(2), m.group(2)) + m.group(3), x)
        for o, n in allmap.items():
            if '-' in o: x = x.replace(o, n)
        x = re.sub(r'(<(?:ClipID|ID)>)(%s)(</)' % GUID, lambda m: m.group(1) + str(uuid.uuid4()) + m.group(3), x)
        return x
    blocks = []
    order = sorted(copy, key=lambda k: si[k][0])
    for k in order:
        blocks.append(fix(S[si[k][0]:si[k][1]].lstrip('\n')))
    # items: Node/ID from NextID, grid order, into the root bin
    rootbin = find_root(t); n_items = count_items(t, rootbin)
    for i, k in enumerate(order):
        if si[k][2] != 'ClipProjectItem': continue
        t, nid = next_node_id(t)
        b = blocks[i]
        b = re.sub(r'<ID>\d+</ID>', '', b)
        b = re.sub(r'(</Properties>)', lambda m: m.group(1) + '\n\t\t\t\t<ID>%d</ID>' % nid, b, count=1)
        b = re.sub(r'<project.icon.view.grid.order>\d+<', '<project.icon.view.grid.order>%d<' % n_items, b)
        blocks[i] = b
        t = add_to_container(t, rootbin, nk[k]); n_items += 1
    # OpaqueData hashes: one carrier per hash in the whole file
    have = set(re.findall(r'<\w+ [^>]*?BinaryHash="([^"]+)"[^>]*>\s*[^<\s][^<]*</', t))
    data = {}
    for m in re.finditer(r'<(\w+) ([^>]*?BinaryHash="([^"]+)"[^>]*)>(\s*[^<\s][^<]*)</\1>', S): data.setdefault(m.group(3), m)
    for i, b in enumerate(blocks):
        def one(m):
            h = m.group(3)
            if m.group(4).strip():
                if h in have: return '<%s %s/>' % (m.group(1), m.group(2))
                have.add(h); return m.group(0)
            return m.group(0)
        b = re.sub(r'<(\w+) ([^>]*?BinaryHash="([^"]+)"[^>]*?)>(\s*[^<\s][^<]*)</\1>', one, b)
        def ref(m):
            h = m.group(3)
            if h not in have and h in data:
                have.add(h); return '<%s %s>%s</%s>' % (m.group(1), m.group(2), data[h].group(4), m.group(1))
            return m.group(0)
        b = re.sub(r'<(\w+) ([^>]*?BinaryHash="([^"]+)"[^>/]*?)/>', ref, b)
        blocks[i] = b
    for b in blocks: t = append_obj(t, b)
    print('import-seq: %r copied %d objects (%d reused from IN), %d new project items' % (a.seq, len(copy), len(remap), sum(1 for k in copy if si[k][2] == 'ClipProjectItem')))
    return t

def op_transfer(t, a):
    """copy the media files used by the project into --dest and point every Media path at the copies"""
    import shutil
    dest = a.dest.replace('/', '\\').rstrip('\\')
    os.makedirs(dest, exist_ok=True)
    idx = index(t); done = {}
    for k in [k for k, v in idx.items() if v[2] == 'Media']:
        x = t[idx[k][0]:idx[k][1]]
        m = re.search(r'<FilePath>([^<]*)</FilePath>', x)
        if not m: continue
        src = m.group(1)
        if src not in done:
            dst = dest + '\\' + os.path.basename(src.replace('\\', '/'))
            if os.path.exists(dst) and src.lower() != dst.lower() and dst.lower() in [v.lower() for v in done.values()]: sys.exit('refuse: two media files named %s' % os.path.basename(dst))
            if src.lower() != dst.lower(): shutil.copy2(src, dst)
            done[src] = dst
        dst = done[src]
        x2 = set_tag(x, 'FilePath', dst); x2 = set_tag(x2, 'ActualMediaFilePath', dst)
        x2 = set_tag(x2, 'RelativePath', win_rel(dst, a.projdir)); x2 = set_tag(x2, 'Title', os.path.basename(dst))
        x2 = drop_tag(x2, 'MediaFileHistory0'); x2 = drop_tag(x2, 'MediaFileHistory1')
        t = t[:idx[k][0]] + x2 + t[idx[k][1]:]; idx = index(t)
    print('transfer: %d media files copied to %s, %s' % (len(done), dest, [os.path.basename(v) for v in done.values()]))
    return t

def cli(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('op'); ap.add_argument('inp'); ap.add_argument('out', nargs='?')
    ap.add_argument('--template'); ap.add_argument('--file'); ap.add_argument('--local'); ap.add_argument('--name')
    ap.add_argument('--bin'); ap.add_argument('--item'); ap.add_argument('--new'); ap.add_argument('--frames', type=int, default=1); ap.add_argument('--tin', type=float); ap.add_argument('--tout', type=float); ap.add_argument('--operand'); ap.add_argument('--fps', type=float); ap.add_argument('--kind'); ap.add_argument('--field', type=int); ap.add_argument('--start', type=float); ap.add_argument('--par'); ap.add_argument('--alphatype', type=int); ap.add_argument('--ignorealpha', type=int); ap.add_argument('--alphaoverride', type=int)
    ap.add_argument('--from', dest='src'); ap.add_argument('--seq'); ap.add_argument('--dest')
    ap.add_argument('--projdir', default=r'C:\adobe_decode\c1_ingest')
    ap.add_argument('--mtime', default='drop', choices=['drop', 'local', 'keep'])
    a = ap.parse_args(argv)
    t = load(a.inp)
    if a.op == 'list':
        for s, e, tag, kind, key in objects(t):
            if tag in ('ClipProjectItem', 'BinProjectItem'):
                print(tag, key[:8], re.search(r'<Name>([^<]*)</Name>', t[s:e]).group(1))
        return
    if not a.out: sys.exit('OUT required')
    if os.path.exists(a.out): sys.exit('refuse: OUT exists')
    fn = {'add-media': op_add_media, 'relink': op_relink, 'mkbin': op_mkbin, 'rename': op_rename, 'move': op_move, 'delete': op_delete, 'subclip': op_subclip, 'interp': op_interp, 'offline': op_offline, 'scratch': op_scratch, 'ingest': op_ingest, 'proxy': op_proxy, 'start': op_start, 'smartbin': op_smartbin, 'import-seq': op_import_seq, 'transfer': op_transfer}.get(a.op)
    if not fn: sys.exit('unknown op')
    t = fn(t, a)
    bad = check_refs(t)
    if bad: sys.exit('refuse: %d dangling refs' % bad)
    save(t, a.out)

if __name__ == '__main__':
    cli(sys.argv[1:])
