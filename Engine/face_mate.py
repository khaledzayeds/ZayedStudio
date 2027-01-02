"""Planar and concentric mates position linked instances of editable solids."""
import FreeCAD as A, Part
import mate_rules as R
import face_ops, model as M
V=A.Vector

def ours(o):return isinstance(getattr(o,'Proxy',None),Mate)

def axial(o):return getattr(o,'Concentric',False)

def cylinder_frame(face):
    surface=face.Surface
    if not isinstance(surface,Part.Cylinder):
        raise ValueError('Choose a cylindrical face • اختار وش أسطواني')
    axis=surface.Axis
    if axis[max(range(3),key=lambda i:abs(axis[i]))]<0:axis=-axis
    u,_,a,b=face.ParameterRange
    p=face.valueAt(u,(a+b)/2)
    centre=surface.Center+axis*(p-surface.Center).dot(axis)
    ref=V(0,0,1) if abs(axis.z)<.95 else V(0,1,0)
    x=ref.cross(axis)
    x.normalize()
    return A.Placement(centre,A.Rotation(x,axis.cross(x),axis,'ZXY')),axis

def reference(obj,name,concentric=False,kind="Planar"):
    if kind in R.LINES:return R.element_frame(obj,name,kind)
    face=obj.Shape.getElement(name)
    # A local frame follows a parent's twist as well as its changing face centre.
    placement=obj.Shape.Placement
    local=face.copy()
    local.Placement=placement.inverse().multiply(local.Placement)
    if concentric:
        basis,axis=cylinder_frame(local)
        return placement.multiply(basis),axis
    if not isinstance(face.Surface,Part.Plane):raise ValueError('Choose a planar face • اختار وجه مستوٍ')
    basis=face_ops.frame(local)
    # Give opposite normals the same U direction. In particular a bottom
    # face on a top face must not acquire an extra half-turn.
    u=basis.Rotation.multVec(V(1,0,0))
    if u[max(range(3),key=lambda i:abs(u[i]))]<0:
        basis.Rotation=basis.Rotation.multiply(A.Rotation(V(0,0,1),180))
    return placement.multiply(basis),local.normalAt(0,0)

def guides(o):
    return [tuple(ref[1][0] if (ref:=getattr(o,axis+role,None)) else ''
                  for role in ('Fixed','Moving')) for axis in 'UV']

def guided_offsets(fixed,mobile,dest,src,turn,values,pairs):
    # Each offset measures moving plane minus fixed plane in the primary frame.
    origin=dest.multiply(A.Placement(V(),turn)).multiply(src.inverse())
    offsets=list(values[:2])
    for i,(first,second) in enumerate(pairs):
        if not first and not second:continue
        name='UV'[i]
        if not first or not second:
            raise ValueError(name+' • Pick both side faces / اختار الوجهين الجانبيين')
        axis=dest.Rotation.multVec(V(1-i,i,0))
        f=fixed.Shape.getElement(first)
        g=mobile.Shape.getElement(second)
        if (not all(isinstance(face.Surface,Part.Plane) for face in (f,g))
                or abs(axis.dot(f.normalAt(0,0)))<1-1e-8
                or abs(axis.dot(origin.Rotation.multVec(g.normalAt(0,0))))<1-1e-8):
            raise ValueError(name+' • Choose faces normal to this axis / اختار وجهين عموديين على المحور')
        offsets[i]+=(f.CenterOfMass-origin.multVec(g.CenterOfMass)).dot(axis)
    return offsets

def pose(base,part,values,normals=None,concentric=False,flip=False,pairs=None,kind="Planar",tilt=0.,other=("","")):
    fixed,a=base
    mobile,b=part
    if getattr(mobile,'FollowBase',None):raise ValueError('Release the rigid link first • حرّر الربط الثابت أولًا')
    if getattr(mobile,'AssemblyFixed',False):
        raise ValueError('Float the moving part first • حرّر القطعة المتحركة الأول')
    if fixed==mobile or fixed.Document!=mobile.Document:
        raise ValueError('Choose two different parts • اختار قطعتين مختلفتين')
    if any(len(o.Shape.Solids)!=1 or 'Invalid' in o.State for o in (fixed,mobile)):
        raise ValueError('Each part must be one solid • كل قطعة لازم تكون جسم واحد')
    if concentric and kind!='Planar':raise ValueError('Invalid axis relation')
    dest,n=reference(fixed,a,concentric,kind)
    src,m=reference(mobile,b,concentric or kind=='Tangent',kind)
    if normals and ((n-normals[0]).Length>1e-5 or (m-normals[1]).Length>1e-5):
        raise ValueError('A mating face changed • راجع وجوه التركيب')
    u,v,gap,angle=values
    if concentric and (u or v):raise ValueError('Axial placement cannot shift sideways')
    if not concentric and gap<0:raise ValueError('Negative gap')
    turn=A.Rotation(V(0,0,1),angle)
    if (not concentric)!=bool(flip):turn=turn.multiply(A.Rotation(V(1,0,0),180))
    if pairs and any(any(pair) for pair in pairs):
        if kind!='Planar' or concentric:raise ValueError('Side guides require a planar mate')
        u,v=guided_offsets(fixed,mobile,dest,src,turn,values,pairs)
    if kind=='Planar':
        shift=dest.multiply(A.Placement(V(u,v,gap),turn)).multiply(src.inverse())
    else:shift=R.transform(kind,base,part,dest,src,values,flip,tilt,other)
    # The document's Shape is immutable. Extract a separate location handle
    # sharing its topology, without deep-copying geometry during recompute.
    result=Part.makeCompound([mobile.Shape]).childShapes()[0]
    result.Placement=shift.multiply(result.Placement)
    if kind=='Tangent' and fixed.Shape.getElement(a).distToShape(result.getElement(b))[0]>1e-6:
        raise ValueError('Cylinder misses the selected face • الأسطوانة خارج حدود الوجه')
    if result.BoundBox.intersect(fixed.Shape.BoundBox):
        if result.common(fixed.Shape).Volume>1e-6:
            raise ValueError('Parts overlap • القطعتين متداخلتين')
    return result

def capture(base,part):
    """Recover a planar mate from two facing surfaces in their assembled pose."""
    import math
    fixed,a=base
    mobile,b=part
    dest,_=reference(fixed,a)
    src,_=reference(mobile,b)
    relative=dest.inverse().multiply(src)
    if (relative.Rotation.multVec(V(0,0,1))+V(0,0,1)).Length>1e-8:
        raise ValueError('Select opposing faces • اختار وجهين متقابلين')
    u,v,gap=relative.Base
    if gap < -1e-7:raise ValueError('Faces cross • راجع اتجاه الوجهين')
    x=relative.Rotation.multVec(V(1,0,0))
    angle=math.degrees(math.atan2(x.y,x.x))
    values=[u,v,max(0,gap),angle]
    pairs=[('',''),('','')]
    # Prefer a unique flush outside boundary. Symmetric faces stay centered.
    for i in range(2):
        axis=dest.Rotation.multVec(V(1-i,i,0))
        options=[]
        for sign in (-1,1):
            keys=[]
            for obj in (fixed,mobile):
                end=max(p.Point.dot(axis)*sign for p in obj.Shape.Vertexes)
                matches=[('Face'+str(j),f.CenterOfMass.dot(axis)) for j,f in enumerate(obj.Shape.Faces,1)
                         if isinstance(f.Surface,Part.Plane) and sign*f.normalAt(0,0).dot(axis)>1-1e-9
                         and abs(sign*f.CenterOfMass.dot(axis)-end)<1e-7]
                if len(matches)==1:keys.append(matches[0])
            if len(keys)==2 and abs(keys[0][1]-keys[1][1])<1e-7:
                options.append(tuple(k for k,_ in keys))
        if len(options)==1:
            pairs[i]=options[0]
            values[i]=0.
    result=pose(base,part,values,pairs=pairs)
    change=result.Placement.multiply(mobile.Shape.Placement.inverse())
    if change.Base.Length>1e-6 or not change.Rotation.isSame(A.Rotation(),1e-7):
        raise ValueError('Check side references • راجع المراجع الجانبية')
    return values,pairs

def links(o):
    return [(ref[0],ref[1][0]) for ref in (o.MateBase,o.MatePart)]

keys=('ShiftU','ShiftV','Gap','Twist')
def params(o):return [getattr(o,k) for k in keys]

class Mate:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        shape=pose(*links(o),params(o),(o.FixedNormal,o.MovingNormal),axial(o),getattr(o,'ReverseAxis',False),guides(o),*R.options(o))
        o.Shape=shape
        o.Placement=shape.Placement

def apply(base,part,values,edit=None,concentric=False,flip=False,pairs=None,kind="Planar",tilt=0.,other=("","")):
    fixed,a=base
    mobile,b=part
    doc=fixed.Document
    if edit:
        if getattr(edit,'DriveType',''):
            from joint_drive import validate
            validate(edit,edit.DriveType,edit.DriveLimits,values[3],values[2])
        if axial(edit)!=concentric:raise ValueError('Check mate type')
        if [x[0] for x in links(edit)]!=[fixed,mobile]:raise ValueError('Check mate sources')
    elif ours(mobile) or any(ours(x) and (x.MatePart[0]==mobile or x.MateBase[0]==mobile or x.MatePart[0]==fixed) for x in doc.Objects):
        raise ValueError('Use the mounted part as the fixed reference • اختار القطعة المركبة كمرجع ثابت')
    if edit and getattr(edit,'DriveType','') and kind!='Planar':raise ValueError('Cannot change a driven mate')
    if kind not in R.CENTER:other=('','')
    if len(other)!=2:raise ValueError('Expected two boundaries')
    if pairs is None:pairs=guides(edit)
    if len(pairs)!=2:raise ValueError('Expected U and V references')
    pose(base,part,values,concentric=concentric,flip=flip,pairs=pairs,kind=kind,tilt=tilt,other=other)
    with M.transaction(doc,'Concentric mate' if concentric else 'Face mate'):
        o=edit
        if not o:
            o=doc.addObject('Part::FeaturePython','AxisMate' if concentric else 'FaceMate')
            o.Label='Mate · '+mobile.Label
            for key in ('MateBase','MatePart'):o.addProperty('App::PropertyLinkSub',key,'Mate')
            for key in ('FixedNormal','MovingNormal'):o.addProperty('App::PropertyVector',key,'Mate')
            for key in keys:o.addProperty('App::PropertyFloat',key,'Mate')
            o.Proxy=Mate()
            if concentric:
                o.Label='Concentric · '+mobile.Label
                o.addProperty('App::PropertyBool','Concentric','Mate')
                o.addProperty('App::PropertyBool','ReverseAxis','Mate')
                o.Concentric=True
        if not hasattr(o,'ReverseAxis'):o.addProperty('App::PropertyBool','ReverseAxis','Mate')
        o.ReverseAxis=flip
        if not concentric:
            if not hasattr(o,'RelationKind'):
                o.addProperty('App::PropertyString','RelationKind','Mate')
                o.addProperty('App::PropertyFloat','Inclination','Mate')
                for k in ('OtherBase','OtherPart'):o.addProperty('App::PropertyLinkSub',k,'Mate')
            o.RelationKind=kind
            o.Inclination=tilt
            if kind!='Planar':o.Label=kind+' · '+mobile.Label
            for k,obj,key in zip(('OtherBase','OtherPart'),(fixed,mobile),other):
                setattr(o,k,(obj,[key]) if key else None)
            for axis,pair in zip('UV',pairs):
                for role,obj,key in zip(('Fixed','Moving'),(fixed,mobile),pair):
                    prop=axis+role
                    if not hasattr(o,prop):o.addProperty('App::PropertyLinkSub',prop,'Mate')
                    setattr(o,prop,(obj,[key]) if key else None)
        o.MateBase=(fixed,[a]);o.MatePart=(mobile,[b])
        o.FixedNormal=reference(fixed,a,concentric,kind)[1]
        o.MovingNormal=reference(mobile,b,concentric or kind=='Tangent',kind)[1]
        for k,x in zip(keys,values):setattr(o,k,x)
        doc.recompute()
        if 'Invalid' in o.State or o.Shape.isNull():raise ValueError(o.getStatusString())
    return o
