# Builds a small test print for one magnet pocket, with the same numbers as the cases (taken from
# build_adapter_tray.py): pocket size, depth, skin above it and the rounded bottom edge. Print it
# bottom down like the cases and check that the magnet sits just below the bottom face.
# Run inside Fusion; it rebuilds the "Magnet test" component in the active design.
import os

import adsk.core
import adsk.fusion

# Fusion's MCP execs the script without __file__: then set HOOD_CASE_DIR to this folder.
_here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else \
    os.environ.get("HOOD_CASE_DIR", os.getcwd())
_tray = {"__name__": "tray"}
with open(os.path.join(_here, "build_adapter_tray.py"), encoding="utf-8") as _f:
    exec(compile(_f.read(), "build_adapter_tray.py", "exec"), _tray)

MAGNET_W, MAGNET_T = _tray["MAGNET_W"], _tray["MAGNET_T"]
MAGNET_FIT, MAGNET_SKIN = _tray["MAGNET_FIT"], _tray["MAGNET_SKIN"]
BOTTOM_R = _tray["BOTTOM_R"]
box, fillet, edges_at_z = _tray["box"], _tray["fillet"], _tray["edges_at_z"]
NEW, CUT = _tray["NEW"], _tray["CUT"]

SIDE = 16.0  # block side: about 2.8 mm of wall around the pocket
POCKET_TOP = MAGNET_T + 0.1  # same recess as the cases
HEIGHT = POCKET_TOP + MAGNET_SKIN


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    if design.designIntent == adsk.fusion.DesignIntentTypes.PartDesignIntentType:
        design.designIntent = adsk.fusion.DesignIntentTypes.HybridDesignIntentType
    for occ in list(root.occurrences):
        if occ.component.name == "Magnet test":
            occ.deleteMe()
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = "Magnet test"
    h = SIDE / 2
    body = box(comp, None, NEW, -h, -h, h, h, 0, HEIGHT, r=3.0)
    body.name = "Magnet test"
    fillet(comp, edges_at_z(body, 0), BOTTOM_R)
    p = MAGNET_W / 2 + MAGNET_FIT
    box(comp, body, CUT, -p, -p, p, p, -1, POCKET_TOP)
    print(f"{SIDE} x {SIDE} x {HEIGHT:.2f} mm, pocket {2 * p:.2f} square x {POCKET_TOP:.2f} deep")
