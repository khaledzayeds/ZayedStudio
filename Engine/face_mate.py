"""A planar mate positions a linked instance while the two source solids remain editable."""
import FreeCAD as A, Part
import face_ops, model as M
V=A.Vector

def ours(o):return isinstance(getattr(o,'Proxy',None),Mate)

def reference(obj,name):
    face=obj.Shape.getElement(name)
    if not isinstance(face.Surface,Part.Plane):raise ValueError('Choose a planar face • اختار وجه مستوٍ')
    # A local frame follows a parent's twist as well as its changing face centre.
    placement=obj.Shape.Placement
    local=face.copy()
    local.Placement=placement.inverse().multiply(local.Placement)
    basis=face_ops.frame(local)
    # Give opposite normals the same U direction. In particular a bottom
    # face on a top face must not acquire an extra half-turn.
    u=basis.Rotation.multVec(V(1,0,0))
    if u[max(range(3),key=lambda i:abs(u[i]))]<0:
        basis.Rotation=basis.Rotation.multiply(A.Rotation(V(0,0,1),180))
    return placement.multiply(basis),local.normalAt(0,0)

def pose(base,part,values,normals=None):
    fixed,a=base
    mobile,b=part
    if fixed==mobile or fixed.Document!=mobile.Document:
        raise ValueError('Choose two different parts • اختار قطعتين مختلفتين')
    if any(len(o.Shape.Solids)!=1 or 'Invalid' in o.State for o in (fixed,mobile)):
        raise ValueError('Each part must be one solid • كل قطعة لازم تكون جسم واحد')
    dest,n=reference(fixed,a)
    src,m=reference(mobile,b)
    if normals and ((n-normals[0]).Length>1e-5 or (m-normals[1]).Length>1e-5):
        raise ValueError('A mating face changed • راجع وجوه التركيب')
    u,v,gap,angle=values
    if gap<0:raise ValueError('Negative gap')
    turn=A.Rotation(V(0,0,1),angle).multiply(A.Rotation(V(1,0,0),180))
    shift=dest.multiply(A.Placement(V(u,v,gap),turn)).multiply(src.inverse())
    result=mobile.Shape.copy()
    result.Placement=shift.multiply(result.Placement)
    if result.BoundBox.intersect(fixed.Shape.BoundBox):
        if result.common(fixed.Shape).Volume>1e-6:
            raise ValueError('Parts overlap • القطعتين متداخلتين')
    return result

def links(o):
    return [(ref[0],ref[1][0]) for ref in (o.MateBase,o.MatePart)]

keys=('ShiftU','ShiftV','Gap','Twist')
def params(o):return [getattr(o,k) for k in keys]

class Mate:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        shape=pose(*links(o),params(o),(o.FixedNormal,o.MovingNormal))
        o.Shape=shape
        o.Placement=shape.Placement

def apply(base,part,values,edit=None):
    fixed,a=base
    mobile,b=part
    doc=fixed.Document
    if edit:
        if [x[0] for x in links(edit)]!=[fixed,mobile]:raise ValueError('Check mate sources')
    elif ours(mobile) or any(ours(x) and (x.MatePart[0]==mobile or x.MateBase[0]==mobile or x.MatePart[0]==fixed) for x in doc.Objects):
        raise ValueError('Use the mounted part as the fixed reference • اختار القطعة المركبة كمرجع ثابت')
    pose(base,part,values)
    with M.transaction(doc,'Face mate'):
        o=edit
        if not o:
            o=doc.addObject('Part::FeaturePython','FaceMate')
            o.Label='Mate · '+mobile.Label
            for key in ('MateBase','MatePart'):o.addProperty('App::PropertyLinkSub',key,'Mate')
            for key in ('FixedNormal','MovingNormal'):o.addProperty('App::PropertyVector',key,'Mate')
            for key in keys:o.addProperty('App::PropertyFloat',key,'Mate')
            o.Proxy=Mate()
        o.MateBase=(fixed,[a]);o.MatePart=(mobile,[b])
        o.FixedNormal=reference(fixed,a)[1]
        o.MovingNormal=reference(mobile,b)[1]
        for k,x in zip(keys,values):setattr(o,k,x)
        doc.recompute()
        if 'Invalid' in o.State or o.Shape.isNull():raise ValueError(o.getStatusString())
    return o
