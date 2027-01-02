"""Free placement of a linked component, prior to mating."""
import FreeCAD as A, Part
import model as M
import face_mate

V=A.Vector

def ours(o):return isinstance(getattr(o,'Proxy',None),Motion)
def fixed(o):return bool(getattr(o,'AssemblyFixed',False))

def check(o):
    if not o or 'Invalid' in o.State or not hasattr(o,'Shape') or len(o.Shape.Solids)!=1:
        raise ValueError('Select one solid • اختار قطعة واحدة')
    if face_mate.ours(o):
        raise ValueError('Edit the mate to reposition this part • عدّل علاقة التركيب لتحريك القطعة')

def pin(o,on):
    check(o)
    with M.transaction(o.Document,'Fix component' if on else 'Float component',o):
        if 'AssemblyFixed' not in o.PropertiesList:
            o.addProperty('App::PropertyBool','AssemblyFixed','Assembly')
        o.AssemblyFixed=on

def values(o):
    return [*o.Translation,*o.RotationXYZ] if ours(o) else [0.]*6

def shift(center,params):
    x,y,z,rx,ry,rz=params
    return A.Placement(V(x,y,z),A.Rotation(rz,ry,rx),center)

def transform(o,params):
    src=o.MoveSource if ours(o) else o
    return shift(src.Shape.BoundBox.Center,params)

class Motion:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        src=o.MoveSource
        check(src)
        shape=Part.makeCompound([src.Shape]).childShapes()[0]
        shape.Placement=transform(o,values(o)).multiply(shape.Placement)
        o.Shape=shape
        o.Placement=shape.Placement

def parent(o):
    if face_mate.ours(o):return o.MateBase[0]
    return getattr(o,'FollowBase',None)

def root(o):
    while parent(o):o=parent(o)
    return o

def branch(o):
    nodes=[o]
    for base in nodes:
        for child in base.InList:
            if parent(child)==base and child not in nodes:nodes.append(child)
    return nodes

def redirect(src,dst):
    for child in list(src.InList):
        if getattr(child,'ArraySource',None)==src:
            child.ArraySource=dst
            continue
        if parent(child)!=src:continue
        if face_mate.ours(child):
            for key in ('MateBase','OtherBase','Rim','UFixed','VFixed'):
                ref=getattr(child,key,None)
                if ref and ref[0]==src:setattr(child,key,(dst,ref[1]))
        else:child.FollowBase=dst

class Follower:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        base=o.FollowBase
        src=o.MoveSource
        if 'Invalid' in base.State or fixed(src):raise ValueError('Check rigid link')
        shape=Part.makeCompound([src.Shape]).childShapes()[0]
        delta=base.Shape.Placement.multiply(o.Anchor.inverse())
        shape.Placement=delta.multiply(shape.Placement)
        o.Shape=shape
        o.Placement=shape.Placement

def can_link(base,src):
    if not base or not src or base.Document!=src.Document or base==src or base in src.InListRecursive:
        raise ValueError('Choose two independent parts • اختار قطعتين مستقلتين')
    validate(src)
    if any(getattr(x,'MoveSource',None)==base or
           (face_mate.ours(x) and x.MatePart[0]==base) for x in base.InList):
        raise ValueError('Choose the visible result • اختار نتيجة التركيب')

def link(base,src):
    can_link(base,src)
    d=src.Document
    with M.transaction(d,'Rigid link',src):
        return _follow(base,src)

def _follow(base,src):
    d=src.Document
    o=d.addObject('Part::FeaturePython','RigidLink')
    for kind,key in [('Link','MoveSource'),('Link','FollowBase'),('Placement','Anchor')]:
        o.addProperty('App::Property'+kind,key,'Assembly')
    o.Label='Rigid · '+src.Label
    o.MoveSource=src
    o.FollowBase=base
    o.Anchor=base.Shape.Placement
    o.Proxy=Follower()
    redirect(src,o)
    d.recompute()
    check(o)
    return o

def validate(o):
    check(o)
    if fixed(o):raise ValueError('Float this part first • حرّر القطعة الأول')
    if parent(o):raise ValueError("Move the root component")
    if any(getattr(x,'MoveSource',None)==o or
            (face_mate.ours(x) and o==x.MatePart[0]) or
            (hasattr(x,'TabEdge') and o in (x.TabEdge[0],x.SlotFace[0])) for x in o.InList):
        raise ValueError('Part used by a joint or mate • راجع علاقات القطعة قبل التحريك')

def apply(o,params):
    o=root(o)
    validate(o)
    d=o.Document
    with M.transaction(d,'Move component',o):
        return _place(o,params)

def _place(o,params):
    d=o.Document
    if not ours(o):
        src=o
        o=d.addObject('Part::FeaturePython','ComponentMove')
        o.addProperty('App::PropertyLink','MoveSource','Assembly')
        for k in ('Translation','RotationXYZ'):
            o.addProperty('App::PropertyVector',k,'Assembly')
        o.MoveSource=src
        o.Label='Move · '+src.Label
        o.Proxy=Motion()
        redirect(src,o)
    o.Translation=V(*params[:3])
    o.RotationXYZ=V(*params[3:])
    d.recompute()
    check(o)
    return o

def send(bodies,rigid=False):
    """Create component placements, retaining the source body and its history."""
    import body_ops
    if not bodies:raise ValueError('Select a body')
    d=bodies[0].Document
    available=body_ops.available(d)
    if len(set(b.Name for b in bodies))!=len(bodies):raise ValueError('Duplicate body')
    for b in bodies:
        if b.Document!=d or b.TypeId!=M.BODY or b not in available or not b.Tip:
            raise ValueError('Choose independent bodies')
        validate(b)
        validate(b.Tip)
    with M.transaction(d,'Send to Assembly'):
        result=[]
        for b in bodies:
            obj=_follow(result[0],b) if rigid and result else _place(b,[0.]*6)
            obj.Label=('Rigid · ' if parent(obj) else 'Component · ')+b.Label
            result.append(obj)
    return result

def seat_panel(obj,faces,flush=True):
    """One-shot placement of an XY rectangular blank across two parallel supports."""
    src=obj.MoveSource if ours(obj) else obj
    box=src.Shape.BoundBox
    lx,ly,t=box.XLength,box.YLength,box.ZLength
    if t>=min(lx,ly) or abs(src.Shape.Volume-lx*ly*t)>1e-5:
        raise ValueError('Use a rectangular XY blank • اختار لوح مستطيل أفقي')
    a,b=faces
    z=a.normalAt(0,0)
    if not all(isinstance(f.Surface,Part.Plane) for f in faces) or (z-b.normalAt(0,0)).Length>1e-8:
        raise ValueError('Choose parallel support faces pointing the same way • اختار وشين متوازيين في نفس الاتجاه')
    if abs(z.dot(b.CenterOfMass-a.CenterOfMass))>1e-7:
        raise ValueError('Faces must be coplanar • الوشين لازم يكونوا على مستوى واحد')
    edge=max((e for e in a.Edges if isinstance(e.Curve,Part.Line)),key=lambda e:e.Length,default=None)
    if not edge:raise ValueError('Select a face with a straight edge')
    x=edge.tangentAt(edge.FirstParameter)
    if x.z < -1e-9 or (abs(x.z)<1e-9 and (x.x if abs(x.x)>1e-9 else x.y)<0):x=-x
    y=z.cross(x)
    y.normalize()
    if abs(y.dot(b.CenterOfMass-a.CenterOfMass))<1e-6:
        raise ValueError('Select two separate supports • اختار دعامتين منفصلتين')
    vertices=[v.Point for f in faces for v in f.Vertexes]
    def span(axis):
        p=[v.dot(axis) for v in vertices]
        return min(p),max(p)
    left,right=span(x)
    low,high=span(y)
    if lx<right-left-1e-7 or ly<high-low-1e-7:
        raise ValueError('Blank too small to span supports • اللوح أصغر من المسافة المطلوبة')
    target=x*(right-lx/2 if flush else (left+right)/2)+y*((low+high)/2)+z*(a.CenterOfMass.dot(z)+t/2)
    yaw,pitch,roll=A.Rotation(x,y,z,'ZXY').getYawPitchRoll()
    return [*(target-box.Center),roll,pitch,yaw]
