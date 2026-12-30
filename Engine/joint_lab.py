"""Isolated native Assembly solver trials. Coordinates in mm, angles in degrees."""
from contextlib import contextmanager
from pathlib import Path
import sys
import FreeCAD as A
import Part

V, P, R = A.Vector, A.Placement, A.Rotation
Z = V(0, 0, 1)


def load_runtime():
    path = str(Path(A.getHomePath()) / 'Mod' / 'Assembly')
    if path not in sys.path:
        sys.path.append(path)
    import AssemblyApp
    import JointObject
    return JointObject


def example(name):
    if name == 'Drawer':
        rails = Part.makeBox(100, 70, 4, V(-50, -35, -4))
        tray = Part.makeBox(90, 60, 22, V(-45, -30, 0))
        tray = tray.cut(Part.makeBox(84, 54, 22, V(-42, -27, 3)))
        return rails, tray, P(V(), R(Z, V(1, 0, 0))), 'Slider'
    pin = Part.makeCylinder(5, 36, V(0, 0, -18))
    if name == 'Wheel':
        rim = Part.makeCylinder(38, 8, V(0, 0, -4)).cut(pin)
        for i in range(5):
            p = R(Z, i*72).multVec(V(23, 0, -5))
            rim = rim.cut(Part.makeCylinder(7, 10, p))
        return pin, rim, P(), 'Cylindrical'
    if name == 'Hinge':
        leaf = Part.makeCylinder(8, 24, V(0, 0, -12))
        leaf = leaf.fuse(Part.makeBox(42, 4, 24, V(6, -2, -12)))
        # Keep the barrel clear of the fixed leaf.
        fixed = pin.fuse(Part.makeBox(44, 4, 4, V(-44, -2, 12)))
        return fixed, leaf.cut(pin), P(), 'Revolute'
    raise ValueError(name)


@contextmanager
def trial(fixed, moving, frame, kind):
    J = load_runtime()
    previous = A.ActiveDocument
    d = A.newDocument('MotionTrial')
    try:
        a = d.addObject('Assembly::AssemblyObject', 'Assembly')
        group = a.newObject('Assembly::JointGroup', 'Joints')
        base = a.newObject('Part::Feature', 'Anchor')
        part = a.newObject('Part::Feature', 'Follower')
        base.Shape, part.Shape = fixed, moving
        d.recompute()
        J.GroundedJoint(group.newObject('App::FeaturePython', 'GroundedJoint'), base)
        connect(group, base, part, frame, kind)
        d.recompute()
        yield d
    finally:
        A.closeDocument(d.Name)
        if previous:
            A.setActiveDocument(previous.Name)


def connect(group, base, part, frame, kind):
    J = load_runtime()
    joint = group.newObject('App::FeaturePython', 'Motion')
    J.Joint(joint, J.JointTypes.index(kind))
    joint.Detach1 = joint.Detach2 = True
    joint.Reference1 = (base, ['Face1'])
    joint.Reference2 = (part, ['Face1'])
    joint.Placement1 = base.Placement.inverse().multiply(frame)
    joint.Placement2 = part.Placement.inverse().multiply(frame)
    return joint


def seed(joint, degrees, travel, lateral=0):
    frame = joint.Reference1[0].Placement.multiply(joint.Placement1)
    delta = P(V(lateral, 0, travel), R(Z, degrees))
    joint.Reference2[0].Placement = frame.multiply(delta).multiply(joint.Placement2.inverse())


def solve(d, degrees=0, travel=0, lateral=0):
    """Seed a position and let Assembly remove forbidden degrees of freedom."""
    seed(d.Motion, degrees, travel, lateral)
    return resolve(d)


def resolve(d):
    status = d.Assembly.solve()
    if status != 0:
        raise RuntimeError('Assembly solver status %s' % status)
    d.recompute()
    return d.Follower.Shape
