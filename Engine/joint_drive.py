"""Drive a tree of linked mates in a single native solver session."""
from contextlib import contextmanager
from math import isfinite, ceil
import face_mate as F
import joint_lab as lab
import model as M


def settings(mate):
    if getattr(mate,'RelationKind','Planar')!='Planar':raise ValueError('Use a planar or concentric mate for motion')
    if hasattr(mate,'SideLimit'):
        raise ValueError('Rigid slot mate · motion unavailable / تركيب ثابت بدون حركة')
    if getattr(mate, 'DriveType', ''):
        return mate.DriveType, list(mate.DriveLimits)
    return ('Cylindrical' if F.axial(mate) else 'Slider',
            [min(-180, mate.Twist), max(180, mate.Twist),
             min(-50, mate.Gap) if F.axial(mate) else 0, max(100, mate.Gap)])


def validate(mate, kind, limits, angle, travel):
    if getattr(mate,'RelationKind','Planar')!='Planar':raise ValueError('Static relation')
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
    import component_motion as motion
    return motion.branch(mate)

def driven(o):
    return F.ours(o) and not hasattr(o,'SideLimit') and getattr(o,'RelationKind','Planar')=='Planar'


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
        nodes = {mate: (doc.Follower, doc.Motion)}
        import component_motion as motion
        for child in branch(mate)[1:]:
            if not driven(child):
                nodes[child]=nodes[motion.parent(child)][0],None
                continue
            parent, _ = F.links(child)
            frame, _ = F.reference(*parent, F.axial(child))
            part = doc.Assembly.newObject('Part::Feature', 'Follower')
            part.Shape = child.Shape
            link = lab.connect(doc.Joints, nodes[parent[0]][0], part, frame, settings(child)[0])
            nodes[child] = part, link
        doc.recompute()
        yield doc, nodes


def preview(session, mate, kind, limits, angle, travel, extra=None, fraction=1):
    validate(mate, kind, limits, angle, travel)
    doc, nodes = session
    commands = {mate:(angle,travel)}
    if extra:
        child, twist, gap = extra
        if child == mate or child not in nodes:
            raise ValueError('Invalid dependent joint')
        validate(child, *settings(child), twist, gap)
        commands[child] = twist, gap
    for obj, (_, link) in nodes.items():
        if link is None:continue
        twist, gap = commands.get(obj, (obj.Twist, obj.Gap))
        lab.seed(link, fraction*(twist-obj.Twist), fraction*(gap-obj.Gap))
    lab.resolve(doc)
    import component_motion as motion
    result={}
    for obj,(part,link) in nodes.items():
        if link is not None:
            result[obj]=part.Shape
        else:
            leader=motion.parent(obj)
            shift=result[leader].Placement.multiply(leader.Shape.Placement.inverse())
            import Part
            shape=Part.makeCompound([obj.Shape]).childShapes()[0]
            shape.Placement=shift.multiply(shape.Placement)
            result[obj]=shape
    return list(result.items())


def check_position(shapes, stationary, extra):
    check(shapes, stationary)
    if extra:
        moving = set(branch(extra[0]))
        for obj, shape in shapes:
            if obj not in moving:
                continue
            for other, fixed in shapes:
                if other not in moving and shape.BoundBox.intersect(fixed.BoundBox) and shape.common(fixed).Volume > 1e-6:
                    raise ValueError('Overlap / تداخل · '+obj.Label+' ↔ '+other.Label)


def check_path(session, args, stationary, extra=None):
    mate, _, _, angle, travel = args
    commands = [(mate, angle, travel)] + ([extra] if extra else [])
    steps = ceil(max(max(abs(a-o.Twist)/3, abs(t-o.Gap)) for o,a,t in commands))
    if steps > 360:
        raise ValueError('Use a smaller move • حرّك على خطوات أصغر')
    try:
        for i in range(1, steps):
            shapes = preview(session, *args, extra, i/steps)
            try:
                check_position(shapes, stationary, extra)
            except ValueError as exc:
                raise ValueError(f'{i/steps:.0%} · {exc}') from exc
    finally:
        preview(session, *args, extra)


def commit(mate, kind, limits, angle, travel, poses, stationary, extra=None):
    validate(mate, kind, limits, angle, travel)
    doc = mate.Document
    with M.transaction(doc, 'Drive joint'):
        if 'DriveType' not in mate.PropertiesList:
            mate.addProperty('App::PropertyString', 'DriveType', 'Motion')
            mate.addProperty('App::PropertyFloatList', 'DriveLimits', 'Motion')
        mate.DriveType = kind
        mate.DriveLimits = limits
        mate.Twist, mate.Gap = angle, travel
        if extra:
            child, twist, gap = extra
            validate(child, *settings(child), twist, gap)
            child.Twist, child.Gap = twist, gap
        doc.recompute()
        for obj, pose in poses:
            if 'Invalid' in obj.State or not obj.Shape.Placement.isSame(pose, 1e-5):
                raise ValueError('Solver mismatch • راجع وضع التجميع')
        check_position([(obj, obj.Shape) for obj, _ in poses], stationary, extra)
