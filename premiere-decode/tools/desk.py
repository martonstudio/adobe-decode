#!/usr/bin/env python3
"""desk.py: see and operate the Windows desktop when Premiere is stuck behind a dialog.
Must run in the signed-in desktop session (the supervisor's children do; an SSH shell does not).

    desk.py shot OUT.png [max_width]   screenshot of the whole desktop (scaled to max_width, default 1600)
    desk.py windows                    visible top-level windows: handle, process, title, x y w h
    desk.py click X Y                  left click at screen pixel X Y (full-resolution coordinates)
    desk.py key KEYS                   press keys: one name (enter, esc, tab, space, left ...) or a combo like alt+f4
    desk.py close TITLE                send WM_CLOSE to every visible window whose title contains TITLE

Needs: pip install pyautogui pillow. Prints one line per result.
"""
import ctypes, ctypes.wintypes as wt, sys

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32


def windows():
    out = []
    cb_t = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(h, _):
        if not user32.IsWindowVisible(h):
            return True
        n = user32.GetWindowTextLengthW(h)
        if n == 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(h, buf, n + 1)
        r = wt.RECT(); user32.GetWindowRect(h, ctypes.byref(r))
        if r.right - r.left < 2 or r.bottom - r.top < 2:
            return True
        pid = wt.DWORD(); user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        out.append((h, pid.value, proc_name(pid.value), buf.value, r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True
    user32.EnumWindows(cb_t(cb), 0)
    return out


def proc_name(pid):
    h = kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return "?"
    buf = ctypes.create_unicode_buffer(512); n = wt.DWORD(512)
    kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)); kernel32.CloseHandle(h)
    return buf.value.split("\\")[-1]


def main(a):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(a) < 2:
        raise SystemExit(__doc__)
    op = a[1]
    if op == "windows":
        for h, pid, exe, title, x, y, w, hh in windows():
            print(f"{h} {exe} {title!r} {x} {y} {w} {hh}")
    elif op == "shot":
        from PIL import ImageGrab
        img = ImageGrab.grab(all_screens=True)
        mw = int(a[3]) if len(a) > 3 else 1600
        full = img.size
        if img.width > mw:
            img = img.resize((mw, int(img.height * mw / img.width)))
        img.save(a[2])
        print(f"saved {a[2]} {img.width}x{img.height} (screen {full[0]}x{full[1]}; scale click coordinates by {full[0] / img.width:.3f})")
    elif op == "click":
        import pyautogui
        pyautogui.FAILSAFE = False
        pyautogui.click(int(a[2]), int(a[3]))
        print(f"clicked {a[2]} {a[3]}")
    elif op == "key":
        import pyautogui
        pyautogui.FAILSAFE = False
        keys = a[2].lower().split("+")
        pyautogui.hotkey(*keys) if len(keys) > 1 else pyautogui.press(keys[0])
        print(f"pressed {a[2]}")
    elif op == "close":
        hit = [w for w in windows() if a[2].lower() in w[3].lower()]
        for w in hit:
            user32.PostMessageW(w[0], 0x0010, 0, 0)
            print(f"WM_CLOSE sent to {w[2]} {w[3]!r}")
        if not hit:
            print(f"no visible window with {a[2]!r} in its title")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
