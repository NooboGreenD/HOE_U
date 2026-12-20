#!/usr/bin/env python3
"""ue-mcp.py - talk to the Unreal Editor's built-in MCP server directly over HTTP (stdlib only).

Use it when the native Unreal MCP tools are not registered in this session - e.g. the editor was not running when the
session started, or you launched the editor yourself (with -ModelContextProtocolStartServer; ue-editor.ps1 on Windows).
The server is the same one the native tools use; nothing about it changes. Works with any Python 3 (`python3` on macOS;
the engine ships one under Engine/Binaries/ThirdParty/Python3/, e.g. Win64/python.exe).

  python ue-mcp.py [--port 8000] wait [--for 300]            # until the server answers (after launching the editor)
  python ue-mcp.py toolsets                                   # list_toolsets
  python ue-mcp.py tools <Toolset> [filter]                   # tool names + one-line descriptions of a toolset
  python ue-mcp.py schema <Toolset> <tool>                    # full input/output schema of one tool
  python ue-mcp.py call <Toolset> <tool> ['<json>' | @args.json | -]
  python ue-mcp.py batch @calls.json                          # [{"toolset":..,"tool":..,"args":{..}}, ...] stop at first error
  python ue-mcp.py py <script.py> [args...]                   # run a local Python file inside the editor (needs its
                                                              # Python-exec tool; sys.argv = [file, args...]);
                                                              # prints what it printed; exit 1 on a traceback

<Toolset> may be the short name ("BlueprintTools", "EditorAppToolset") or the full name from `toolsets`.
<tool> may be short ("create") or full. Images returned by tools (CaptureViewport, CaptureEditorImage, CaptureAssetImage ...)
are written to --out (default ./mcp-out) and printed as "IMAGE <path>" - open them with your image-reading tool.
Exit code 0 = ok, 1 = tool reported an error, 2 = transport/usage error, 3 = server not reachable.
"""
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

PORT = 8000
OUT = os.path.join(os.getcwd(), "mcp-out")
TIMEOUT = 600


class McpError(Exception):
    pass


def _post(body, sid=None, timeout=TIMEOUT):
    data = json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if sid:
        headers["Mcp-Session-Id"] = sid
    req = urllib.request.Request("http://127.0.0.1:%d/mcp" % PORT, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", "replace")
        ctype = r.headers.get("Content-Type", "")
        new_sid = r.headers.get("Mcp-Session-Id") or sid
    msg = None
    if "text/event-stream" in ctype:
        for line in raw.splitlines():
            if line.startswith("data:"):
                try:
                    j = json.loads(line[5:].strip())
                except ValueError:
                    continue
                if "id" in j or "error" in j:
                    msg = j
    elif raw.strip():
        msg = json.loads(raw)
    return msg, new_sid


class Client:
    def __init__(self):
        self.sid = None
        self.n = 0

    def init(self, timeout=30):
        self.n += 1
        msg, self.sid = _post({"jsonrpc": "2.0", "id": self.n, "method": "initialize",
                               "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                          "clientInfo": {"name": "ue-mcp.py", "version": "1"}}}, None, timeout)
        if not msg or "result" not in msg:
            raise McpError("initialize failed: %s" % msg)
        try:
            _post({"jsonrpc": "2.0", "method": "notifications/initialized"}, self.sid, 30)
        except Exception:
            pass
        return msg["result"]

    def rpc(self, method, params, timeout=TIMEOUT):
        self.n += 1
        msg, self.sid = _post({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}, self.sid, timeout)
        if msg is None:
            raise McpError("%s: empty response" % method)
        if "error" in msg:
            raise McpError("%s: %s" % (method, json.dumps(msg["error"])[:2000]))
        return msg["result"]

    def tool(self, name, args):
        return self.rpc("tools/call", {"name": name, "arguments": args})


def texts(res):
    return "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")


def save_images(res, tag):
    paths = []
    for i, c in enumerate(res.get("content", [])):
        if c.get("type") == "image" and c.get("data"):
            os.makedirs(OUT, exist_ok=True)
            ext = ".png" if "png" in c.get("mimeType", "png") else ".jpg"
            p = os.path.join(OUT, "%s_%s_%d%s" % (time.strftime("%H%M%S"), tag, i, ext))
            with open(p, "wb") as f:
                f.write(base64.b64decode(c["data"]))
            paths.append(p)
    # some tools return a file path or base64 inside JSON text instead of an image part
    return paths


_toolsets_cache = None


def toolset_names(c):
    global _toolsets_cache
    if _toolsets_cache is None:
        t = texts(c.tool("list_toolsets", {}))
        names = []
        for line in t.splitlines():
            line = line.strip()
            if line.startswith("- ") and ":" in line:
                names.append(line[2:].split(":", 1)[0].strip())
        _toolsets_cache = names
    return _toolsets_cache


def resolve_toolset(c, short):
    if short.count(".") >= 1 and short in toolset_names(c):
        return short
    hits = [n for n in toolset_names(c) if n == short or n.endswith("." + short)]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise McpError("no toolset matches %r (see `toolsets`)" % short)
    raise McpError("ambiguous toolset %r: %s" % (short, ", ".join(hits)))


def describe(c, toolset):
    j = json.loads(texts(c.tool("describe_toolset", {"toolset_name": toolset})))
    return j.get("tools", [])


def resolve_tool(c, toolset, short):
    """full dotted name (what describe_toolset lists)"""
    if short.startswith(toolset + "."):
        return short
    return toolset + "." + short.split(".")[-1]


def load_args(a):
    if a is None or a == "":
        return {}
    if a == "-":
        return json.loads(sys.stdin.read() or "{}")
    if a.startswith("@"):
        with open(a[1:], encoding="utf-8-sig") as f:
            return json.load(f)
    try:
        return json.loads(a)
    except ValueError:
        # PowerShell often delivers {\"k\": 1}; accept that too
        return json.loads(a.replace('\\"', '"'))


def do_call(c, ts, tool, args):
    full_ts = resolve_toolset(c, ts)
    short = tool.split(".")[-1]
    # call_tool expects the short tool name; some servers accept the dotted one - try short first
    res = c.tool("call_tool", {"toolset_name": full_ts, "tool_name": short, "arguments": args})
    out = texts(res)
    if res.get("isError") and out.startswith("Unknown tool"):
        res = c.tool("call_tool", {"toolset_name": full_ts, "tool_name": resolve_tool(c, full_ts, tool), "arguments": args})
        out = texts(res)
    imgs = save_images(res, tool.split(".")[-1])
    # CaptureViewport and friends may return {"returnValue": {"...base64..."}}; decode recognisable PNG payloads too
    if not imgs and '"iVBORw0KGgo' in out:
        try:
            j = json.loads(out)

            def walk(o):
                if isinstance(o, str) and o.startswith("iVBORw0KGgo"):
                    os.makedirs(OUT, exist_ok=True)
                    p = os.path.join(OUT, "%s_%s_%d.png" % (time.strftime("%H%M%S"), tool.split(".")[-1], len(imgs)))
                    open(p, "wb").write(base64.b64decode(o))
                    imgs.append(p)
                    return "<png saved: %s>" % p
                if isinstance(o, dict):
                    return {k: walk(v) for k, v in o.items()}
                if isinstance(o, list):
                    return [walk(v) for v in o]
                return o
            out = json.dumps(walk(j), ensure_ascii=False)
        except ValueError:
            pass
    return res.get("isError", False), out, imgs


def find_python_tool(c):
    """(toolset, tool) of the editor's 'execute Python source' tool: any tool whose input is a single `code` string"""
    names = toolset_names(c)
    for ts in sorted(names, key=lambda n: 0 if "python" in n.lower() else 1):
        try:
            tools = describe(c, ts)
        except Exception:
            continue
        for t in tools:
            props = (t.get("inputSchema") or {}).get("properties", {})
            if "code" in props and ("python" in t["name"].lower() or "python" in ts.lower()):
                return ts, t["name"].split(".")[-1]
    raise McpError("this editor exposes no Python-exec tool; run the script as a commandlet with the editor closed "
                   "(ue-run-python.ps1 on Windows; elsewhere -run=pythonscript, see unreal-game-from-scratch/references/engine-commands.md)")


def run_py(c, path, script_args):
    """run a local .py file in the editor process; sys.argv = [path, *script_args] while it runs, globals are its own"""
    if not os.path.exists(path) and os.path.basename(path) == path:
        # a bare name: look in this plugin's skills/*/scripts folders (space_check.py, hud_layout_check.py, ...)
        skills = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        for d in sorted(os.listdir(skills)):
            cand = os.path.join(skills, d, "scripts", path)
            if os.path.isfile(cand):
                path = cand
                break
    src = open(path, encoding="utf-8-sig").read()
    path_abs = os.path.abspath(path).replace("\\", "/")
    # Git Bash rewrites "/Game/Maps/Main" into "C:/.../git/Game/Maps/Main" before we see it - undo that
    fixed = []
    for a in script_args:
        m = re.match(r"^[A-Za-z]:/(?:[^/]+/)*?[Gg]it/(?:usr/)?([A-Za-z0-9_]+/.+)$", a)
        if m and not os.path.exists(a):
            print("note: %r was rewritten by the shell; using %r" % (a, "/" + m.group(1)))
            a = "/" + m.group(1)
        fixed.append(a)
    script_args = fixed
    wrapper = ("import sys as _uemcp_sys\n_uemcp_old = _uemcp_sys.argv\n_uemcp_sys.argv = %r\n"
               "try:\n    exec(compile(%r, %r, 'exec'), {'__name__': '__main__', '__file__': %r})\n"
               "finally:\n    _uemcp_sys.argv = _uemcp_old\n") % ([path_abs] + list(script_args), src, path_abs, path_abs)
    ts, tool = find_python_tool(c)
    err, out, imgs = do_call(c, ts, tool, {"code": wrapper})
    try:
        j = json.loads(out)
        if isinstance(j, dict) and isinstance(j.get("returnValue"), str):
            out = j["returnValue"]
    except ValueError:
        pass
    print(out)
    for p in imgs:
        print("IMAGE " + p)
    return 1 if (err or "Traceback (most recent call last)" in out) else 0


def main(argv):
    global PORT, OUT, TIMEOUT
    # editor tool descriptions can be localized (e.g. Chinese); never print in the console code page (GBK etc.)
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    while argv and argv[0].startswith("--"):
        if argv[0] == "--port":
            PORT = int(argv[1]); argv = argv[2:]
        elif argv[0] == "--out":
            OUT = os.path.abspath(argv[1]); argv = argv[2:]
        elif argv[0] == "--timeout":
            TIMEOUT = int(argv[1]); argv = argv[2:]
        else:
            break
    if not argv:
        print(__doc__); return 2
    cmd, rest = argv[0], argv[1:]
    c = Client()

    if cmd == "wait":
        limit = int(rest[1]) if len(rest) > 1 and rest[0] == "--for" else 300
        t0 = time.time()
        while time.time() - t0 < limit:
            try:
                info = c.init(timeout=10)
                tl = c.rpc("tools/list", {}, 30)
                print("READY after %ds: protocol %s, tools %s" % (time.time() - t0, info.get("protocolVersion"),
                                                                 ",".join(t["name"] for t in tl.get("tools", []))))
                return 0
            except Exception:
                time.sleep(3)
        print("NOT READY after %ds (editor not running, still loading, a modal dialog is open, or the MCP plugins are not enabled)" % limit)
        return 3

    try:
        c.init()
    except (urllib.error.URLError, ConnectionError, OSError, McpError) as e:
        print("NOT REACHABLE: http://127.0.0.1:%d/mcp (%s)" % (PORT, e))
        return 3

    try:
        if cmd == "toolsets":
            print(texts(c.tool("list_toolsets", {})))
        elif cmd == "tools":
            ts = resolve_toolset(c, rest[0])
            flt = rest[1].lower() if len(rest) > 1 else ""
            for t in describe(c, ts):
                line = "%s - %s" % (t["name"].split(".")[-1], (t.get("description") or "").strip().splitlines()[0][:140])
                if flt in line.lower():
                    print(line)
        elif cmd == "schema":
            ts = resolve_toolset(c, rest[0])
            full = resolve_tool(c, ts, rest[1])
            for t in describe(c, ts):
                if t["name"] == full:
                    print(json.dumps(t, ensure_ascii=False, indent=1))
                    break
            else:
                print("no tool %s in %s" % (rest[1], ts)); return 2
        elif cmd == "args":
            ts = resolve_toolset(c, rest[0])
            full = resolve_tool(c, ts, rest[1])
            for t in describe(c, ts):
                if t["name"] == full:
                    sch = t.get("inputSchema", {})
                    req = set(sch.get("required", []))
                    print((t.get("description") or "").strip().splitlines()[0][:200])
                    for k, v in sch.get("properties", {}).items():
                        typ = v.get("type") or v.get("title") or ("anyOf" if "anyOf" in v else "?")
                        if typ == "object" and v.get("title"):
                            typ = "object:" + v["title"]
                        d = " ".join((v.get("description") or "").split())[:160]
                        enum = (" one of " + ",".join(map(str, v["enum"][:8]))) if v.get("enum") else ""
                        print("  %s%-22s %-28s %s%s" % ("*" if k in req else " ", k, typ, d, enum))
                    print("  (* = required; object refs are {\"refPath\": \"/Game/...\"}; full schema: `schema`)")
                    break
            else:
                print("no tool %s in %s" % (rest[1], ts)); return 2
        elif cmd == "call":
            err, out, imgs = do_call(c, rest[0], rest[1], load_args(rest[2] if len(rest) > 2 else None))
            print(out)
            for p in imgs:
                print("IMAGE " + p)
            return 1 if err else 0
        elif cmd == "py":
            if not rest:
                print("usage: ue-mcp.py py <script.py> [args...]"); return 2
            return run_py(c, rest[0], rest[1:])
        elif cmd == "batch":
            calls = load_args(rest[0])
            for i, k in enumerate(calls):
                err, out, imgs = do_call(c, k["toolset"], k["tool"], k.get("args", {}))
                print("== [%d] %s.%s %s" % (i, k["toolset"], k["tool"], "ERROR" if err else "ok"))
                print(out[:4000])
                for p in imgs:
                    print("IMAGE " + p)
                if err:
                    return 1
        else:
            print(__doc__); return 2
    except McpError as e:
        print("ERROR " + str(e)); return 2
    except ValueError as e:
        print("ERROR bad JSON arguments (%s) - put them in a file and pass @file.json" % e); return 2
    except (urllib.error.URLError, ConnectionError, OSError) as e:
        print("ERROR transport: %s (editor busy, closed, or a modal dialog is open?)" % e); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
