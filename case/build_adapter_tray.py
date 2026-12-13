# Builds an open tray for the kitchen hood adapter board in Autodesk Fusion: the board sits on two
# posts with M3 heat-set inserts and is held by two M3 screws through its mounting holes. The flat
# bottom sticks to the side of the hood's plastic control box (double-sided tape). No lid: the box headers' latches
# and all three cables stay free. Run inside Fusion; it rebuilds the "Adapter tray" component in
# the active design, so change a number and re-run. Helpers copied from build_case.py.
#
# Coordinates match KiCad's STEP export of hardware/hood-adapter (mm, z = 0 at the PCB's bottom
# face, y negated): board x 100..180, y -151..-100.
import adsk.core
import adsk.fusion

# Board (from the KiCad layout)
X0, X1, Y0, Y1 = 100.0, 180.0, -151.0, -100.0
PCB_T = 1.6
HOLES = [(104.0, -146.5), (176.0, -120.0)]  # M3 (3.2 mm)

# Heat-set insert (common M3 x 5.7 mm, 4.6 mm OD): hole diameter and depth for it
INSERT_HOLE_D, INSERT_DEPTH = 4.0, 6.7
POST_D = 8.0

# Square magnets glued into pockets in the bottom face. The board sits high enough on the posts
# that the bosses over them clear every solder tail, so they can go anywhere.
MAGNET_W, MAGNET_T = 10.0, 2.95
MAGNET_FIT, MAGNET_SKIN = 0.15, 0.6
MAGNETS = []  # none: the tray sits on the plastic control box (were (122, -125.5), (158, -125.5))

# Print (FDM, 0.4 mm nozzle; PETG for the warm hood)
WALL, FLOOR = 2.0, 1.6
CLR = 0.3  # board to inner wall
WALL_ABOVE = 3.0  # wall top above the board's top face
TAIL = 1.5  # solder tails below the PCB (trim them)
INSERT_SKIN = 0.8  # plastic under the insert hole

# Looks
CORNER_R = 4.0
TOP_R, BOTTOM_R = 1.0, 1.0

# Derived: the posts set the board height, deep enough for the insert
Z_BOT = -(INSERT_DEPTH + INSERT_SKIN)
Z_FLOOR_IN = Z_BOT + FLOOR
Z_TOP = PCB_T + WALL_ABOVE
IX0, IX1, IY0, IY1 = X0 - CLR, X1 + CLR, Y0 - CLR, Y1 + CLR  # cavity
OX0, OX1, OY0, OY1 = IX0 - WALL, IX1 + WALL, IY0 - WALL, IY1 + WALL  # outside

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


def build_tray(comp):
    body = box(comp, None, NEW, OX0, OY0, OX1, OY1, Z_BOT, Z_TOP, r=CORNER_R)
    body.name = "Tray"
    fillet(comp, edges_at_z(body, Z_BOT), BOTTOM_R)
    fillet(comp, edges_at_z(body, Z_TOP), TOP_R)
    box(comp, body, CUT, IX0, IY0, IX1, IY1, Z_FLOOR_IN, Z_TOP + 1)
    for x, y in HOLES:
        cylinder(comp, body, JOIN, x, y, POST_D, Z_FLOOR_IN - 0.01, 0)
        cylinder(comp, body, CUT, x, y, INSERT_HOLE_D, -INSERT_DEPTH, 0.1)
    pocket_top = Z_BOT + MAGNET_T + 0.1
    boss_top = pocket_top + MAGNET_SKIN
    assert boss_top < -TAIL - 0.3, f"magnet boss reaches the solder tails (z {boss_top:.2f})"
    for x, y in MAGNETS:
        if boss_top > Z_FLOOR_IN:
            b = MAGNET_W / 2 + 1.2
            box(comp, body, JOIN, x - b, y - b, x + b, y + b, Z_FLOOR_IN - 0.01, boss_top, r=1.0)
        p = MAGNET_W / 2 + MAGNET_FIT
        box(comp, body, CUT, x - p, y - p, x + p, y + p, Z_BOT - 1, pocket_top)
    return body


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    if design.designIntent == adsk.fusion.DesignIntentTypes.PartDesignIntentType:
        design.designIntent = adsk.fusion.DesignIntentTypes.HybridDesignIntentType
    for occ in list(root.occurrences):
        if occ.component.name == "Adapter tray":
            occ.deleteMe()
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    occ.component.name = "Adapter tray"
    body = build_tray(occ.component)
    bb = body.boundingBox
    print([round(v * 10, 2) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z,
                                       bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)])
    print(f"outside {OX1 - OX0:.1f} x {OY1 - OY0:.1f} x {Z_TOP - Z_BOT:.1f} mm; "
          f"board bottom {-Z_BOT:.1f} mm above the tray bottom")
