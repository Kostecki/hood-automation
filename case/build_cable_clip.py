# Builds a magnetic cable-tie mount for routing the JST cable inside the hood: a 14 x 14 mm block
# with a square magnet pressed into a pocket in the bottom (same pocket as the cases, taken from
# build_adapter_tray.py and test-printed with build_magnet_test.py) and a tunnel above it for a
# cable tie, which goes around the cable on top. Print bottom down, no supports.
# Run inside Fusion; it rebuilds the "Cable clip" component in the active design.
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
box, fillet, edges_at_z = _tray["box"], _tray["fillet"], _tray["edges_at_z"]
NEW, CUT = _tray["NEW"], _tray["CUT"]

SIDE = 14.0  # footprint, square
CORNER_R = 2.0
BOTTOM_R, TOP_R = 1.0, 1.0
TIE_W, TIE_H = 4.5, 2.0  # tunnel for ties up to ~4 mm wide (2.5 and 3.6 mm ties fit)
ROOF = 1.4  # plastic above the tunnel

POCKET_TOP = MAGNET_T + 0.1  # magnet sits 0.1 mm below the bottom face
TUNNEL_Z0 = POCKET_TOP + MAGNET_SKIN
TUNNEL_Z1 = TUNNEL_Z0 + TIE_H
HEIGHT = TUNNEL_Z1 + ROOF


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    if design.designIntent == adsk.fusion.DesignIntentTypes.PartDesignIntentType:
        design.designIntent = adsk.fusion.DesignIntentTypes.HybridDesignIntentType
    for occ in list(root.occurrences):
        if occ.component.name == "Cable clip":
            occ.deleteMe()
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = "Cable clip"
    h = SIDE / 2
    body = box(comp, None, NEW, -h, -h, h, h, 0, HEIGHT, r=CORNER_R)
    body.name = "Cable clip"
    fillet(comp, edges_at_z(body, 0), BOTTOM_R)
    fillet(comp, edges_at_z(body, HEIGHT), TOP_R)
    p = MAGNET_W / 2 + MAGNET_FIT
    box(comp, body, CUT, -p, -p, p, p, -1, POCKET_TOP)
    # Tunnel along x, straight through.
    box(comp, body, CUT, -h - 1, -TIE_W / 2, h + 1, TIE_W / 2, TUNNEL_Z0, TUNNEL_Z1)
    print(f"{SIDE} x {SIDE} x {HEIGHT:.2f} mm; tunnel {TIE_W} x {TIE_H} at z {TUNNEL_Z0:.2f}")
