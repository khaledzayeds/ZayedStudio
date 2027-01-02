"""Placement rules in local reference frames. Angles are in degrees."""
import FreeCAD as A, Part
V=A.Vector
LABELS={
    'Planar':'Mate faces/تركيب وجهين',
    'Coincident':'Coincident mate/تطابق الوجهين',
    'Parallel':'Parallel mate/توازي الوجهين',
    'Distance':'Distance mate/مسافة بين وجهين',
    'Perpendicular':'Perpendicular mate/تعامد الوجهين',
    'Angle':'Angle mate/ميل بين وجهين',
    'Width':'Width mate/توسيط داخل عرض',
    'Symmetric':'Symmetric mate/تناظر المستويين الأوسطين',
    'Tangent':'Tangent mate/تماس أسطوانة بمستوى',
    'Point':'Point mate/تطابق نقطتين',
    'Edge':'Edge mate/تطابق حافتين مستقيمتين',
}
CENTER=('Width','Symmetric')
TILT=('Angle','Perpendicular')
LINES=('Point','Edge')

def options(o):
    return (getattr(o,'RelationKind','Planar'),getattr(o,'Inclination',0.),
            tuple(ref[1][0] if (ref:=getattr(o,k,None)) else '' for k in ('OtherBase','OtherPart')))

def element_frame(obj,key,kind):
    shape=obj.Shape
    ref=shape.getElement(key)
    inv=shape.Placement.inverse()
    if kind=='Point':
        if ref.ShapeType!='Vertex':raise ValueError('Select a vertex')
        return shape.Placement.multiply(A.Placement(inv.multVec(ref.Point),A.Rotation())),V()
    if ref.ShapeType!='Edge' or not isinstance(ref.Curve,Part.Line):
        raise ValueError('Select a straight edge')
    normal=inv.Rotation.multVec(ref.tangentAt(ref.FirstParameter))
    return shape.Placement.multiply(A.Placement(inv.multVec(ref.CenterOfMass),A.Rotation(V(0,0,1),normal))),normal

def span(obj,first,last):
    if not last:raise ValueError('Select the second boundary • اختر الحد الآخر')
    a,b=[obj.Shape.getElement(k) for k in (first,last)]
    if not all(isinstance(f.Surface,Part.Plane) for f in (a,b)) or abs(a.normalAt(0,0).dot(b.normalAt(0,0)))<1-1e-8:
        raise ValueError('Use parallel boundaries • اختر وجهين متوازيين')
    distance=(b.CenterOfMass-a.CenterOfMass).dot(a.normalAt(0,0))
    if abs(distance)<1e-6:raise ValueError('Choose distinct planes • اختر مستويين مختلفين')
    return distance

def transform(kind,base,part,dest,src,values,flip,tilt,other):
    if kind not in LABELS:raise ValueError('Unknown mate type')
    u,v,gap,twist=values
    if kind=='Coincident' or kind in CENTER+LINES+('Tangent',):
        if gap:raise ValueError('This relation requires zero gap')
    if kind in LINES and (u or v):raise ValueError('Coincident references need zero offsets')
    turn=A.Rotation(V(0,0,1),twist)
    if kind=='Tangent':
        # Align the cylinder axis with local Y. Reject internal cylindrical walls.
        face=part[0].Shape.getElement(part[1])
        a,_,b,_=face.ParameterRange
        if face.normalAt(a,b).dot(face.valueAt(a,b)-src.Base)<=0:
            raise ValueError('Select an external cylinder • اختر سطحًا أسطوانيًا خارجيًا')
        turn=turn.multiply(A.Rotation(V(1,0,0),90 if flip else -90))
        gap=face.Surface.Radius
    elif kind=='Point':
        return A.Placement(dest.Base-src.Base,A.Rotation())
    else:
        if kind in TILT:
            if kind=='Perpendicular':tilt=90
            if not 0<tilt<180:raise ValueError('Use an inclination between 0 and 180°')
            turn=turn.multiply(A.Rotation(V(1,0,0),tilt))
        if not flip:turn=turn.multiply(A.Rotation(V(1,0,0),180))
        if kind in CENTER:
            fixed,moving=[span(*link,key) for link,key in zip((base,part),other)]
            if kind=='Width' and abs(moving)>abs(fixed)+1e-6:
                raise ValueError('Part wider than opening • القطعة أعرض من الفتحة')
            gap=(fixed-(moving if flip else -moving))/2
        if kind in TILT:
            # Seat the lowest support point on the base plane plus clearance.
            s=Part.makeCompound([part[0].Shape]).childShapes()[0]
            s.Placement=A.Placement(V(),turn).multiply(src.inverse()).multiply(s.Placement)
            gap-=s.optimalBoundingBox(False).ZMin
    return dest.multiply(A.Placement(V(u,v,gap),turn)).multiply(src.inverse())
