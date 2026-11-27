import sys, json, subprocess
mp4, js = sys.argv[1], sys.argv[2]
ff = r"C:\Program Files\Derivative\TouchDesigner\bin\ffmpeg.exe"
raw = subprocess.run([ff, "-v", "error", "-i", mp4, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
W = 64
for i, label, layer, expr in json.load(open(js))["probes"]:
    cx, cy = (i % 8) * 8 + 4, (i // 8) * 8 + 4
    px = [raw[(cy + dy) * W + cx + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
    g = sum(px) / 9
    print(f"{i:2d} {label:70s} gray={g:6.1f} value={g / 2.55:5.1f}")
