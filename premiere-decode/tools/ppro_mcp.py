#!/usr/bin/env python3
"""Drive Premiere Pro from the shell through the premiere-pro-mcp server (stdio), without
registering the server in an AI client. Used to make reference projects: let Premiere do one
thing, save, then compare the files (prproj_compare.py).

    ppro_mcp.py tools OUT.json                    save the server's tool list (names, arguments)
    ppro_mcp.py call TOOL ['{"json": "args"}'] [--timeout S]
    ppro_mcp.py run STEPS.json [--log LOG.jsonl]  run a list of calls in one server process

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
import json, os, queue, shlex, subprocess, sys, tempfile, threading, time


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
        """Returns (ok, result). result is the tool's structured content when it has one."""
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
                    os.kill(pid, 0)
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
