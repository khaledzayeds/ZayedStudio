"""Planar support selection, non-destructive preview and linked cuts on standalone solids."""
import FreeCAD as App, Part
import model as M
V=App.Vector
def linked(o):
    return isinstance(getattr(o,'Proxy',None),Linked)
def nearest(o,point):
    vertex=Part.Vertex(V(*point))
    dist,index,face=min((face.distToShape(vertex)[0],i,face) for i,face in enumerate(o.Shape.Faces,1))
    if dist>.002 or not isinstance(face.Surface,Part.Plane):
        raise ValueError('Select a planar face • اختار سطح مستوٍ')
    return 'Face'+str(index)
def frame(face):
    n=face.normalAt(0,0)
    ref=V(0,0,1) if abs(n.z)<.95 else V(0,1,0)
    x=ref.cross(n);x.normalize()
    y=n.cross(x)
    return App.Placement(face.CenterOfMass,App.Rotation(x,y,n,'ZXY'))
def base(s):
    b=M.owner(s)
    if b:
        seq=M.features(b)
        if any(getattr(f,'Profile',None) and f.Profile[0]==s for f in seq) or (seq and b.Group.index(s)<b.Group.index(seq[-1])):
            raise ValueError('Create a new sketch on a face • ارسم اسكتش جديد على وجه الجسم')
        return seq[-1] if seq else None
    if s.AttachmentSupport:return s.AttachmentSupport[0][0]
    return None
def shape(s,target,cut,length,reverse=False,through=False):
    if length<=0 or len(s.Shape.Wires)!=1 or not s.Shape.Wires[0].isClosed():
        raise ValueError('One closed profile required • ارسم محيط واحد مغلق')
    if cut and target is None:raise ValueError('Extrude first • ابدأ بالبثق')
    if through:length=target.Shape.BoundBox.DiagonalLength*2+1
    direction=s.Placement.Rotation.multVec(V(0,0,(-1 if cut!=reverse else 1)*length))
    tool=Part.Face(s.Shape.Wires[0]).extrude(direction)
    if target is None:result=tool
    else:
        old=target.Shape
        result=old.cut(tool) if cut else old.fuse(tool)
        if abs(old.Volume-result.Volume)<1e-6:raise ValueError('No change • راجع الاتجاه ومكان الرسم')
    if result.isNull() or not result.isValid() or len(result.Solids)!=1:
        raise ValueError('Expected one solid • النتيجة لازم تكون جسم واحد')
    return result
class Linked:
    def execute(self,o):
        o.Shape=shape(o.Section,o.Target,o.Subtract,o.Depth.Value,o.ReverseDir,o.AllDepth)
    def dumps(self):return None
    def loads(self,state):pass
def validate(d):
    for f in d.Objects:
        if linked(f) and ('Invalid' in f.State or f.Shape.isNull() or not f.Shape.isValid()):
            raise ValueError(f.Label+' • '+f.getStatusString())
def apply(s,cut,length,reverse=False,through=False):
    target=base(s)
    shape(s,target,cut,length,reverse,through)
    if M.owner(s):return M.solid(s,cut,length,reverse,through)
    if not target or not target.Visibility:raise ValueError('Select current solid • اختار الجسم الحالي')
    d=s.Document
    with M.transaction(d,'Linked profile'):
        f=d.addObject('Part::FeaturePython','FaceCut' if cut else 'FacePad')
        for typ,key,val in [('Link','Target',target),('Link','Section',s),('Bool','Subtract',cut),('Length','Depth',length),('Bool','ReverseDir',reverse),('Bool','AllDepth',through)]:
            f.addProperty('App::Property'+typ,key,'Profile')
            setattr(f,key,val)
        f.Proxy=Linked();d.recompute();validate(d)
        target.Visibility=False;s.Visibility=False;f.Visibility=True
    return f
