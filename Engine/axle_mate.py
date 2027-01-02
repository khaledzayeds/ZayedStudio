"""Axle-in-hole mates held by FreeCAD's Assembly joints.

Sources stay untouched. A hidden Assembly keeps one App::Link per part and the
joints between them. Each moved part is shown by a linked view feature.
"""
import FreeCAD as A, Part
V=A.Vector
ASM='StudioAssembly'
TOL=1e-4

def engine():
    import sys
    from pathlib import Path
    folder=str(Path(A.getHomePath())/'Mod'/'Assembly')
    if folder not in sys.path:sys.path.append(folder)
    import JointObject, UtilsAssembly
    return JointObject, UtilsAssembly

def ours(o):return isinstance(getattr(o,'Proxy',None),Mounted)
def views(d):return [o for o in d.Objects if ours(o)]
def joints(d):return [o for o in d.Objects if hasattr(o,'ZayedAxle')]
def circles(obj):
    """Full circular edges: (name, radius, centre)."""
    found=[]
    for i,e in enumerate(obj.Shape.Edges,1):
        if isinstance(getattr(e,'Curve',None),Part.Circle) and e.isClosed():
            found.append(('Edge%d'%i,e.Curve.Radius,e.Curve.Location))
    return found

class Mounted:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        shape=o.Source.Shape.copy()
        shape.Placement=o.Component.Placement.multiply(o.Source.Placement.inverse()).multiply(shape.Placement)
        o.Shape=shape
        o.Placement=shape.Placement

def source_of(o):return o.Source if ours(o) else o

def component(d,asm,source):
    for o in asm.Group:
        if o.TypeId=='App::Link' and o.LinkedObject==source:return o
    link=asm.newObject('App::Link','Component')
    link.LinkedObject=source
    link.Placement=source.Placement
    return link

def view_of(d,link):return next((v for v in views(d) if v.Component==link),None)
def ground_of(d,link):return next((o for o in d.Objects if getattr(o,'ObjectToGround',None)==link),None)

def check_edge(link,name,radius):
    edge=link.LinkedObject.Shape.getElement(name)
    if not isinstance(getattr(edge,'Curve',None),Part.Circle) or not edge.isClosed() or abs(edge.Curve.Radius-radius)>TOL:
        raise ValueError('A mated hole changed • الفتحة المربوطة اتغيرت')

def frames(joint):
    a,b=joint.Reference1[0],joint.Reference2[0]
    return a.Placement.multiply(joint.Placement1),b.Placement.multiply(joint.Placement2)

def satisfied(joint):
    one,two=frames(joint)
    delta=one.inverse().multiply(two)
    axis=delta.Rotation.multVec(V(0,0,1))
    # The gap is part of the second joint frame, so solved frames coincide.
    return delta.Base.Length<TOL and abs(axis.z-joint.Sense)<1e-6

def side(joint,n):
    """+1 or -1: the outward face of hole n against its joint Z axis."""
    ref=joint.Reference1 if n==1 else joint.Reference2
    source=ref[0].LinkedObject
    edge=source.Shape.getElement(ref[1][0])
    flat=[f for f in source.Shape.Faces if isinstance(f.Surface,Part.Plane) and any(e.isSame(edge) for e in f.Edges)]
    if not flat:raise ValueError('Pick a hole on a flat face • اختار فتحة على وش مستوٍ')
    normal=source.Placement.Rotation.inverted().multVec(flat[0].normalAt(0,0))
    plc=joint.Placement1 if n==1 else joint.Placement2
    return 1 if normal.dot(plc.Rotation.multVec(V(0,0,1)))>0 else -1

def sync(d):
    """Re-read hole positions, solve, and refuse anything the solver left broken."""
    asm=d.getObject(ASM)
    if not asm or not joints(d):return
    for j in joints(d):
        if not j.Reference1 or not j.Reference2:raise ValueError('A mated part is missing • قطعة مربوطة مش موجودة')
        for ref,radius in ((j.Reference1,j.FixedRadius),(j.Reference2,j.MovingRadius)):
            check_edge(ref[0],ref[1][0],radius)
        j.Proxy.updateJCSPlacements(j)
    # A part on a single pin is free to spin. Slide it with its hole first so
    # the solver keeps the angle the user chose.
    held=[]
    for j in joints(d):
        link=j.Reference2[0]
        if sum(k.Reference2[0]==link for k in joints(d))==1:
            one,two=frames(j)
            # The assembly may already have turned it during recompute.
            view=view_of(d,link)
            link.Placement=A.Placement(link.Placement.Base,view.Pose.Rotation)
            one,two=frames(j)
            link.Placement=A.Placement(link.Placement.Base+one.Base-two.Base,view.Pose.Rotation)
            held.append((link,link.Placement))
    code=asm.solve()
    # The solver may still turn a free part; a slid pose already meets the pin.
    for link,pose in held:link.Placement=pose
    # Solver placement changes do not always mark the dependent view.
    for v in views(d):
        v.Pose=v.Component.Placement
        v.touch()
    d.recompute()
    # The solver can return 0 while leaving a joint open, so measure every one.
    broken=[j.Label for j in joints(d) if not satisfied(j)]
    if code or broken:raise ValueError('Conflicting mates • تعارض في التركيب '+', '.join(broken))

def place(joint,twist):
    """Face the two hole faces towards each other and give the solver that pose."""
    link=joint.Reference2[0]
    first,second=side(joint,1),side(joint,2)
    joint.Sense=-first*second*(-1 if joint.Flip else 1)
    joint.Offset2=A.Placement(V(0,0,-joint.Gap*first*joint.Sense),A.Rotation())
    joint.Proxy.updateJCSPlacements(joint)
    one,_=frames(joint)
    turn=A.Rotation(V(0,0,1),twist).multiply(A.Rotation(V(1,0,0),0 if joint.Sense>0 else 180))
    link.Placement=one.multiply(A.Placement(V(),turn)).multiply(joint.Placement2.inverse())

def apply(fixed,fixed_edge,part,part_edge,gap=0.,flip=False,twist=0.,edit=None):
    import model as M, face_mate
    JointObject,_=engine()
    d=fixed.Document
    base,moving=source_of(fixed),source_of(part)
    if base==moving:raise ValueError('Choose two different parts • اختار قطعتين مختلفتين')
    if any(face_mate.ours(o) and moving in (o.MateBase[0],o.MatePart[0]) for o in d.Objects):
        raise ValueError('Part already has a face mate • القطعة مركبة بوجهين')
    if gap<0:raise ValueError('Negative gap')
    radii={}
    for key,obj,name in (('fixed',base,fixed_edge),('moving',moving,part_edge)):
        found={n:r for n,r,c in circles(obj)}
        if name not in found:raise ValueError('Pick a circular edge • اختار حافة دائرية')
        radii[key]=found[name]
    with M.transaction(d,'Axle mate'):
        asm=d.getObject(ASM)
        if not asm:
            asm=d.addObject('Assembly::AssemblyObject',ASM)
            asm.newObject('Assembly::JointGroup','StudioJoints')
        group=next(o for o in asm.Group if o.TypeId=='Assembly::JointGroup')
        a,b=component(d,asm,base),component(d,asm,moving)
        if ground_of(d,b):raise ValueError('That part is the fixed reference • القطعة دي هي المرجع الثابت')
        if not view_of(d,a) and not ground_of(d,a):
            JointObject.GroundedJoint(group.newObject('App::FeaturePython','Ground'),a)
        view=view_of(d,b)
        if not view:
            view=d.addObject('Part::FeaturePython','AxleMate')
            view.Label='Axle · '+moving.Label
            view.addProperty('App::PropertyLinkGlobal','Source','Mate')
            view.addProperty('App::PropertyLinkGlobal','Component','Mate')
            view.addProperty('App::PropertyPlacement','Pose','Mate')
            view.Source=moving;view.Component=b
            view.Proxy=Mounted()
        j=edit
        if not j:
            j=group.newObject('App::FeaturePython','AxleJoint')
            JointObject.Joint(j,JointObject.JointTypes.index('Revolute'))
            for kind,name in (('Bool','ZayedAxle'),('Bool','Flip'),('Float','Gap'),('Integer','Sense'),('Float','FixedRadius'),('Float','MovingRadius')):
                j.addProperty('App::Property'+kind,name,'Mate')
            j.ZayedAxle=True
            j.Label='Axle '+str(len(joints(d)))+' · '+moving.Label
        j.Gap=gap;j.Flip=flip
        j.FixedRadius=radii['fixed'];j.MovingRadius=radii['moving']
        j.Reference1=(a,[fixed_edge,fixed_edge])
        j.Reference2=(b,[part_edge,part_edge])
        j.Proxy.updateJCSPlacements(j)
        place(j,twist)
        view.Pose=b.Placement
        view.touch()
        sync(d)
        if not satisfied(j) or view.Shape.isNull():raise ValueError('Could not solve • تعذر التركيب')
        for other in (base,):
            if view.Source!=other and view.Shape.BoundBox.intersect(other.Shape.BoundBox):
                shown=view_of(d,a)
                solid=(shown or other).Shape
                if view.Shape.common(solid).Volume>1e-6:raise ValueError('Parts overlap • القطعتين متداخلتين')
    return view

def mates_of(view):
    return [j for j in joints(view.Document) if j.Reference2 and j.Reference2[0]==view.Component]

def remove(view):
    import model as M
    d=view.Document
    link=view.Component
    if any(j.Reference1[0]==link for j in joints(d)):
        raise ValueError('Remove the mates built on this part first • امسح التركيبات المبنية على القطعة دي الأول')
    with M.transaction(d,'Remove axle mate'):
        fixed={j.Reference1[0] for j in mates_of(view)}
        for j in mates_of(view):d.removeObject(j.Name)
        d.removeObject(view.Name)
        d.removeObject(link.Name)
        for a in fixed:
            used=view_of(d,a) or any(a in (j.Reference1[0],j.Reference2[0]) for j in joints(d))
            if not used:
                ground=ground_of(d,a)
                if ground:d.removeObject(ground.Name)
                d.removeObject(a.Name)
        if not joints(d):
            asm=d.getObject(ASM)
            for o in list(asm.Group):
                for child in list(getattr(o,'Group',[])):d.removeObject(child.Name)
                d.removeObject(o.Name)
            d.removeObject(asm.Name)
