#!/usr/bin/env python3
"""Run a Python script inside the running FreeCAD (MCP addon XML-RPC on localhost:9875).

Usage:
  python3 tools/fc.py script.py          # run on the GUI thread (safe for document changes)
  python3 tools/fc.py -c "print(App.ActiveDocument.Name)"
  python3 tools/fc.py --ping

The code runs via the addon's `execute_code` (GUI thread, ~90 s limit, stdout returned).
Module-level names persist between calls (shared globals), so a slow load can be
split across calls. Never create/modify documents from `execute_code_async`: it runs
off the GUI thread and crashed FreeCAD on 2026-11-30.
"""
import sys
import xmlrpc.client

URL = "http://localhost:9875"


def main() -> int:
    args = sys.argv[1:]
    s = xmlrpc.client.ServerProxy(URL, allow_none=True)
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if args[0] == "--ping":
        try:
            print(s.ping() if hasattr(s, "ping") else "ok")
        except Exception as e:  # noqa: BLE001
            print(f"FreeCAD RPC not reachable: {e}")
            return 1
        return 0
    code = args[1] if args[0] == "-c" else open(args[0]).read()
    try:
        res = s.execute_code(code)
    except ConnectionRefusedError:
        print("FreeCAD RPC not reachable (is FreeCAD running with the MCP RPC server?)")
        return 2
    if res.get("success"):
        msg = res.get("message", "")
        print(msg.split("Output: ", 1)[-1])
        return 0
    print("ERROR:", res.get("error") or res)
    return 1


if __name__ == "__main__":
    sys.exit(main())
