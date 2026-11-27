#!/usr/bin/env python3
"""c6_export: render through Premiere on the Windows machine, build .epr presets, check deliveries.

  c6_export.py render PROJ.prproj OUT_NAME PRESET [--seq NAME] [--local DIR] [--range entire|in_out|work_area]
      PROJ    Windows path of a saved project (e.g. C:\\adobe_decode\\c6_export\\base.prproj)
      OUT_NAME file name only (extension must match the preset); written to the project's folder on Windows
      PRESET  a .epr: Windows path, or a short name 'h264' 'hevc' 'prores' 'prores_hq' 'dnxhr' 'wav' 'aiff' 'png' 'tiff' 'jpeg'
              or a path of a local .epr (copied to the project's Windows folder first)
      Opens the project in Premiere (one caller at a time), exports the active sequence, copies the file to --local
      (default: ./ ), prints the local path. Needs local/win_env.sh settings (read automatically).
  c6_export.py build SPEC.json OUT.epr [--adobe-dir DIR]   (see areas/c6_export.md; base preset is read from the installed
      Adobe app: --adobe-dir or env ADOBE_DECODE_ADOBE_DIR, else newest Media Encoder / Premiere Pro under /Applications or Program Files)
  c6_export.py check FILE SPEC.json
"""
import json, os, subprocess, sys, tempfile, re, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SYS = r'C:\Program Files\Adobe\Adobe Premiere Pro 2026\MediaIO\systempresets' + '\\'
SHORT = {
    'h264': SYS + r'4E49434B_48323634\00 - Match Source - High bitrate.epr',
    'h264_med': SYS + r'4E49434B_48323634\00 - Match Source - Medium bitrate.epr',
    'hevc': SYS + r'4A454646_48455643\01 - Match Source - High Bitrate.epr',
    'prores': SYS + r'3F3F3F3F_4D6F6F56\Apple ProRes 422.epr',
    'prores_hq': SYS + r'3F3F3F3F_4D6F6F56\Apple ProRes 422 HQ.epr',
    'dnxhr': SYS + r'4d584620_444d5846\DNxHR SQ 2K 25.epr',
    'wav': SYS + r'3F3F3F3F_57415645\Waveform Audio 48kHz 16-bit.epr',
    'aiff': SYS + r'3F3F3F3F_41494646\AIFF 48kHz.epr',
    'png': SYS + r'3F3F3F3F_504E4720\PNG Sequence (Match Source).epr',
    'tiff': SYS + r'3F3F3F3F_54494646\TIFF Sequence (Match Source).epr',
    'jpeg': SYS + r'3F3F3F3F_4A504547\JPEG Sequence (Match Source).epr',
}


def win_env():
    env = dict(os.environ)
    wf = os.path.join(ROOT, 'local', 'win_env.sh')
    for line in (open(wf) if os.path.isfile(wf) else []):
        m = re.match(r"export (\w+)=(.*)", line.strip())
        if m:
            v = m.group(2)
            if v.startswith("'") and v.endswith("'"):
                v = v[1:-1]
            env[m.group(1)] = v
    return env


def run_steps(steps, log=None):
    f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
    json.dump(steps, f); f.close()
    cmd = [sys.executable, os.path.join(HERE, 'ppro_mcp.py'), 'run', f.name]
    if log:
        cmd += ['--log', log]
    r = subprocess.run(cmd, env=win_env(), capture_output=True, text=True)
    os.unlink(f.name)
    return r.returncode, r.stdout + r.stderr


def recover():
    """HOST_RECOVERY_REQUIRED is a human review step: never acknowledge it from here. Wait 3 minutes; the caller retries (max 5 times)."""
    print('host recovery required: waiting 180 s for the lead to clear it (never acknowledged by this tool)')
    time.sleep(180)


# ---------------------------------------------------------------- .epr reading
PARAM_RE = re.compile(r'<ExporterParam ObjectID="(\d+)" ClassID="([^"]+)"[^>]*>(.*?)</ExporterParam>', re.S)
TYPES = {1: 'bool', 2: 'int', 3: 'float', 4: 'int64', 6: 'string', 7: 'button', 8: 'group', 9: 'arbdata', 10: 'root', 11: 'ratio'}


def tag(body, name):
    m = re.search(r'<%s[^>]*>(.*?)</%s>' % (name, name), body, re.S)
    return m.group(1) if m else None


def read_params(text):
    """-> list of dicts: oid, ident, type, value, min, max, aux, hidden, disabled (document order of the file)"""
    out = []
    for m in PARAM_RE.finditer(text):
        b = m.group(3)
        d = {'oid': int(m.group(1)), 'ident': tag(b, 'ParamIdentifier'), 'type': int(tag(b, 'ParamType') or 0),
             'value': tag(b, 'ParamValue'), 'min': tag(b, 'ParamMinValue'), 'max': tag(b, 'ParamMaxValue'),
             'aux': tag(b, 'ParamAuxValue'), 'hidden': tag(b, 'ParamIsHidden') == 'true',
             'disabled': tag(b, 'ParamIsDisabled') == 'true', 'ord': int(tag(b, 'ParamOrdinalValue') or 0)}
        out.append(d)
    return out


def set_param(text, ident, value):
    """Set ParamValue of the ExporterParam with this identifier (adds the element if the param has none). Text edit, every other byte kept."""
    hits = [m for m in PARAM_RE.finditer(text) if tag(m.group(3), 'ParamIdentifier') == ident]
    if len(hits) != 1:
        raise KeyError('%s: %d matches' % (ident, len(hits)))
    m = hits[0]
    body = m.group(3)
    if re.search(r'<ParamValue>', body):
        nb = re.sub(r'<ParamValue>.*?</ParamValue>', '<ParamValue>%s</ParamValue>' % value, body, count=1, flags=re.S)
    else:
        nb = re.sub(r'(\s*)<ParamType>', r'\1<ParamValue>%s</ParamValue>\1<ParamType>' % value, body, count=1)
    return text[:m.start(3)] + nb + text[m.end(3):]


def cmd_dump(a):
    t = open(a[0], newline='').read()
    for d in read_params(t):
        if d['type'] in (8, 10) and '-g' not in a:
            continue
        print('%-4d %-8s %-44s %s%s%s' % (d['oid'], TYPES.get(d['type'], d['type']), d['ident'], d['value'],
              '' if d['min'] is None and d['max'] is None else '  [%s..%s]' % (d['min'], d['max']),
              '  (hidden)' if d['hidden'] else ''))


def copy_from_windows(pattern, dst):
    """Copy Windows files matching a glob pattern into dst: plain copy when running on Windows, scp from the 'windows' host otherwise."""
    if os.name == 'nt':
        import glob, shutil
        for f in glob.glob(pattern):
            shutil.copy(f, dst)
        return
    subprocess.run(['scp', '-q', 'windows:' + pattern.replace(chr(92), '/'), dst], capture_output=True)


def winpath_dir(p):
    return p.rsplit('\\', 1)[0]


def cmd_batch(a):
    """batch PROJ.prproj JOBS.json --local DIR : JOBS = [{"out": "a.mov", "preset": "x.epr or short name"}, ...].
    One open_project + export per job (a failed export leaves HOST_RECOVERY_REQUIRED, the tool then waits and retries; it never acknowledges it)."""
    proj, jobs, local = a[0], json.load(open(a[1])), a[a.index('--local') + 1]
    wdir = winpath_dir(proj)
    os.makedirs(local, exist_ok=True)
    lg = os.path.join(local, 'batch.log.jsonl')
    for j in jobs:
        pr = SHORT.get(j['preset'], j['preset'])
        if os.path.isfile(pr):
            dst = wdir + '\\' + os.path.basename(pr)
            subprocess.run(['scp', '-q', pr, 'windows:' + dst.replace('\\', '/')], check=True, capture_output=True)
            pr = dst
        steps = [{'tool': 'open_project', 'args': {'path': proj}, 'timeout': 90},
                 {'tool': 'export_sequence', 'timeout': 600, 'args': {
                     'output_path': wdir + '\\' + j['out'], 'preset_path': pr, 'overwrite': True, 'range': j.get('range', 'entire')}}]
        for _ in range(6):
            rc, txt = run_steps(steps, log=lg)
            if 'HOST_RECOVERY_REQUIRED' in txt:
                recover()
                if rc and 'FAIL export_sequence' not in txt.split('HOST_RECOVERY_REQUIRED')[0]:
                    continue
            elif rc and 'did not open' in txt:
                continue
            break
        print(j['out'], 'ok' if not rc else 'FAIL ' + txt.strip().splitlines()[-1][:160])
        stem = os.path.splitext(j['out'])[0]
        subprocess.run(['scp', '-q', 'windows:' + (wdir + '\\' + stem + '*').replace('\\', '/'), local], capture_output=True)


# ---------------------------------------------------------------- builder
# Base preset per codec: (systempresets sub folder, file name) in the installed Adobe apps (identical layout on macOS and Windows).
BASE_PRESET = {
    'h264': ('4E49434B_48323634', 'High Quality 720 HD.epr'),
    'hevc': ('4A454646_48455643', 'HD 720p.epr'),
    'prores': ('3F3F3F3F_4D6F6F56', 'Apple ProRes 422 LT.epr'),
    'dnxhr': ('4d584620_444d5846', 'DNxHR SQ 2K 25.epr'),
    'wav': ('3F3F3F3F_57415645', 'Waveform Audio 48kHz 16-bit.epr'),
    'aiff': ('3F3F3F3F_41494646', 'AIFF 48kHz.epr'),
    'png': ('3F3F3F3F_504E4720', 'PNG Sequence (Match Source).epr'),
    'tiff': ('3F3F3F3F_54494646', 'TIFF Sequence (Match Source).epr'),
    'jpeg': ('3F3F3F3F_4A504547', 'JPEG Sequence (Match Source).epr'),
}


def _preset_roots(adobe_dir=None):
    """systempresets folders to search, in order, plus the list of places looked at (for the error message)."""
    import glob
    looked, roots = [], []
    given = adobe_dir or os.environ.get('ADOBE_DECODE_ADOBE_DIR')
    if given:
        g = os.path.expanduser(given)
        looked.append(g + '  (--adobe-dir / ADOBE_DECODE_ADOBE_DIR)')
        for pat in ('', 'MediaIO/systempresets', 'Contents/MediaIO/systempresets', '*.app/Contents/MediaIO/systempresets'):
            roots += [d for d in glob.glob(os.path.join(g, pat)) if os.path.isdir(d)]
        roots = [d for d in roots if os.path.basename(d) == 'systempresets'] or roots
        return roots, looked
    bases = ['/Applications']
    for var in ('ProgramFiles', 'ProgramW6432'):
        if os.environ.get(var):
            bases.append(os.path.join(os.environ[var], 'Adobe'))
    if os.name == 'nt' or len(bases) == 1:
        bases.append(r'C:\Program Files\Adobe')
    cands = []
    for b in dict.fromkeys(bases):
        for app in ('Adobe Media Encoder', 'Adobe Premiere Pro'):
            pat = os.path.join(b, app + ' *')
            looked.append(os.path.join(pat, '[<app>.app/Contents/]MediaIO', 'systempresets'))
            for d in glob.glob(pat):
                m = re.search(r'(\d{4})$', d)
                for sp in (os.path.join(d, '*.app', 'Contents', 'MediaIO', 'systempresets'), os.path.join(d, 'MediaIO', 'systempresets')):
                    for r in glob.glob(sp):
                        cands.append((-(int(m.group(1)) if m else 0), app != 'Adobe Media Encoder', r))
    return [c[2] for c in sorted(cands)], looked


def find_base_preset(codec, adobe_dir=None):
    sub, name = BASE_PRESET[codec]
    roots, looked = _preset_roots(adobe_dir)
    for r in roots:
        f = os.path.join(r, sub, name)
        if os.path.isfile(f):
            return f
    sys.exit('c6_export: base preset "%s/%s" for codec %s not found. Searched:\n  %s\nInstall Adobe Media Encoder or Premiere Pro, '
             'or pass --adobe-dir DIR (an app folder, its MediaIO/systempresets folder, or a folder containing them).'
             % (sub, name, codec, '\n  '.join(looked)))


PRORES = {'proxy': 1634755439, 'lt': 1634755443, '422': 1634755438, 'hq': 1634755432, '4444': 1634743400}
SAMPLE_TYPE = {'8': 0, '16': 1, '24': 2, '32': 3, 'float': 4, 'float32': 4}
# (arbdata base64, checksum) pairs of ADBEVideoMatchSource copied from Adobe presets; the checksum function is unknown,
# so only pairs that occur in Adobe presets are used. The value is a uint32 bitmask.
# bit0 set = frame size follows the source (width/height are honoured only with bit0 clear).
MATCH_ARB = {'size_free': ('BAAAAA==', '2492304781')}


def set_match_source(text, arb):
    for m in PARAM_RE.finditer(text):
        if tag(m.group(3), 'ParamIdentifier') == 'ADBEVideoMatchSource':
            b = re.sub(r'<ParamArbData Encoding="base64" Checksum="\d+">[^<]*',
                       '<ParamArbData Encoding="base64" Checksum="%s">%s' % (arb[1], arb[0]), m.group(3))
            return text[:m.start(3)] + b + text[m.end(3):]
    raise KeyError('no ADBEVideoMatchSource')


def build(spec, adobe_dir=None):
    import uuid
    codec = spec['codec']
    # Adobe's Windows files use CRLF, the macOS copies LF; always CRLF (the presets are used by Premiere on Windows)
    t = open(find_base_preset(codec, adobe_dir), newline='').read().replace('\r\n', '\n').replace('\n', '\r\n')
    P = {}
    if 'width' in spec:
        P['ADBEVideoWidth'] = int(spec['width']); P['ADBEVideoHeight'] = int(spec['height'])
        if codec in ('prores', 'png', 'tiff', 'jpeg'):
            t = set_match_source(t, MATCH_ARB['size_free'])
    if codec in ('h264', 'hevc'):
        if 'bitrate_mbps' in spec:
            P['ADBEVideoBitrateEncoding'] = {'cbr': 0, 'vbr1': 1, 'vbr2': 2}[spec.get('rate_control', 'vbr1')]
            P['ADBEVideoTargetBitrate'] = spec['bitrate_mbps']
            if codec == 'h264':
                P['ADBEVideoMaxBitrate'] = round(spec['bitrate_mbps'] * spec.get('max_factor', 1.2), 3)
        if 'audio_bitrate_kbps' in spec:
            P['ADBEAudioBitrate'] = int(spec['audio_bitrate_kbps'])
    if codec == 'prores':
        P['ADBEVideoCodec'] = PRORES[spec.get('profile', 'lt')]
    if codec == 'jpeg' and 'quality' in spec:
        P['ADBEVideoQuality'] = int(spec['quality'])
    if codec in ('png', 'tiff') and 'bit_depth_video' in spec:
        P['ADBEVideoBitDepth'] = int(spec['bit_depth_video'])
    if 'sample_rate' in spec:
        P['ADBEAudioRatePerSecond'] = int(spec['sample_rate'])
    if 'channels' in spec:
        P['ADBEAudioNumChannels'] = int(spec['channels'])
    if 'audio_bit_depth' in spec and codec in ('wav', 'aiff', 'prores', 'dnxhr'):
        P['ADBEAudioSampleType'] = SAMPLE_TYPE[str(spec['audio_bit_depth'])]
    for k, v in P.items():
        t = set_param(t, k, v)
    for k, v in spec.get('raw', {}).items():  # escape hatch: any identifier -> value
        t = set_param(t, k, v)
    t = re.sub(r'<PresetName>.*?</PresetName>', '<PresetName>c6_export %s</PresetName>' % codec, t, flags=re.S)
    t = re.sub(r'<PresetComments>.*?</PresetComments>', '<PresetComments>built by c6_export.py</PresetComments>', t, flags=re.S)
    if '<PresetID>' in t:
        t = re.sub(r'<PresetID>.*?</PresetID>', '<PresetID>%s</PresetID>' % uuid.uuid4(), t)
    return t


def cmd_build(a):
    adobe_dir = None
    if '--adobe-dir' in a:
        i = a.index('--adobe-dir'); adobe_dir = a[i + 1]; a = a[:i] + a[i + 2:]
    spec = json.load(open(a[0])); out = a[1]
    if os.path.exists(out):
        sys.exit('refusing to overwrite ' + out)
    t = build(spec, adobe_dir)
    open(out, 'w', newline='').write(t)
    print('wrote', out, '(%d bytes, %d params)' % (len(t), len(read_params(t))))


# ---------------------------------------------------------------- check
def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path], capture_output=True, text=True)
    return json.loads(r.stdout)


def loudness(path):
    r = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True)
    txt = r.stderr
    sm = txt[txt.rfind('Summary:'):]
    lufs = re.search(r'Integrated loudness:\s*I:\s*(-?[\d.]+|-inf) LUFS', sm, re.S)
    lra = re.search(r'LRA:\s*(-?[\d.]+) LU', sm)
    tp = re.search(r'True peak:\s*Peak:\s*(-?[\d.]+|-inf) dBFS', sm, re.S)
    return {'integrated_lufs': float(lufs.group(1)) if lufs else None, 'lra': float(lra.group(1)) if lra else None,
            'true_peak_dbfs': float(tp.group(1)) if tp else None}


CODEC_NAME = {'h264': 'h264', 'hevc': 'hevc', 'prores': 'prores', 'dnxhr': 'dnxhd', 'png': 'png', 'tiff': 'tiff', 'jpeg': 'mjpeg'}
PROFILE = {'proxy': 'Proxy', 'lt': 'LT', '422': 'Standard', 'hq': 'HQ', '4444': '4444'}
PCM = {('wav', '8'): 'pcm_u8', ('wav', '16'): 'pcm_s16le', ('wav', '24'): 'pcm_s24le', ('wav', '32'): 'pcm_s32le', ('wav', 'float'): 'pcm_f32le',
       ('aiff', '16'): 'pcm_s16be', ('aiff', '24'): 'pcm_s24be', ('aiff', '32'): 'pcm_s32be'}


def cmd_check(a):
    path, spec = a[0], json.load(open(a[1]))
    d = probe(path)
    v = next((s for s in d['streams'] if s['codec_type'] == 'video'), None)
    au = next((s for s in d['streams'] if s['codec_type'] == 'audio'), None)
    rows = []

    def chk(name, want, got, tol=0.0):
        ok = got is not None and (abs(float(got) - float(want)) <= tol if isinstance(want, (int, float)) else got == want)
        rows.append((name, want, got, ok))

    codec = spec['codec']
    if codec in CODEC_NAME:
        chk('video codec', CODEC_NAME[codec], v and v['codec_name'])
        if 'width' in spec:
            chk('width', spec['width'], v and v['width']); chk('height', spec['height'], v and v['height'])
        if 'fps' in spec and v:
            n, dd = v['r_frame_rate'].split('/'); chk('fps', spec['fps'], int(n) / int(dd), 0.01)
        if codec == 'prores':
            chk('prores profile', PROFILE[spec.get('profile', 'lt')], v and v.get('profile'))
        if 'bitrate_mbps' in spec and v:
            br = float(v.get('bit_rate') or d['format'].get('bit_rate', 0)) / 1e6
            chk('video bitrate Mbps (+-%d%%)' % int(spec.get('bitrate_tol', 0.15) * 100), spec['bitrate_mbps'], round(br, 3),
                spec['bitrate_mbps'] * spec.get('bitrate_tol', 0.15))
    if 'sample_rate' in spec:
        chk('sample rate', spec['sample_rate'], au and int(au['sample_rate']))
    if 'channels' in spec:
        chk('channels', spec['channels'], au and au['channels'])
    if codec in ('h264', 'hevc'):
        chk('audio codec', 'aac', au and au['codec_name'])
    if codec == 'prores' and 'audio_bit_depth' in spec:
        chk('audio codec', PCM[('wav', str(spec['audio_bit_depth']))], au and au['codec_name'])
    if codec in ('wav', 'aiff') and 'audio_bit_depth' in spec:
        chk('audio codec', PCM[(codec, str(spec['audio_bit_depth']))], au and au['codec_name'])
    if 'duration_s' in spec:
        chk('duration s', spec['duration_s'], float(d['format']['duration']), spec.get('duration_tol', 0.1))
    if 'loudness' in spec:
        L = loudness(path); lo = spec['loudness']
        if 'target_lufs' in lo:
            chk('integrated LUFS', lo['target_lufs'], L['integrated_lufs'], lo.get('tolerance_lu', 1.0))
        if 'max_true_peak_dbfs' in lo:
            rows.append(('true peak dBFS <= %s' % lo['max_true_peak_dbfs'], lo['max_true_peak_dbfs'], L['true_peak_dbfs'],
                         L['true_peak_dbfs'] is not None and L['true_peak_dbfs'] <= lo['max_true_peak_dbfs']))
        print('loudness:', L)
    bad = 0
    for n, w, g, ok in rows:
        print('%-4s %-34s want %-12s got %s' % ('ok' if ok else 'FAIL', n, w, g)); bad += not ok
    print('RESULT', 'PASS' if not bad else 'FAIL (%d)' % bad)
    sys.exit(1 if bad else 0)


# ---------------------------------------------------------------- Media Encoder on Windows
def ps(script):
    f = tempfile.NamedTemporaryFile('w', suffix='.ps1', delete=False); f.write(script); f.close()
    r = subprocess.run(['sh', os.path.join(ROOT, 'local', 'winrun.sh'), f.name], capture_output=True, text=True)
    os.unlink(f.name)
    return r.stdout.strip()


AME_PS = r"""
$ame='C:\Program Files\Adobe\Adobe Media Encoder 2026\Adobe Media Encoder.exe'
$pidf='@W@\pid.txt'
if (Test-Path $pidf) { $old=[int](Get-Content $pidf); Stop-Process -Id $old -ErrorAction SilentlyContinue; Remove-Item $pidf; Start-Sleep 14 }
$t0=Get-Date
$a = New-ScheduledTaskAction -Execute $ame -Argument '--console es.processFile @W@\run_@R@.jsx' -WorkingDirectory '@W@'
$p = New-ScheduledTaskPrincipal -UserId 'm' -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'adobe_decode_ame' -Action $a -Principal $p -Force | Out-Null
Start-ScheduledTask -TaskName 'adobe_decode_ame'
$end=(Get-Date).AddSeconds(@N@); $size=-1; $stable=0
while((Get-Date) -lt $end){
  Start-Sleep 3
  if(-not (Test-Path $pidf)){ $pr=Get-Process -Name 'Adobe Media Encoder' -ErrorAction SilentlyContinue | Where-Object {$_.StartTime -gt $t0} | Select -First 1; if($pr){ $pr.Id | Set-Content $pidf } }
  $fl=Get-ChildItem '@W@' -Filter '@S@*@E@' -ErrorAction SilentlyContinue; if($fl){ $n=($fl | Measure-Object Length -Sum).Sum; if($n -eq $size -and $n -gt 0 -and (Test-Path '@W@\run_@R@.log')){ $stable++ } else { $stable=0 }; $size=$n }
  if($stable -ge 3){ break }
}
if(Test-Path '@W@\run_@R@.log'){ Get-Content '@W@\run_@R@.log' }
"size $size"
"""


def cmd_ame(a):
    """ame PROJ.prproj SEQNAME OUT_NAME PRESET [--local DIR] : encode with Adobe Media Encoder started in the desktop session
    through the scheduled task 'adobe_decode_ame' (user m, interactive logon). Windows folder = folder of PROJ (no spaces).
    The AME process this task started in an earlier run (pid.txt) is stopped first; the new one stays open until the next run."""
    import argparse, uuid
    ap = argparse.ArgumentParser(prog='ame')
    ap.add_argument('proj'); ap.add_argument('seq'); ap.add_argument('out_name'); ap.add_argument('preset')
    ap.add_argument('--local', default='.'); ap.add_argument('--wait', type=int, default=240)
    o = ap.parse_args(a)
    wdir = winpath_dir(o.proj)
    run = uuid.uuid4().hex[:8]
    pr = SHORT.get(o.preset, o.preset)
    if os.path.isfile(pr):
        subprocess.run(['scp', '-q', pr, 'windows:' + (wdir + '\\' + os.path.basename(pr)).replace('\\', '/')], check=True, capture_output=True)
        pr = wdir + '\\' + os.path.basename(pr)
    out = wdir + '\\' + o.out_name
    esc = lambda x: x.replace('\\', '\\\\')
    js = ('var LOG = new File("%s");\nfunction log(m){LOG.open("a");LOG.writeln(m);LOG.close();}\n'
          'try{ var r = app.getExporter().exportSequence("%s","%s","%s",false,false,0,0,"%s"); log("returned " + r); }\n'
          'catch(e){ log("error " + e); }\n') % (esc(wdir + '\\run_%s.log' % run), esc(o.proj), esc(out), esc(pr), o.seq)
    tmp = os.path.join(tempfile.gettempdir(), 'run_%s.jsx' % run)
    open(tmp, 'w').write(js)
    subprocess.run(['scp', '-q', tmp, 'windows:' + (wdir + '\\run_%s.jsx' % run).replace('\\', '/')], check=True, capture_output=True)
    print(ps(AME_PS.replace('@W@', wdir).replace('@R@', run).replace('@S@', os.path.splitext(o.out_name)[0]).replace('@E@', os.path.splitext(o.out_name)[1]).replace('@N@', str(o.wait))))
    os.makedirs(o.local, exist_ok=True)
    subprocess.run(['scp', '-q', 'windows:' + (wdir + '\\' + os.path.splitext(o.out_name)[0] + '*' + os.path.splitext(o.out_name)[1]).replace('\\', '/'), o.local], capture_output=True)
    print('copied ->', os.path.join(o.local, o.out_name), '(image sequences: stem + frame number)')


def cmd_render(a):
    import argparse
    ap = argparse.ArgumentParser(prog='render')
    ap.add_argument('proj'); ap.add_argument('out_name'); ap.add_argument('preset')
    ap.add_argument('--seq'); ap.add_argument('--local', default='.')
    ap.add_argument('--range', default='entire'); ap.add_argument('--timeout', type=int, default=10)
    o = ap.parse_args(a)
    wdir = winpath_dir(o.proj)
    preset = SHORT.get(o.preset, o.preset)
    if os.path.isfile(preset):  # local epr: copy over
        dst = wdir + '\\' + os.path.basename(preset)
        if os.name == 'nt':
            import shutil
            shutil.copy(preset, dst)
        else:
            subprocess.run(['scp', '-q', preset, 'windows:' + dst.replace('\\', '/')], check=True, capture_output=True)
        preset = dst
    out = wdir + '\\' + o.out_name
    steps = [{'tool': 'open_project', 'args': {'path': o.proj}, 'timeout': 90}]
    if o.seq:
        steps.append({'tool': 'set_active_sequence', 'args': {'sequence_name': o.seq}})
    steps.append({'tool': 'export_sequence', 'args': {'output_path': out, 'preset_path': preset,
                  'overwrite': True, 'range': o.range, 'timeout_minutes': o.timeout}, 'timeout': o.timeout * 60})
    os.makedirs(o.local, exist_ok=True)
    lg = os.path.join(o.local, o.out_name + '.log.jsonl')
    for _ in range(6):  # other agents share Premiere: recovery flags and project switches between our calls
        rc, txt = run_steps(steps, log=lg)
        if rc and 'HOST_RECOVERY_REQUIRED' in txt:
            recover()
        elif rc and 'did not open' in txt:
            continue
        else:
            break
    if rc:
        sys.exit('render failed:\n' + txt[-800:])
    # image sequences write a folder/numbered files: copy by prefix
    stem, ext = os.path.splitext(o.out_name)
    os.makedirs(o.local, exist_ok=True)
    copy_from_windows(wdir + '\\' + stem + '*', o.local)
    print('rendered ->', os.path.join(o.local, o.out_name))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    op, rest = sys.argv[1], sys.argv[2:]
    {'render': cmd_render, 'dump': cmd_dump, 'batch': cmd_batch, 'ame': cmd_ame, 'build': cmd_build, 'check': cmd_check}.get(op, lambda a: sys.exit(__doc__))(rest)
