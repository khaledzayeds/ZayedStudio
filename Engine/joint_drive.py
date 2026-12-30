"""Drive a mate with a native solver and carry its rigid descendants."""
from contextlib import contextmanager
from math import isfinite
import face_mate as F
import joint_lab as lab
import model as M
import Part


def settings(mate):
    if getattr(mate, 'DriveType', ''):
        return mate.DriveType, list(mate.DriveLimits)
    return ('Cylindrical' if F.axial(mate) else 'Slider',
            [min(-180, mate.Twist), max(180, mate.Twist),
             min(-50, mate.Gap) if F.axial(mate) else 0, max(100, mate.Gap)])


def validate(mate, kind, limits, angle, travel):
    if kind not in ('Slider', 'Cylindrical', 'Revolute') or (not F.axial(mate) and kind != 'Slider'):
        raise ValueError('Check joint type • راجع نوع الحركة')
    if len(limits) != 4 or not all(map(isfinite, [*limits, angle, travel])):
        raise ValueError('Invalid limits')
    lo, hi, start, end = limits
    if not lo <= angle <= hi or not start <= travel <= end or (not F.axial(mate) and start < 0):
        raise ValueError('Outside limits • خارج حدود الحركة')
    if (kind == 'Slider' and angle != mate.Twist) or (kind == 'Revolute' and travel != mate.Gap):
        raise ValueError('Locked axis • محور مقفول')


def branch(mate):
    result = [mate]
    for parent in result:
        result.extend(child for child in parent.InList if F.ours(child) and child.MateBase[0] == parent)
    return result


def check(shapes, stationary):
    for obj, shape in shapes:
        for other in stationary:
            fixed = other.Shape
            if fixed.isNull() or not fixed.Solids:
                continue
            if shape.BoundBox.intersect(fixed.BoundBox) and shape.common(fixed).Volume > 1e-6:
                raise ValueError('Overlap / تداخل · '+obj.Label+' ↔ '+other.Label)


@contextmanager
def session(mate, kind):
    base, _ = F.links(mate)
    frame, _ = F.reference(*base, F.axial(mate))
    with lab.trial(base[0].Shape, mate.Shape, frame, kind) as doc:
        yield doc


def preview(doc, mate, kind, limits, angle, travel):
    validate(mate, kind, limits, angle, travel)
    moving = lab.solve(doc, angle-mate.Twist, travel-mate.Gap)
    shift = moving.Placement.multiply(mate.Shape.Placement.inverse())
    shapes = [(mate, moving)]
    for child in branch(mate)[1:]:
        copy = Part.makeCompound([child.Shape]).childShapes()[0]
        copy.Placement = shift.multiply(copy.Placement)
        shapes.append((child, copy))
    return shapes


def commit(mate, kind, limits, angle, travel, poses, stationary):
    validate(mate, kind, limits, angle, travel)
    doc = mate.Document
    with M.transaction(doc, 'Drive joint'):
        if 'DriveType' not in mate.PropertiesList:
            mate.addProperty('App::PropertyString', 'DriveType', 'Motion')
            mate.addProperty('App::PropertyFloatList', 'DriveLimits', 'Motion')
        mate.DriveType = kind
        mate.DriveLimits = limits
        mate.Twist, mate.Gap = angle, travel
        doc.recompute()
        for obj, pose in poses:
            if 'Invalid' in obj.State or not obj.Shape.Placement.isSame(pose, 1e-5):
                raise ValueError('Solver mismatch • راجع وضع التجميع')
        check([(obj, obj.Shape) for obj, _ in poses], stationary)
