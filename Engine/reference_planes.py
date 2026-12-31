"""Linked construction frames for in-context PartDesign sketches."""
import FreeCAD as A, Part
import model as M, face_ops
from context_parts import BINDER

V=A.Vector
MODES={'Offset':('Face',),'Angle':('Face','Edge'),'Midplane':('Face','Face'),'Three points':('Vertex',)*3}
SLOTS=('FirstRef','SecondRef','ThirdRef')

def ours(o):
    return isinstance(getattr(o,'Proxy',None),Plane)

def links(o):
    return [(r[0],r[1][0]) for key in SLOTS if (r:=getattr(o,key))]

def frame(mode,refs,value):
    required=MODES[mode]
    if len(refs)!=len(required) or any(not r for r in refs):
        raise ValueError('Pick the highlighted reference • اختار المرجع المحدد')
    shapes=[]
    for (obj,key),kind in zip(refs,required):
        if not obj or 'Invalid' in obj.State or not key.startswith(kind):
            raise ValueError('Missing reference • راجع المراجع')
        shape=obj.Shape.getElement(key)
        if kind=='Face' and not isinstance(shape.Surface,Part.Plane):
            raise ValueError('Select a planar face • اختار وجه مستو')
        shapes.append(shape)
    if mode=='Three points':
        a,b,c=[s.Point for s in shapes]
        x=b-a
        z=x.cross(c-a)
        if z.Length<1e-7:raise ValueError('Pick three non-collinear vertices • اختار ثلاث نقاط مش على خط واحد')
        return A.Placement(a,A.Rotation(x,z.cross(x),z,'ZXY'))
    face=shapes[0]
    result=face_ops.frame(face)
    normal=face.normalAt(0,0)
    if mode=='Angle':
        edge=shapes[1]
        if not isinstance(edge.Curve,Part.Line) or not any(e.isSame(edge) for e in face.Edges):
            raise ValueError('Pick a straight edge of the selected face • اختار حافة مستقيمة لنفس الوجه')
        axis=edge.Vertexes[-1].Point-edge.Vertexes[0].Point
        z=A.Rotation(axis,value).multVec(normal)
        return A.Placement(edge.CenterOfMass,A.Rotation(axis,z.cross(axis),z,'ZXY'))
    if mode=='Midplane':
        other=shapes[1]
        value=normal.dot(other.CenterOfMass-result.Base)/2
        if abs(value)<1e-6 or normal.cross(other.normalAt(0,0)).Length>1e-7:
            raise ValueError('Pick two separated parallel faces • اختار وجهين متوازيين ومنفصلين')
    result.Base=result.Base+normal*value
    return result

class Plane:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        o.Placement=frame(o.PlaneMode,links(o),o.Parameter)

def blank(plane):
    d=plane.Document
    body=d.addObject(M.BODY,'Body')
    body.Label='Body '+str(len(M.bodies(d)))
    sketch=body.newObject(M.SK,'Sketch')
    sketch.Label='Sketch · '+plane.Label
    sketch.setExpression('Placement',plane.Name+'.Placement')
    body.Visibility=sketch.Visibility=True
    d.recompute()
    M.check(body)
    return sketch

def new_sketch(plane):
    with M.transaction(plane.Document,'Sketch on reference'):
        return blank(plane)

def change(d,mode,refs,value=0,edit=None,start=False):
    frame(mode,refs,value)
    if edit and any(src in [edit,*edit.InListRecursive] for src,_ in refs):
        raise ValueError('Circular reference • ارتباط دائري')
    with M.transaction(d,'Reference plane'):
        o=edit
        if not o:
            o=d.addObject('App::FeaturePython','StudioPlane')
            for kind,key in [('Placement','Placement'),('Float','Parameter'),('String','PlaneMode')]+[('LinkSub',k) for k in SLOTS]:
                o.addProperty('App::Property'+kind,key,'Reference')
            o.Proxy=Plane()
            o.Label='Plane '+str(sum(ours(x) for x in d.Objects))
        o.PlaneMode=mode
        o.Parameter=value
        for i,key in enumerate(SLOTS):
            setattr(o,key,refs[i] if i<len(refs) else None)
        d.recompute()
        for child in [o,*o.InListRecursive]:
            if 'Invalid' in child.State:raise ValueError(child.Label+' • '+child.getStatusString())
        return blank(o) if start else o

def project(sketch,refs):
    body=M.owner(sketch)
    if not body or not refs:raise ValueError('Select a body sketch and edges • اختار اسكتش وحواف')
    d=sketch.Document
    blocked={sketch,*sketch.InListRecursive}
    before=len(sketch.Shape.Edges)
    with M.transaction(d,'Convert entities'):
        for obj,key in refs:
            if obj in blocked:raise ValueError('Circular reference • ارتباط دائري')
            ref=body.newObject(BINDER,'Projection')
            ref.Support=[(obj,[key])]
            ref.Visibility=False
            d.recompute()
            sketch.addExternal(ref.Name,'Face1' if key.startswith('Face') else 'Edge1',True,False)
        d.recompute()
        if len(sketch.Shape.Edges)<=before or sketch.solve()!=0:
            raise ValueError('Projection collapsed • الإسقاط غير صالح')
        M.check(body)
    return sketch
