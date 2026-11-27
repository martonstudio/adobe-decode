# display settings read through timeToCurrentFormat: each cell = one character of the string
import sys; from h import *
import py_aep.enums as E
def build(path, **settings):
    p = newproj()
    for k, v in settings.items(): setattr(p, k, v)
    c = mkcomp(p, "E1")
    cell(c, 0, value=0); cell(c, 1, value=100)
    for k in range(10):
        cell(c, 2 + k, expr=f"var s = timeToCurrentFormat(1.48, 25); var ch = s.length > {k} ? s.charCodeAt({k}) : 32; (ch - 32) * 3.5")
    cell(c, 12, expr="var s = timeToCurrentFormat(1.48, 25); s.length*5")
    p.save(path)
def decode(v): return "".join(chr(round(32 + x / 255 * 100 / 3.5)) for x in v)
cases = {
 "default": {},
 "frames": {"time_display_type": E.TimeDisplayType.FRAMES},
 "frames_start1": {"time_display_type": E.TimeDisplayType.FRAMES, "frames_count_type": E.FramesCountType.FC_START_1},
 "frames_start0": {"time_display_type": E.TimeDisplayType.FRAMES, "frames_count_type": E.FramesCountType.FC_START_0},
 "frames_dsf1": {"time_display_type": E.TimeDisplayType.FRAMES, "frames_count_type": E.FramesCountType.FC_START_0, "display_start_frame": 1},
 "feet": {"time_display_type": E.TimeDisplayType.FRAMES, "frames_use_feet_frames": True},
 "feet16": {"time_display_type": E.TimeDisplayType.FRAMES, "frames_use_feet_frames": True, "feet_frames_film_type": E.FeetFramesFilmType.MM16},
}
if __name__ == "__main__":
    for n, s in cases.items():
        path = os.path.join(W, f"e1_{n}.aep")
        if os.path.exists(path): os.remove(path)
        build(path, **s)
    print("built")
    for n in cases:
        path = os.path.join(W, f"e1_{n}.aep")
        ok, out, errs = render(path, "E1", 0)
        v = cells(out, 13)
        print(n, ok, repr(decode(v[2:12])), "cal", v[0], v[1], errs[:2])
