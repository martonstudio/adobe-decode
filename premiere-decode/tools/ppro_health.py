#!/usr/bin/env python3
"""ppro_health.py: one line on the state of Premiere and its server.

    ok project=<path>                 the server answers and nothing is blocked
    blocked reason=<r> project=<p>    a recovery block is set: the lead runs local/gate_clear.py
    no answer shot=<png> windows=<txt> Premiere does not answer: a dialog is probably open; look at the screenshot
    not running                       no Premiere process: start it (schtasks /run /tn adobe_decode_ppro2026)

Exit code 0 only for ok. Screenshots go to C:\\adobe_decode\\logs\\ (needs the desktop session, see desk.py).
"""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = r"C:\adobe_decode\logs" if os.name == "nt" else os.path.join(HERE, "..", "logs")


def call(tool, args, t=40):
    p = subprocess.run([sys.executable, os.path.join(HERE, "ppro_mcp.py"), "call", tool, json.dumps(args), "--timeout", str(t)],
                       capture_output=True, text=True)
    try:
        return json.loads(p.stdout)
    except ValueError:
        return {}


def running():
    if os.name != "nt":
        return True
    p = subprocess.run(["tasklist", "/fi", "imagename eq Adobe Premiere Pro.exe"], capture_output=True, text=True)
    return "Adobe Premiere Pro.exe" in p.stdout


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not running():
        print("not running"); return 3
    d = call("inspect_operation_recovery", {"backend": "cep", "include_snapshot": False}).get("data")
    if not d:
        os.makedirs(LOGS, exist_ok=True)
        stamp = time.strftime("%Y%m%d_%H%M%S")
        shot = os.path.join(LOGS, f"health_{stamp}.png"); wins = os.path.join(LOGS, f"health_{stamp}.txt")
        desk = os.path.join(HERE, "desk.py")
        subprocess.run([sys.executable, desk, "shot", shot], capture_output=True)
        with open(wins, "w", encoding="utf-8") as f:
            subprocess.run([sys.executable, desk, "windows"], stdout=f, stderr=subprocess.STDOUT)
        print(f"no answer shot={shot} windows={wins}"); return 2
    proj = (call("get_project_info", {}).get("data") or {}).get("path")
    if d.get("recoveryRequired"):
        print(f"blocked reason={d.get('reason')} project={proj}"); return 1
    print(f"ok project={proj}"); return 0


if __name__ == "__main__":
    sys.exit(main())
