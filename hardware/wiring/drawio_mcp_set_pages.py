#!/usr/bin/env python3
"""Write pages/*.xml into a .drawio file through the draw.io MCP server, then
read every page back (get_page) and verify it against the source.

    python3 drawio_mcp_set_pages.py <abs path .drawio> <abs path pages/>
"""
import json, pathlib, subprocess, sys
import xml.etree.ElementTree as ET

path, pdir = sys.argv[1], pathlib.Path(sys.argv[2])
p = subprocess.Popen(["npx", "-y", "@drawio/mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.DEVNULL, text=True)
n = 0


def call(method, params=None, notify=False):
    global n
    m = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        m["params"] = params
    if not notify:
        n += 1
        m["id"] = n
    p.stdin.write(json.dumps(m) + "\n")
    p.stdin.flush()
    if notify:
        return None
    while True:
        r = json.loads(p.stdout.readline())
        if r.get("id") == n:
            return r


def tool(name, **args):
    r = call("tools/call", {"name": name, "arguments": args})
    if "error" in r or r["result"].get("isError"):
        raise SystemExit(f"{name} failed: {r}")
    return r["result"]["content"][0]["text"]


def stats(xml):
    root = ET.fromstring(xml[xml.index("<mxGraphModel"):])
    cells = {c.get("id"): c for c in root.iter("mxCell")}
    edges = [c for c in cells.values() if c.get("edge") == "1"]
    wired = [e for e in edges if e.get("source")]
    dangling = [e.get("id") for e in wired if e.get("source") not in cells or e.get("target") not in cells]
    return sum(c.get("vertex") == "1" for c in cells.values()), len(wired), dangling


call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                    "clientInfo": {"name": "ricebot-wiring", "version": "1"}})
call("notifications/initialized", notify=True)
names = (pdir / "names.txt").read_text().split("\n")[:-1]
for i, name in enumerate(names):
    print(tool("set_page", path=path, page=str(i), content=(pdir / f"{i}.xml").read_text()))
listed = json.loads(tool("list_pages", path=path))
assert [pg["name"] for pg in listed] == names, "page names/order differ"
ok = True
for i, name in enumerate(names):
    src = stats((pdir / f"{i}.xml").read_text())
    got = stats(tool("get_page", path=path, page=str(i)))
    good = src == got and not got[2]
    ok &= good
    print(f"get_page {i} {name:16s} vertices={got[0]:3d} wires={got[1]:3d} dangling={len(got[2])} "
          f"{'OK' if good else 'MISMATCH vs source ' + str(src[:2])}")
p.terminate()
sys.exit(0 if ok else 1)
