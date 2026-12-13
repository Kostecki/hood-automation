# Builds the kitchen hood ESP carrier case in Autodesk Fusion: a base with pins the PCB drops
# onto, and a snap-on lid whose tubes clamp the board down (same scheme as smart-usb-relay's
# case/build_case.py, helpers copied from there). Run inside Fusion (Scripts and Add-Ins, or the
# Fusion MCP); it rebuilds the "Case base" and "Case lid" components in the active design, so
# change a number and re-run.
#
# Coordinates match KiCad's STEP export of hardware/esp-carrier (mm, z = 0 at the PCB's bottom
# face, y negated): board x 100..153, y -132..-100. Both cables enter at the top edge (y -100):
# the SuperMini's USB-C through the wall, the JST-XH plug down through an opening in the lid.
#   kicad-cli pcb export step --subst-models -f -o case/board.step \
#     hardware/esp-carrier/esp-carrier.kicad_pcb
import adsk.core
import adsk.fusion

# Board (from the KiCad layout; MODULE_TOP and USB_* copied from smart-usb-relay, where the same
# SuperMini on the same headers was measured and fits - confirmed 2026-12-12)
X0, X1, Y0, Y1 = 100.0, 153.0, -132.0, -100.0
PCB_T = 1.6
MODULE_TOP = 12.7  # PCB bottom to the top of the SuperMini's USB-C
TAIL = 1.5  # solder tails below the PCB (trim them)
HOLES = [(148.0, -104.5), (104.5, -128.3)]  # M3 (3.2 mm)
USB_CX = 113.0  # SuperMini centre; its USB-C faces +y, front 0.55 mm in from the board edge
USB_FRONT = -100.55
USB_W, USB_H = 8.94, 3.15  # receptacle body
PLUG_W, PLUG_H = 12.6, 6.8  # pocket for the cable's overmould, so the plug seats fully
JST = (124.5, -108.05, 139.5, -102.2)  # J1 (B5B-XH-A, vertical) body outline x0, y0, x1, y1
JST_GAP = 0.6  # around the plug housing in the lid opening

# Print (FDM, 0.4 mm nozzle)
WALL, FLOOR, ROOF = 2.0, 1.6, 1.6
CLR = 0.3  # board to inner wall
USB_GAP = 0.2  # around the receptacle
HEADROOM = 1.0  # above the SuperMini
STANDOFF_EXTRA = 0.8  # below the tails
POST_D = 5.5  # supports under the mounting holes
PIN_D, PIN_ABOVE, PIN_CHAMFER = 2.9, 1.0, 0.4  # locating pins through the 3.2 mm holes
TUBE_D, TUBE_BORE = 5.5, 3.4  # lid tubes that clamp the board down around each pin
PRELOAD = 0.0  # make the tubes longer (0.1-0.2) if the board rattles
LIP_T, LIP_H, FIT = 0.8, 2.0, 0.1  # base lip the lid slides over (on the short x walls)
LIP_INSET = 3.0  # lips stop short of the rounded corners
SNAP, SNAP_LEN = 0.5, 20.0  # snap ridge on each lip; catches by SNAP - FIT
SNAP_UP, SNAP_DOWN = 1.0, 0.5  # flank heights above/below the ridge's peak (0.5 = 45°, prints unsupported)
# Square magnets embedded in the base's floor, to hold the case on steel: the pocket is closed
# underneath, the print pauses at PAUSE_Z (above the bed) to drop the magnets in, and the next layer
# bridges over them - no glue. Each sits under a part of the board with no
# solder tails (between the SuperMini's pin rows, and the free corner by H1), inside a boss that
# rises from the floor.
MAGNET_W, MAGNET_T = 10.0, 2.95  # square magnet, side and thickness (measured)
MAGNET_FIT, MAGNET_SKIN = 0.15, 0.6  # clearance per side; plastic above the magnet
MAGNET_UNDER = 0.4  # plastic between the magnet and the steel (2 layers)
LAYER = 0.2  # print layer height: the pocket top lands on a layer boundary
MAGNET_TOP_GAP = 0.25  # room above the magnet: the next layer must bridge, not land on the magnet
# (PETG does not stick to the plating; with 0.05 mm the strands were dragged off and curled up)
MAGNETS = [(113.0, -112.6), (145.0, -120.0)]

# Looks
CORNER_R = 4.0
TOP_R, BOTTOM_R = 1.5, 1.0
SEAM = 0.4
SLOT_R, POCKET_R = 1.5, 2.5

# Derived
STANDOFF = TAIL + STANDOFF_EXTRA
IX0, IX1, IY0, IY1 = X0 - CLR, X1 + CLR, Y0 - CLR, Y1 + CLR  # cavity
OX0, OX1, OY0, OY1 = IX0 - WALL, IX1 + WALL, IY0 - WALL, IY1 + WALL  # outside
Z_FLOOR_IN = -STANDOFF
Z_BOT = Z_FLOOR_IN - FLOOR - 0.6  # floor thickened to keep the magnet bosses below the PCB


def magnet_pocket(z_bot):
    """Closed magnet pocket (bottom, top) for a part whose bottom face is z_bot. The top is the
    first layer boundary above the magnet: pause the print before the layer that starts there."""
    import math
    bottom = z_bot + MAGNET_UNDER
    layers = math.ceil(round((MAGNET_UNDER + MAGNET_T + MAGNET_TOP_GAP) / LAYER, 6))
    return bottom, z_bot + layers * LAYER


POCKET_BOT, POCKET_TOP = magnet_pocket(Z_BOT)
PAUSE_Z = POCKET_TOP - Z_BOT  # above the bed
Z_ROOF_IN = MODULE_TOP + HEADROOM
Z_TOP = Z_ROOF_IN + ROOF
Z_USB = MODULE_TOP - USB_H / 2  # receptacle centre
Z_SPLIT = Z_USB  # through the middle of the USB-C opening
CY = (Y0 + Y1) / 2

NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
CUT = adsk.fusion.FeatureOperations.CutFeatureOperation


def cm(v):
    return v / 10.0


def val(mm):
    return adsk.core.ValueInput.createByReal(cm(mm))


def _extrude(comp, prof, body, op, start, length, negative=False):
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(prof, op)
    inp.startExtent = adsk.fusion.OffsetStartDefinition.create(val(start))
    direction = adsk.fusion.ExtentDirections
    inp.setOneSideExtent(
        adsk.fusion.DistanceExtentDefinition.create(val(length)),
        direction.NegativeExtentDirection if negative else direction.PositiveExtentDirection,
    )
    if body is not None:
        inp.participantBodies = [body]
    feature = ext.add(inp)
    return feature.bodies.item(0) if op == NEW else body


def _rect(sk, p0, p1, r):
    """Rectangle between two sketch points, with corner radius r (0 for square)."""
    lines = sk.sketchCurves.sketchLines.addTwoPointRectangle(p0, p1)
    if r > 0:
        arcs = sk.sketchCurves.sketchArcs
        n = lines.count
        for i in range(n):
            a, b = lines.item(i), lines.item((i + 1) % n)
            shared = next(p for p in (a.startSketchPoint, a.endSketchPoint)
                          if p in (b.startSketchPoint, b.endSketchPoint)
                          or any(p.geometry.isEqualTo(q.geometry)
                                 for q in (b.startSketchPoint, b.endSketchPoint)))
            arcs.addFillet(a, shared.geometry, b, shared.geometry, cm(r))
    sk.isVisible = False
    return sk.profiles.item(0)


def box(comp, body, op, x0, y0, x1, y1, z0, z1, r=0.0):
    sk = comp.sketches.add(comp.xYConstructionPlane)
    prof = _rect(sk, adsk.core.Point3D.create(cm(x0), cm(y0), 0),
                 adsk.core.Point3D.create(cm(x1), cm(y1), 0), r)
    return _extrude(comp, prof, body, op, z0, z1 - z0)


def cylinder(comp, body, op, x, y, d, z0, z1):
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(cm(x), cm(y), 0), cm(d / 2))
    sk.isVisible = False
    return _extrude(comp, sk.profiles.item(0), body, op, z0, z1 - z0)


def _yz_sketch(comp):
    sk = comp.sketches.add(comp.yZConstructionPlane)
    normal = sk.xDirection.crossProduct(sk.yDirection)
    return sk, (1 if normal.x > 0 else -1)


def _yz(sk, y, z):
    return sk.modelToSketchSpace(adsk.core.Point3D.create(0, cm(y), cm(z)))


def prism_x(comp, body, op, yz_points, x0, x1):
    """Polygon in the YZ plane (model y, z), extruded along +x from x0 to x1."""
    sk, s = _yz_sketch(comp)
    pts = [_yz(sk, y, z) for y, z in yz_points]
    lines = sk.sketchCurves.sketchLines
    for a, b in zip(pts, pts[1:] + pts[:1]):
        lines.addByTwoPoints(a, b)
    sk.isVisible = False
    return _extrude(comp, sk.profiles.item(0), body, op, s * x0, x1 - x0, negative=s < 0)


def rect_x(comp, body, op, y0, z0, y1, z1, r, x0, x1):
    """Rounded rectangle in the YZ plane, extruded along +x from x0 to x1."""
    sk, s = _yz_sketch(comp)
    prof = _rect(sk, _yz(sk, y0, z0), _yz(sk, y1, z1), r)
    return _extrude(comp, prof, body, op, s * x0, x1 - x0, negative=s < 0)


def edges_at_z(body, z):
    edges = adsk.core.ObjectCollection.create()
    for edge in body.edges:
        bb = edge.boundingBox
        if abs(bb.minPoint.z - cm(z)) < 1e-4 and abs(bb.maxPoint.z - cm(z)) < 1e-4:
            edges.add(edge)
    return edges


def fillet(comp, edges, r):
    fillets = comp.features.filletFeatures
    inp = fillets.createInput()
    inp.edgeSetInputs.addConstantRadiusEdgeSet(edges, val(r), True)
    fillets.add(inp)


def chamfer(comp, edges, d):
    chamfers = comp.features.chamferFeatures
    inp = chamfers.createInput2()
    inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges, val(d), False)
    chamfers.add(inp)


def polygon_z(comp, body, op, xy_points, z0, z1):
    sk = comp.sketches.add(comp.xYConstructionPlane)
    pts = [adsk.core.Point3D.create(cm(x), cm(y), 0) for x, y in xy_points]
    lines = sk.sketchCurves.sketchLines
    for a, b in zip(pts, pts[1:] + pts[:1]):
        lines.addByTwoPoints(a, b)
    sk.isVisible = False
    return _extrude(comp, sk.profiles.item(0), body, op, z0, z1 - z0)


def _xz_sketch(comp):
    sk = comp.sketches.add(comp.xZConstructionPlane)
    normal = sk.xDirection.crossProduct(sk.yDirection)
    return sk, (1 if normal.y > 0 else -1)


def _xz(sk, x, z):
    return sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), 0, cm(z)))


def rect_y(comp, body, op, x0, z0, x1, z1, r, y0, y1):
    """Rounded rectangle in the XZ plane (model x, z), extruded along +y from y0 to y1."""
    sk, s = _xz_sketch(comp)
    prof = _rect(sk, _xz(sk, x0, z0), _xz(sk, x1, z1), r)
    return _extrude(comp, prof, body, op, s * y0, y1 - y0, negative=s < 0)


def usb_opening(comp, body):
    """Receptacle slot through the top wall, plus the overmould pocket outside it. Both halves
    get the same cuts; the parting line runs through their middle."""
    sx0, sx1 = USB_CX - USB_W / 2 - USB_GAP, USB_CX + USB_W / 2 + USB_GAP
    sz0, sz1 = Z_USB - USB_H / 2 - USB_GAP, Z_USB + USB_H / 2 + USB_GAP
    px0, px1 = USB_CX - PLUG_W / 2, USB_CX + PLUG_W / 2
    pz0, pz1 = Z_USB - PLUG_H / 2, Z_USB + PLUG_H / 2
    rect_y(comp, body, CUT, sx0, sz0, sx1, sz1, SLOT_R, IY1 - 1, OY1 + 1)
    rect_y(comp, body, CUT, px0, pz0, px1, pz1, POCKET_R, USB_FRONT, OY1 + 1)


def snap_profile(face_x, outward, height, margin):
    """Ridge cross-section in the XZ plane (model x, z)."""
    zc = Z_SPLIT + LIP_H / 2
    return [(face_x, zc - SNAP_DOWN - margin), (face_x + outward * height, zc),
            (face_x, zc + SNAP_UP + margin)]


def prism_y(comp, body, op, xz_points, y0, y1):
    sk, s = _xz_sketch(comp)
    pts = [_xz(sk, x, z) for x, z in xz_points]
    lines = sk.sketchCurves.sketchLines
    for a, b in zip(pts, pts[1:] + pts[:1]):
        lines.addByTwoPoints(a, b)
    sk.isVisible = False
    return _extrude(comp, sk.profiles.item(0), body, op, s * y0, y1 - y0, negative=s < 0)


def build_base(comp):
    body = box(comp, None, NEW, OX0, OY0, OX1, OY1, Z_BOT, Z_SPLIT, r=CORNER_R)
    body.name = "Base"
    fillet(comp, edges_at_z(body, Z_BOT), BOTTOM_R)
    chamfer(comp, edges_at_z(body, Z_SPLIT), SEAM)
    # Lip on the short x walls: the top wall has the USB opening.
    ly0, ly1 = IY0 + LIP_INSET, IY1 - LIP_INSET
    box(comp, body, JOIN, IX0 - LIP_T, ly0, IX0 + 0.01, ly1, Z_SPLIT - 0.01, Z_SPLIT + LIP_H)
    box(comp, body, JOIN, IX1 - 0.01, ly0, IX1 + LIP_T, ly1, Z_SPLIT - 0.01, Z_SPLIT + LIP_H)
    box(comp, body, CUT, IX0, IY0, IX1, IY1, Z_FLOOR_IN, Z_SPLIT + LIP_H + 1)
    pin_top = PCB_T + PIN_ABOVE
    for x, y in HOLES:
        cylinder(comp, body, JOIN, x, y, POST_D, Z_FLOOR_IN - 0.01, 0)
        cylinder(comp, body, JOIN, x, y, PIN_D, -0.01, pin_top)
    tips = adsk.core.ObjectCollection.create()
    for edge in body.edges:
        geo = edge.geometry
        if (isinstance(geo, adsk.core.Circle3D) and abs(geo.radius - cm(PIN_D / 2)) < 1e-4
                and abs(geo.center.z - cm(pin_top)) < 1e-4):
            tips.add(edge)
    chamfer(comp, tips, PIN_CHAMFER)
    for face, out in ((IX0 - LIP_T, -1), (IX1 + LIP_T, 1)):
        prism_y(comp, body, JOIN, snap_profile(face + out * -0.01, out, SNAP + 0.01, 0.0),
                CY - SNAP_LEN / 2, CY + SNAP_LEN / 2)
    usb_opening(comp, body)
    pocket_top = POCKET_TOP
    boss_top = pocket_top + MAGNET_SKIN
    assert boss_top < -0.1, f"magnet boss reaches the PCB (z {boss_top:.2f})"
    for x, y in MAGNETS:
        if boss_top > Z_FLOOR_IN:
            b = MAGNET_W / 2 + 1.2
            box(comp, body, JOIN, x - b, y - b, x + b, y + b, Z_FLOOR_IN - 0.01, boss_top, r=1.0)
        p = MAGNET_W / 2 + MAGNET_FIT
        box(comp, body, CUT, x - p, y - p, x + p, y + p, POCKET_BOT, pocket_top)
    return body


def build_lid(comp):
    body = box(comp, None, NEW, OX0, OY0, OX1, OY1, Z_SPLIT, Z_TOP, r=CORNER_R)
    body.name = "Lid"
    fillet(comp, edges_at_z(body, Z_TOP), TOP_R)
    chamfer(comp, edges_at_z(body, Z_SPLIT), SEAM)
    box(comp, body, CUT, IX0, IY0, IX1, IY1, Z_SPLIT - 1, Z_ROOF_IN)
    # Recess for the base lip, and a groove for its snap ridge.
    ry0, ry1 = IY0 + LIP_INSET - FIT, IY1 - LIP_INSET + FIT
    rz = Z_SPLIT + LIP_H + FIT
    box(comp, body, CUT, IX0 - LIP_T - FIT, ry0, IX0 + 0.01, ry1, Z_SPLIT - 1, rz)
    box(comp, body, CUT, IX1 - 0.01, ry0, IX1 + LIP_T + FIT, ry1, Z_SPLIT - 1, rz)
    for face, out in ((IX0 - LIP_T - FIT, -1), (IX1 + LIP_T + FIT, 1)):
        prism_y(comp, body, CUT, snap_profile(face - out * 0.01, out, SNAP + 0.1 - FIT, 0.1),
                CY - SNAP_LEN / 2 - 1, CY + SNAP_LEN / 2 + 1)
    usb_opening(comp, body)
    # The JST-XH plug goes in from above, through the lid.
    jx0, jy0, jx1, jy1 = JST
    box(comp, body, CUT, jx0 - JST_GAP, jy0 - JST_GAP, jx1 + JST_GAP, jy1 + JST_GAP,
        Z_ROOF_IN - 1, Z_TOP + 1, r=1.0)
    # Clamp tubes onto the board around the mounting holes; the pin tips sit in the bore.
    tube_bottom = PCB_T - PRELOAD
    for x, y in HOLES:
        cylinder(comp, body, JOIN, x, y, TUBE_D, tube_bottom, Z_ROOF_IN + 0.01)
        cylinder(comp, body, CUT, x, y, TUBE_BORE, tube_bottom - 0.01, PCB_T + PIN_ABOVE + 0.5)
    return body


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    if design.designIntent == adsk.fusion.DesignIntentTypes.PartDesignIntentType:
        design.designIntent = adsk.fusion.DesignIntentTypes.HybridDesignIntentType  # 2 components
    for occ in list(root.occurrences):
        if occ.component.name in ("Case base", "Case lid"):
            occ.deleteMe()
    results = {}
    for name, build in (("Case base", build_base), ("Case lid", build_lid)):
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = name
        body = build(occ.component)
        bb = body.boundingBox
        results[name] = [round(v * 10, 2) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z,
                                                     bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)]
    print(results)
    print(f"outside {OX1 - OX0:.1f} x {OY1 - OY0:.1f} x {Z_TOP - Z_BOT:.1f} mm, split at z {Z_SPLIT:.2f}")
    print(f"magnets: pocket {POCKET_BOT - Z_BOT:.2f}..{PAUSE_Z:.2f} mm above the bed; pause on the {PAUSE_Z + LAYER:.2f} mm layer in PrusaSlicer (it pauses before printing that layer)")
