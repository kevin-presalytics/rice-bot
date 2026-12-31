#!/usr/bin/env python3
"""Rebuild every generated image / PDF / SVG sheet from the model files of THIS worktree.

Nothing generated is committed: all of it lands in cad/out/ (gitignored, deleted with the worktree), so it always
shows the current state of the design.  PR pictures are attached to the PR, not stored in git.

  cad/scripts/regen.py carriers [--sub CHS,DRV,...|all] [--only views|sheets|data] [--no-gui]
  cad/scripts/regen.py single-level
  cad/scripts/regen.py main

carriers      cad/alt-carriers/rice-bot-carriers.FCStd
  data    (headless)  x_bom -> exports/bom.csv|md + out build/bom.json;  sub_geom -> build/interfaces-geom.json;
                      y_drawings (whole robot + each subsystem) -> page contents (SVG) in out/alt-carriers/**/build;
                      sub_interfaces -> packages/<sub>/interfaces.md|csv (tracked text)
  views   (GUI)       out/alt-carriers/images/all/*.png  and, per subsystem, packages/<sub>/images/*.png
  sheets  (GUI)       out/alt-carriers/drawings/ and packages/<sub>/drawings/ : PDF + SVG + PNG of every sheet
single-level  cad/alt-single-level/rice-bot-single-level.FCStd   (data, views, sheets; same layout under out/alt-single-level)
main          cad/rice-bot.FCStd   final-assembly views and the pages stored in the file -> out/rice-bot/{images,drawings}

Needs: FreeCAD 1.1.3 AppImage (env FREECAD, default ~/Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage) for the headless steps;
for views and sheets a FreeCAD GUI with the MCP RPC server (tools/fc.py --ping); `pdftoppm` (poppler-utils).
The GUI document is opened from THIS worktree if it is not open already (a copy from another worktree is left alone).
The model file is never saved.
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

WT = Path(__file__).resolve().parents[2]
FC = os.environ.get("FREECAD", str(Path.home() / "Apps/FreeCAD_1.1.3-Linux-x86_64-py311.AppImage"))
FCPY = WT / "tools/fc.py"
ENV = dict(os.environ, RB_WT=str(WT))
CODES = {"CHS": "chassis", "DRV": "drivetrain", "VAC": "vacuum", "PWR": "power", "ELE": "electronics", "SEN": "sensing"}


def headless(script, **env):
    print("  headless", Path(script).name, " ".join("%s=%s" % kv for kv in env.items()), flush=True)
    r = subprocess.run([FC, "freecadcmd", str(script)], env=dict(ENV, **env), capture_output=True, text=True)
    out = (r.stdout + r.stderr).replace("\r", "\n")
    bad = [l for l in out.splitlines() if "Traceback" in l or "Error" in l]
    if r.returncode or bad:
        sys.exit("FAILED %s\n%s" % (script, out[-2500:]))


def gui(code_or_file, is_file=False):
    a = [sys.executable, str(FCPY)] + ([code_or_file] if is_file else ["-c", code_or_file])
    r = subprocess.run(a, capture_output=True, text=True)
    out = r.stdout + r.stderr
    if r.returncode or "ERROR" in out or "not reachable" in out:
        sys.exit("FAILED (GUI) %s\n%s" % (code_or_file[:80], out[-2500:]))
    return out


def gui_open(fcstd, prefix):
    """Open (or find) THIS worktree's model in the GUI; set RB_WT / RB_DOC; return the document name."""
    out = gui("""import FreeCAD as App, FreeCADGui as Gui, builtins, os
builtins.RB_WT = %r
p = os.path.realpath(%r); name = None
for d in App.listDocuments().values():
    if d.FileName and os.path.realpath(d.FileName) == p: name = d.Name
if name is None:
    d = App.openDocument(p); name = d.Name
builtins.RB_DOC = name; Gui.setActiveDocument(name)
print("DOC", name, [d for d in App.listDocuments() if d.startswith(%r)])""" % (str(WT), str(fcstd), prefix))
    line = [l for l in out.splitlines() if l.startswith("DOC ")][-1]
    print("  GUI document:", line[4:])
    return line.split()[1]


def pngs(folder):
    for f in sorted(Path(folder).glob("*.pdf")):
        subprocess.run(["pdftoppm", "-r", "110", "-png", "-singlefile", str(f), str(f.with_suffix(""))], check=True)


def pages(builddir):
    return ["envelope", "exploded"] + ["bom-%d" % k for k in range(1, len(list(Path(builddir).glob("bom-*.svg"))) + 1)]


def carriers(a):
    A = WT / "cad/alt-carriers"; O = WT / "cad/out/alt-carriers"; S = A / "scripts"
    subs = list(CODES) if a.sub == "all" else [] if a.sub == "none" else a.sub.split(",")
    if a.only in (None, "data"):
        print("== data (headless)")
        headless(S / "x_bom.py"); headless(S / "sub_geom.py")
        (O / "build/ghost-iso.json").unlink(missing_ok=True)   # cache of the exterior outline used for the ghosted isos: must follow the model
        headless(S / "y_drawings.py")
        for c in subs: headless(S / "y_drawings.py", Y_SUB=c)
        subprocess.run([sys.executable, str(S / "sub_interfaces.py")], env=ENV, check=True, capture_output=True)
    if a.no_gui: return
    if a.only in (None, "views"):
        print("== views (GUI)"); gui_open(A / "rice-bot-carriers.FCStd", "rice_bot_carriers")
        gui("SUB = None; VIEW = 'main'"); gui(str(S / "v_shots.py"), True); gui(str(S / "ce_explode.py"), True)
        for c in subs:
            gui("SUB = %r; VIEW = 'main'" % c); gui(str(S / "sub_shots.py"), True); gui(str(S / "ce_explode.py"), True)
    if a.only in (None, "sheets"):
        print("== sheets (GUI)"); gui_open(A / "rice-bot-carriers.FCStd", "rice_bot_carriers")
        for c in [None] + subs:
            d = O if c is None else O / "packages" / CODES[c]
            for p in [q for q in pages(d / "build") if not a.pages or q in a.pages.split(",")]:
                gui("SUB = %r; PAGE = %r" % (c, p)); gui(str(S / "z_pages.py"), True)
            pngs(d / "drawings")
    print("done ->", O)


def single_level(a):
    A = WT / "cad/alt-single-level"; O = WT / "cad/out/alt-single-level"; S = A / "scripts"
    if a.only in (None, "data"):
        headless(S / "x_bom.py"); headless(S / "y_drawings.py")
    if a.no_gui: return
    gui_open(A / "rice-bot-single-level.FCStd", "rice_bot_single_level")
    if a.only in (None, "views"): gui(str(S / "v_shots.py"), True)
    if a.only in (None, "sheets"):
        for p in pages(O / "build"):
            gui("PAGE = %r" % p); gui(str(S / "z_pages.py"), True)
        pngs(O / "drawings")
    print("done ->", O)


def main_model(a):
    C = WT / "cad"; O = C / "out/rice-bot"; S = C / "scripts"
    (O / "drawings").mkdir(parents=True, exist_ok=True)
    gui_open(C / "rice-bot.FCStd", "rice_bot")
    gui(str(S / "stage3-build/i_final_views.py"), True)
    for page, base in (("Envelope_Drawing", "envelope-drawing"), ("Exploded_Drawing", "exploded-drawing"),
                       ("BOM_Sheet", "bom-sheet-1"), ("BOM_Sheet_2", "bom-sheet-2"), ("BOM_Sheet_3", "bom-sheet-3")):
        gui("PAGE = %r; BASE = %r" % (page, base)); gui(str(S / "drawings-build/i_export.py"), True)
    pngs(O / "drawings")
    print("done ->", O)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["carriers", "single-level", "main"])
    ap.add_argument("--sub", default="all", help="carriers: CHS,DRV,VAC,PWR,ELE,SEN, all, or none (whole robot only)")
    ap.add_argument("--pages", help="carriers sheets: only these (envelope,exploded,bom-1,...)")
    ap.add_argument("--only", choices=["data", "views", "sheets"])
    ap.add_argument("--no-gui", action="store_true", help="run only the headless steps")
    a = ap.parse_args()
    {"carriers": carriers, "single-level": single_level, "main": main_model}[a.what](a)
