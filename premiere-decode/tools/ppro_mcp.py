#!/usr/bin/env python3
"""Drive Premiere Pro from the shell through the premiere-pro-mcp server (stdio), without
registering the server in an AI client. Used to make reference projects: let Premiere do one
thing, save, then compare the files (prproj_compare.py).

    ppro_mcp.py tools OUT.json                    save the server's tool list (names, arguments)
    ppro_mcp.py call TOOL ['{"json": "args"}'] [--timeout S]
    ppro_mcp.py run STEPS.json [--log LOG.jsonl]  run a list of calls in one server process
    --project FILE (or PPRO_MCP_PROJECT): open FILE first, inside the lock, so the calls act on it
    even when other callers switched Premiere's active project in between

STEPS.json is a list of {"tool": name, "args": {...}, "timeout": seconds, "allow_fail": bool}.
`run` stops at the first failed step unless that step has allow_fail. Exit code 0 = all ok.

Environment:
    PPRO_MCP_CMD    command that starts the server. Default: premiere-pro-mcp.
                    Premiere on another machine: 'ssh HOST "<command that starts it there>"'.
    PPRO_MCP_LOCK   lock folder; only one caller talks to Premiere at a time (default: in the
                    system temp folder). A caller waits up to PPRO_MCP_LOCK_WAIT seconds (600).

Needs: Premiere open with the server's connector panel installed (premiere-pro-mcp --install-cep),
on the machine where the server runs. Telemetry stays off: POSTHOG_API_KEY is never passed on.
"""
import gzip, json, os, queue, re, shlex, subprocess, sys, tempfile, threading, time


# Server tools that leave a recovery block on this host (refused or unknown outcome); see PLAN.md.
DENY = {"close_project", "unnest_sequence", "trim_clip", "speed_change", "roll_edit", "slide_edit",
        "slip_edit", "set_clip_speed_qe", "set_clip_pan"}


def premiere_major():
    """Major version of the running Premiere (2026 -> 26) from its install folder; None if unknown (not Windows)."""
    if os.name != "nt":
        return None
    p = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-Process 'Adobe Premiere Pro' -ErrorAction SilentlyContinue | Select-Object -First 1).Path"],
                       capture_output=True, text=True)
    m = re.search(r"Premiere Pro (20\d\d)", p.stdout)
    return int(m.group(1)) - 2000 if m else None


def version_mismatch(path):
    """Text of the problem, or '' when the file may be opened in the running Premiere."""
    if not os.path.exists(path):
        return f"{path} not found on this machine" if os.name == "nt" else ""   # from the Mac the file is remote
    try:
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
            head = f.read(400000)
    except OSError as e:
        return f"cannot read {path}: {e}"
    m = re.search(r"<MZ\.BuildVersion\.Modified>(\d+)\.", head) or re.search(r"<MZ\.BuildVersion\.Created>(\d+)\.", head)
    run = premiere_major()
    if not m or run is None:
        return "" if os.name != "nt" else ("Premiere is not running" if run is None else "")
    if int(m.group(1)) != run:
        return f"{os.path.basename(path)} was saved by Premiere {m.group(1)}.x but Premiere {run}.x is running (conversion dialog)"
    return ""


def pid_alive(pid):
    if os.name == "nt":   # os.kill(pid, 0) would terminate the process on Windows
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        if not h:
            return False
        code = ctypes.c_ulong()
        ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return code.value == 259
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


class Server:
    def __init__(self):
        env = dict(os.environ)
        env.pop("POSTHOG_API_KEY", None)
        raw = os.environ.get("PPRO_MCP_CMD", "premiere-pro-mcp")
        if os.name == "nt":   # Windows paths: keep backslashes, drop the quotes around each part
            cmd = [w.strip('"') for w in shlex.split(raw, posix=False)]
        else:
            cmd = shlex.split(raw)
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, env=env)
        self.n = 0
        self.lines = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()   # pipes cannot be select()ed on Windows
        init = self.request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                           "clientInfo": {"name": "ppro_mcp", "version": "1"}}, 30)
        if not init or "result" not in init:
            raise SystemExit("the MCP server did not answer: check PPRO_MCP_CMD")
        self.info = init["result"].get("serverInfo")
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _read(self):
        for line in iter(self.p.stdout.readline, b""):
            self.lines.put(line)
        self.lines.put(b"")

    def send(self, obj):
        self.p.stdin.write((json.dumps(obj) + "\n").encode())
        self.p.stdin.flush()

    def request(self, method, params, timeout):
        self.n += 1
        want = self.n
        self.send({"jsonrpc": "2.0", "id": want, "method": method, "params": params})
        end = time.time() + timeout
        while time.time() < end:
            try:
                line = self.lines.get(timeout=0.5)
            except queue.Empty:
                continue
            if not line:
                return None
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if msg.get("id") == want:
                return msg
        return None

    def tools(self):
        out, cursor = [], None
        while True:
            msg = self.request("tools/list", {"cursor": cursor} if cursor else {}, 60)
            out += msg["result"]["tools"]
            cursor = msg["result"].get("nextCursor")
            if not cursor:
                return out

    def call(self, tool, args, timeout=60):
        """Returns (ok, result). result is the tool's structured content when it has one.
        Guards: refuses the tools that leave the server blocked, refuses opening a project saved by another
        Premiere version (the conversion dialog blocks the server), and checks the open project's path."""
        if tool in DENY:
            return False, {"error": f"refused by ppro_mcp.py: {tool} leaves the server blocked (PLAN.md rules)"}
        if tool == "open_project":
            bad = version_mismatch((args or {}).get("path", ""))
            if bad:
                return False, {"error": "refused by ppro_mcp.py: " + bad}
        ok, body = self._call(tool, args, timeout)
        if tool == "open_project" and ok:
            want = os.path.normcase(os.path.normpath((args or {}).get("path", "")))
            _, info = self._call("get_project_info", {}, 60)
            got = (info.get("data") or {}).get("path") if isinstance(info, dict) else None
            if not got or os.path.normcase(os.path.normpath(got)) != want:
                return False, {"error": f"open_project: Premiere reports {got!r} as the active project, not the requested file"}
        return ok, body

    def _call(self, tool, args, timeout):
        msg = self.request("tools/call", {"name": tool, "arguments": args or {}}, timeout)
        if msg is None:
            return False, {"error": f"no answer within {timeout} s"}
        if "error" in msg:
            return False, msg["error"]
        res = msg["result"]
        body = res.get("structuredContent")
        if body is None:
            body = {"text": "".join(c.get("text", "") for c in res.get("content", []))}
        ok = not res.get("isError") and body.get("ok", True) is not False
        return ok, body

    def close(self):
        self.p.terminate()


class Lock:
    """A folder as a lock: one caller at a time. A lock whose process is gone is taken over."""

    def __init__(self):
        self.path = os.environ.get("PPRO_MCP_LOCK", os.path.join(tempfile.gettempdir(), "ppro_mcp.lock"))
        self.wait = float(os.environ.get("PPRO_MCP_LOCK_WAIT", "600"))

    def __enter__(self):
        end = time.time() + self.wait
        while True:
            try:
                os.mkdir(self.path)
                with open(os.path.join(self.path, "pid"), "w") as f:
                    f.write(str(os.getpid()))
                return self
            except FileExistsError:
                try:
                    pid = int(open(os.path.join(self.path, "pid")).read())
                    if not pid_alive(pid):
                        raise OSError
                except (OSError, ValueError):
                    self._drop()
                    continue
                if time.time() > end:
                    raise SystemExit(f"another caller (pid {pid}) held Premiere for more than {self.wait:g} s")
                time.sleep(1)

    def _drop(self):
        try:
            os.remove(os.path.join(self.path, "pid"))
        except OSError:
            pass
        try:
            os.rmdir(self.path)
        except OSError:
            pass

    def __exit__(self, *a):
        self._drop()


def main(argv):
    if len(argv) < 2 or argv[1] not in ("tools", "call", "run"):
        raise SystemExit(__doc__)
    timeout = 60.0
    if "--timeout" in argv:
        i = argv.index("--timeout"); timeout = float(argv[i + 1]); del argv[i:i + 2]
    project = os.environ.get("PPRO_MCP_PROJECT") or None
    if "--project" in argv:
        i = argv.index("--project"); project = argv[i + 1]; del argv[i:i + 2]
    log = None
    if "--log" in argv:
        i = argv.index("--log"); log = argv[i + 1]; del argv[i:i + 2]
    if argv[1] == "tools":
        s = Server()
        try:
            tools = s.tools()
        finally:
            s.close()
        json.dump(tools, open(argv[2], "w"), indent=1)
        print(len(tools), "tools from", s.info)
        return 0
    with Lock():
        s = Server()
        try:
            first = argv[2] if argv[1] == "call" else (json.load(open(argv[2])) or [{}])[0].get("tool")
            if project and first not in ("create_project", "open_project"):
                # other callers may have switched Premiere's active project since our last call
                ok, body = s.call("open_project", {"path": project}, 120)
                if not ok:
                    print(json.dumps({"error": "--project: " + json.dumps(body)[:300]}))
                    return 1
            if argv[1] == "call":
                ok, body = s.call(argv[2], json.loads(argv[3]) if len(argv) > 3 else {}, timeout)
                print(json.dumps(body))
                return 0 if ok else 1
            steps = json.load(open(argv[2]))
            out = open(log, "a") if log else None
            for n, step in enumerate(steps):
                ok, body = s.call(step["tool"], step.get("args"), step.get("timeout", timeout))
                rec = {"step": n, "tool": step["tool"], "ok": ok, "result": body}
                if out:
                    out.write(json.dumps(rec) + "\n"); out.flush()
                err = body.get("error") or body.get("text") if isinstance(body, dict) else body
                print(f"{n:3d} {'ok  ' if ok else 'FAIL'} {step['tool']}" + ("" if ok else f"  {json.dumps(err)[:300]}"))
                if not ok and not step.get("allow_fail"):
                    return 1
            return 0
        finally:
            s.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
