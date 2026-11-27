from h import *
def build(path, eng):
    p = newproj(); p.expression_engine = eng
    c = mkcomp(p, "E3")
    cell(c, 0, value=0); cell(c, 1, value=100)
    cell(c, 2, expr="var f = (a) => a * 10; f(5)")           # ES6 arrow: modern engine only
    cell(c, 3, expr="let q = 3; q * 10")
    cell(c, 4, expr="[1,2,3].includes(2) ? 70 : 10")          # ES2016
    cell(c, 5, expr="'abc'.padStart(5).length * 10")          # ES2017
    cell(c, 6, expr="var a = 'x'; a.substr(0,1) == 'x' ? 60 : 20")  # common to both
    p.save(path)
for eng in ("javascript-1.0", "extendscript"):
    path = os.path.join(W, f"e3_{eng.split('-')[0]}.aep")
    if os.path.exists(path): os.remove(path)
    build(path, eng)
    ok, out, errs = render(path, "E3", 0)
    print(eng, ok, cells(out, 7), errs[:3])
