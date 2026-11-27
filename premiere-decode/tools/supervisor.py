#!/usr/bin/env python3
"""supervisor.py: keep an unattended Claude Code lead running until the work is finished (Windows desktop session).

Loop: start a fresh `claude -p` lead in the repo; log its stream-json output; when it ends, start the next one.
Stops when STATUS.md starts with FINISHED.
- Usage: every rate_limit_event is read; at --usage-max or more in the five-hour or seven-day window the lead is
  stopped, the reset time goes into STATUS.md, and the supervisor sleeps until that reset.
- Stall: no message from the lead (assistant, tool result) for --stall-min minutes (progress lines do not count): screenshot to the logs folder, lead stopped, next lead started.
- Three runs in a row that end within 2 minutes: sleep 10 minutes before the next.

    supervisor.py [--usage-max 0.90] [--stall-min 20] [--model opus] [--prompt TEXT] [--max-runs N] [--test]
--test: do not sleep for usage resets (exit instead); for checking the supervisor itself.
"""
import argparse, json, os, signal, subprocess, sys, threading, time

ROOT = r"C:\adobe_decode"
REPO = os.path.join(ROOT, "repo")
LOGS = os.path.join(ROOT, "logs")
STATUS = os.path.join(ROOT, "STATUS.md")
SUPLOG = os.path.join(LOGS, "supervisor.log")
DESK = os.path.join(REPO, "premiere-decode", "tools", "desk.py")
PROMPT = ("You are the unattended lead. Nobody will answer questions. Read PLAN.md and NEXT.md in C:\\adobe_decode\\repo, "
          "read C:\\adobe_decode\\STATUS.md, do the step in NEXT.md following the Rules in PLAN.md, and keep STATUS.md current. "
          "When the step is committed, continue with the next step NEXT.md names, until the finish line.")


def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    with open(SUPLOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def status_note(msg):
    old = open(STATUS, encoding="utf-8").read() if os.path.exists(STATUS) else ""
    with open(STATUS, "w", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M ") + "SUPERVISOR: " + msg + "\n" + old)


def finished():
    try:
        return open(STATUS, encoding="utf-8").readline().startswith("FINISHED")
    except OSError:
        return False


def stop(p):
    """Ctrl+Break to the lead's process group, then kill the whole tree after 60 s."""
    try:
        p.send_signal(signal.CTRL_BREAK_EVENT)
        p.wait(60)
    except Exception:
        pass
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)


def run_once(n, a):
    """Returns (reason, reset_epoch). reason: ended | usage | stall."""
    out = open(os.path.join(LOGS, f"run_{n}.jsonl"), "w", encoding="utf-8")
    cmd = ["claude", "-p", a.prompt, "--model", a.model, "--dangerously-skip-permissions",
           "--output-format", "stream-json", "--verbose"]
    p = subprocess.Popen(cmd, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         creationflags=subprocess.CREATE_NEW_PROCESS_GROUP, shell=False)
    state = {"last": time.time(), "usage": None}

    def reader():
        for raw in iter(p.stdout.readline, b""):
            line = raw.decode("utf-8", "replace")
            if '"type":"assistant"' in line or '"type":"user"' in line or '"type":"result"' in line:
                state["last"] = time.time()   # tool_progress lines keep coming while a command hangs: not activity
            out.write(line); out.flush()
            if '"rate_limit_event"' in line:
                try:
                    info = json.loads(line)["rate_limit_info"]
                except (ValueError, KeyError):
                    continue
                for name, w in (info.get("unifiedWindows") or {}).items():
                    u = w.get("utilization") or 0
                    if u >= a.usage_max:
                        state["usage"] = (name, u, w.get("resetsAt") or 0)
    threading.Thread(target=reader, daemon=True).start()

    while p.poll() is None:
        time.sleep(5)
        if state["usage"]:
            name, u, reset = state["usage"]
            log(f"run {n}: {name} usage {u:.2f} >= {a.usage_max}; stopping the lead")
            stop(p); out.close()
            return "usage", (name, u, reset)
        if time.time() - state["last"] > a.stall_min * 60:
            shot = os.path.join(LOGS, time.strftime("stall_%Y%m%d_%H%M%S.png"))
            subprocess.run([sys.executable, DESK, "shot", shot], capture_output=True)
            log(f"run {n}: no output for {a.stall_min} min; screenshot {shot}; stopping the lead")
            status_note(f"run {n} stalled (no output for {a.stall_min} min), screenshot {shot}; a fresh lead was started")
            stop(p); out.close()
            return "stall", None
    out.close()
    return "ended", None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--usage-max", type=float, default=0.90)
    ap.add_argument("--stall-min", type=float, default=20)
    ap.add_argument("--model", default="opus")
    ap.add_argument("--prompt", default=PROMPT)
    ap.add_argument("--max-runs", type=int, default=1000)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    os.makedirs(LOGS, exist_ok=True)
    n0 = len([f for f in os.listdir(LOGS) if f.startswith("run_") and f.endswith(".jsonl")])
    short = 0
    log(f"supervisor started: usage-max {a.usage_max}, stall {a.stall_min} min, model {a.model}")
    for i in range(a.max_runs):
        if finished():
            log("STATUS.md says FINISHED; supervisor exits"); return 0
        n = n0 + i + 1
        t0 = time.time()
        log(f"run {n} starting")
        reason, extra = run_once(n, a)
        log(f"run {n} ended: {reason} after {int(time.time() - t0)} s")
        if reason == "usage":
            name, u, reset = extra
            when = time.strftime("%a %d %b %H:%M", time.localtime(reset)) if reset else "unknown"
            status_note(f"paused: {name} usage {u:.2f} reached the {a.usage_max} limit; resumes after the reset at {when}")
            if a.test:
                log("test mode: not sleeping"); return 0
            time.sleep(max(60, reset - time.time() + 120) if reset else 3600)
            continue
        short = short + 1 if time.time() - t0 < 120 else 0
        if short >= 3:
            log("three short runs in a row; sleeping 10 min"); status_note("three lead runs ended within 2 minutes; check logs\\run_*.jsonl")
            time.sleep(600); short = 0
        else:
            time.sleep(15)
    log("max runs reached")
    return 0


if __name__ == "__main__":
    sys.exit(main())
