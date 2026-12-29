"""Sketch editing operations in local coordinates, in millimetres."""
import math
import FreeCAD as A, Part, Sketcher
import model as M, face_ops as O, zayed_forms as F
V=A.Vector
C=Sketcher.Constraint

def check(s):
    d=s.Document
    d.recompute()
    if s.solve()!=0 or 'Invalid' in s.State:
        raise ValueError('Conflicting constraints • قيود متعارضة')
    M.check(M.owner(s));O.validate(d);F.check(d)

def modify(s,op,i):
    with M.transaction(s.Document,op):
        if op=='Construction':s.toggleConstruction(i)
        elif op=='Constraint':s.delConstraint(i)
        else:s.delGeometry(i)
        if op!='Construction' and hasattr(s,'StudioLabels'):
            import json,direct_edit
            shifted={}
            for k,v in direct_edit.slots(s).items():
                n=int(k)
                if n<0:continue
                if op=='Geometry' and n==i:continue
                shifted[str(n-1 if op=='Geometry' and n>i else n)]=v
            s.StudioLabels=json.dumps(shifted)
        check(s)

def relation(s,i,j,kind,points=None):
    if kind in ('Horizontal','Vertical'):
        if not isinstance(s.Geometry[i],Part.LineSegment):raise ValueError('Pick a line • اختار خط')
        with M.transaction(s.Document,kind):
            s.addConstraint(C(kind,i))
            check(s)
        return
    if i==j:raise ValueError('Pick two different edges • اختار عنصرين مختلفين')
    g,h=s.Geometry[i],s.Geometry[j]
    if kind=='Equal' and isinstance(g,Part.LineSegment)!=isinstance(h,Part.LineSegment):
        raise ValueError('Choose two lines or two radii • اختار خطين أو نصفي قطر')
    if kind=='Concentric':
        if not all(isinstance(x,(Part.Circle,Part.ArcOfCircle)) for x in (g,h)):raise ValueError('Pick circles or arcs • اختار دوائر أو أقواس')
        kind='Coincident';points=(3,3)
    if kind=='Parallel' and not all(isinstance(x,Part.LineSegment) for x in (g,h)):
        raise ValueError('Select two lines • اختار خطين')
    if kind=='Tangent' and all(isinstance(x,Part.LineSegment) for x in (g,h)):
        raise ValueError('Pick an arc or circle • اختار قوس أو دائرة')
    with M.transaction(s.Document,kind):
        shared=(i,points[0],j,points[1]) if points else None
        if kind=='Tangent':
            for k,c in enumerate(s.Constraints):
                if c.Type=='Coincident' and {c.First,c.Second}=={i,j}:
                    shared=(c.First,c.FirstPos,c.Second,c.SecondPos)
                    s.delConstraint(k)
                    break
        s.addConstraint(C(kind,*shared) if shared else C(kind,i,j))
        check(s)

def trim(s,i,p):
    with M.transaction(s.Document,'Trim'):
        before=s.Shape.Length
        s.trim(i,V(p[0],p[1],0))
        s.Document.recompute()
        if s.Shape.isNull() or s.Shape.Length>=before-1e-7:
            raise ValueError('Cannot trim here • اختار الجزء بين التقاطعات')
        check(s)

def duplicate(s,kind,param):
    local=s.Shape.copy();local.Placement=A.Placement()
    if kind=='Offset':
        if abs(param)<.0001 or len(local.Wires)!=1 or not local.Wires[0].isClosed():
            raise ValueError('Use one closed profile and nonzero offset • اختار محيط مغلق ومسافة غير صفرية')
        out=local.Wires[0].makeOffset2D(param,2)
        if out.isNull() or not out.isValid() or len(out.Wires)!=1 or not out.Wires[0].isClosed():
            raise ValueError('Invalid offset • قلل المسافة')
    else:
        out=local.mirror(V(), V(0,1,0) if param=='X' else V(1,0,0))
    geometry=[]
    for e in out.Edges:
        c=e.Curve
        if isinstance(c,Part.Line):
            geometry.append(Part.LineSegment(e.valueAt(e.FirstParameter),e.valueAt(e.LastParameter)))
        elif isinstance(c,Part.Circle):
            if e.isClosed():geometry.append(Part.Circle(c.Center,V(0,0,1),c.Radius))
            else:
                a=e.valueAt(e.FirstParameter);b=e.valueAt(e.LastParameter)
                p=e.valueAt((e.FirstParameter+e.LastParameter)/2)
                if (p-a).cross(b-a).z<0:a,b=b,a
                geometry.append(Part.Arc(a,p,b))
        else:raise ValueError('Lines and arcs only • خطوط وأقواس فقط')
    if not geometry:raise ValueError('Empty result')
    d=s.Document;body=M.owner(s)
    with M.transaction(d,kind):
        result=body.newObject(M.SK,'Sketch') if body else d.addObject(M.SK,'Sketch')
        result.Label=kind+' · '+s.Label
        if s.MapMode=='FlatFace':
            result.AttachmentSupport=s.AttachmentSupport
            result.MapMode='FlatFace';result.AttachmentOffset=s.AttachmentOffset
        else:result.Placement=s.Placement
        result.addGeometry(geometry,False)
        ends=[];constraints=[]
        for i,g in enumerate(geometry):
            if isinstance(g,Part.Circle):continue
            for j,p in enumerate((g.StartPoint,g.EndPoint),1):
                same=next(((k,l) for k,l,q in ends if (p-q).Length<1e-6),None)
                if same:constraints.append(C('Coincident',i,j,*same))
                else:ends.append((i,j,p))
            if isinstance(g,Part.LineSegment):
                delta=g.EndPoint-g.StartPoint
                if abs(delta.x)<1e-7:constraints.append(C('Vertical',i))
                elif abs(delta.y)<1e-7:constraints.append(C('Horizontal',i))
        if constraints:result.addConstraint(constraints)
        check(result)
        if result.Shape.isNull() or not result.Shape.isValid():raise ValueError('Invalid result')
        return result

def point(s,i,j):
    return s.getPoint(i,j)

def pair(s,kind,first,second,value):
    i,a=first;j,b=second
    if first==second:raise ValueError('Choose different points • اختار نقطتين مختلفتين')
    with M.transaction(s.Document,kind):
        if kind=='Angle':
            if i==j or not 0<value<180:raise ValueError('Angle 0–180°')
            u=s.Geometry[i].EndPoint-s.Geometry[i].StartPoint
            v=s.Geometry[j].EndPoint-s.Geometry[j].StartPoint
            k=s.addConstraint(C('Angle',i,j,math.radians(value if u.cross(v).z>=0 else -value)))
        else:
            if value<=0:raise ValueError('Positive distance required')
            k=s.addConstraint(C('Distance',i,a,j,b,float(value)))
        s.renameConstraint(k,kind+str(k+1))
        check(s)
        if kind!='Angle' and abs((point(s,i,a)-point(s,j,b)).Length-value)>.001:
            raise ValueError('Distance conflict')
