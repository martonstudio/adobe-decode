# Compare a rebuilt frame with the reference: overall PSNR, worst tiles, amplified diff image.
# usage: frame_diff.py reference.png render.png diff_out.png [grid]
import sys, numpy as np
from PIL import Image
ref = np.asarray(Image.open(sys.argv[1]).convert("RGB"), dtype=np.float64)
ren = np.asarray(Image.open(sys.argv[2]).convert("RGB").resize((ref.shape[1], ref.shape[0])), dtype=np.float64)
g = int(sys.argv[4]) if len(sys.argv) > 4 else 8
def psnr(a, b):
    m = np.mean((a - b) ** 2); return 99.0 if m == 0 else 10 * np.log10(255 ** 2 / m)
print(f"overall PSNR {psnr(ref, ren):.2f} dB, mean abs diff {np.mean(np.abs(ref - ren)):.3f}/255, pixels off >16: {np.mean(np.max(np.abs(ref - ren), axis=2) > 16) * 100:.3f}%")
H, W = ref.shape[:2]; tiles = []
for j in range(g):
    for i in range(g):
        y0, y1, x0, x1 = j * H // g, (j + 1) * H // g, i * W // g, (i + 1) * W // g
        tiles.append((psnr(ref[y0:y1, x0:x1], ren[y0:y1, x0:x1]), x0, y0, x1, y1))
for t in sorted(tiles)[:6]: print(f"  tile x{t[1]}-{t[3]} y{t[2]}-{t[4]}: {t[0]:.2f} dB")
d = np.clip(np.abs(ref - ren).max(axis=2) * 8, 0, 255).astype(np.uint8)
Image.fromarray(d).save(sys.argv[3])
