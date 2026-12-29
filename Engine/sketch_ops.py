"""Sketch editing operations in local coordinates, in millimetres."""
import math, json
from contextlib import contextmanager
import FreeCAD as A, Part, Sketcher
import model as M, face_ops as O, zayed_forms as F
V=A.Vector
C=Sketcher.Constraint

def check(s):
    d=s.Document
    d.recompute()
    if getattr(s,'StudioPatterns',''):
        import sketch_shapes
        sketch_shapes.sync(s)
    if s.solve()!=0 or 'Invalid' in s.State:
        raise ValueError('Conflicting constraints • قيود متعارضة')
    M.check(M.owner(s));O.validate(d);F.check(d)

def link_holes(s,selected=None):
    """Replace origin dimensions with native point-to-edge distances in one undo."""
    from sketch_shapes import copies
    linked=copies(s)
    lines=[i for i,g in enumerate(s.Geometry) if not s.getConstruction(i) and isinstance(g,Part.LineSegment)]
    invalid='Use one axis-aligned rectangle and internal circles • استخدم مستطيل واحد موازي للمحاور ودوائر داخله'
    if len(lines)!=4:raise ValueError(invalid)
    segments=[(i,s.Geometry[i].StartPoint,s.Geometry[i].EndPoint) for i in lines]
    points=[p for _,a,b in segments for p in (a,b)]
    left,right=min(p.x for p in points),max(p.x for p in points)
    bottom,top=min(p.y for p in points),max(p.y for p in points)
    if right-left<1e-6 or top-bottom<1e-6:raise ValueError(invalid)
    edges={}
    for i,a,b in segments:
        for side,coord,level,span in [('Left','x',left,top-bottom),('Right','x',right,top-bottom),
                                      ('Top','y',top,right-left),('Bottom','y',bottom,right-left)]:
            if max(abs(getattr(p,coord)-level) for p in (a,b))<1e-7 and abs((b-a).Length-span)<1e-7:
                edges[side]=i
    if len(edges)!=4:raise ValueError(invalid)
    edits=[]
    names={c.Name for c in s.Constraints}
    for i,g in enumerate(s.Geometry):
        if i in linked or (selected is not None and selected!=i) or s.getConstruction(i) or not isinstance(g,Part.Circle):continue
        x,y=g.Center.x,g.Center.y
        for axis,options in [('X',[(x-left,'Left'),(right-x,'Right')]),('Y',[(y-bottom,'Bottom'),(top-y,'Top')])]:
            distance,side=min(options)
            if distance<=g.Radius:raise ValueError(invalid)
            if any(c.First==i and c.Name.startswith(('EdgeLeft','EdgeRight') if axis=='X' else ('EdgeBottom','EdgeTop')) for c in s.Constraints):continue
            k=next((j for j,c in enumerate(s.Constraints) if c.First==i and c.FirstPos==3 and c.Type=='Distance'+axis
                    and c.Name.rstrip('0123456789')=='Center'+axis and s.getDriving(j)),None)
            if k is None or s.ExpressionEngine:
                raise ValueError('Use circles with editable center coordinates • لازم إحداثيات المركز تكون قابلة للتعديل واسكتش بدون معادلات')
            name='Edge'+side
            n=2
            while name in names:name='Edge'+side+str(n);n+=1
            names.add(name)
            edits.append((k,i,edges[side],distance,name,g.Center))
    if not edits:raise ValueError('No unlinked holes • مفيش فتحات جديدة للربط')
    with M.transaction(s.Document,'Link holes to edges',s), preserve_labels(s):
        for k,*_ in sorted(edits,reverse=True):s.delConstraint(k)
        for _,i,line,distance,name,_ in edits:
            j=s.addConstraint(C('Distance',i,3,line,float(distance)))
            s.renameConstraint(j,name)
        check(s)
        if any((s.getPoint(i,3)-p).Length>1e-5 for _,i,_,_,_,p in edits):
            raise ValueError('Hole moved • تعذّر الحفاظ على مكان الفتحة')
    return len({e[1] for e in edits})

@contextmanager
def preserve_labels(s):
    # Geometry tags and the names of displayed gap/angle constraints survive renumbering.
    if not getattr(s,'StudioLabels',''):
        yield
        return
    import direct_edit
    def keys():
        return {**{i:('geometry',g.Tag) for i,g in enumerate(s.Geometry)},
                **{-i-1:('dimension',c.Name) for i,c in enumerate(s.Constraints) if c.Name}}
    before=keys()
    offsets={before[int(k)]:v for k,v in direct_edit.slots(s).items()
             if k.lstrip('-').isdigit() and int(k) in before}
    yield
    shifted={str(i):offsets[key] for i,key in keys().items() if key in offsets}
    s.StudioLabels=json.dumps(shifted)

def modify(s,op,i):
    indices=[i] if isinstance(i,int) else sorted(set(i),reverse=True)
    with M.transaction(s.Document,op,s), preserve_labels(s):
        for idx in indices:
            if op=='Construction':s.toggleConstruction(idx)
            elif op=='Constraint':s.delConstraint(idx)
            else:s.delGeometry(idx)
        check(s)

def relation(s,i,j,kind,points=None):
    if kind in ('Horizontal','Vertical'):
        if not isinstance(s.Geometry[i],Part.LineSegment):raise ValueError('Pick a line • اختار خط')
        with M.transaction(s.Document,kind,s), preserve_labels(s):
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
    with M.transaction(s.Document,kind,s), preserve_labels(s):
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
    with M.transaction(s.Document,'Trim',s), preserve_labels(s):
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

def corner(s,i,endpoint,radius,chamfer):
    if radius<=0:raise ValueError('Positive size required')
    p=point(s,i,endpoint)
    adjacent=[j for j,g in enumerate(s.Geometry) if i!=j and not s.getConstruction(j)
              and isinstance(g,Part.LineSegment) and min((p-g.StartPoint).Length,(p-g.EndPoint).Length)<1e-6]
    if len(adjacent)!=1 or s.getConstruction(i) or not isinstance(s.Geometry[i],Part.LineSegment):
        raise ValueError('Pick a corner between two lines • اختار ركن بين خطين')
    j=adjacent[0]
    if chamfer:
        a,b=s.Geometry[i],s.Geometry[j]
        if abs((a.EndPoint-a.StartPoint).dot(b.EndPoint-b.StartPoint))>1e-6:
            raise ValueError('Chamfer requires a right angle • اختار ركن قائم')
    with M.transaction(s.Document,'Chamfer' if chamfer else 'Fillet',s), preserve_labels(s):
        n=s.GeometryCount
        s.fillet(i,endpoint,float(radius),True,True,chamfer)
        if s.GeometryCount<=n or not isinstance(s.Geometry[n],Part.ArcOfCircle):
            raise ValueError('Corner is too small • راجع مقاس الركن')
        k=s.addConstraint(C('Radius',n,float(radius)))
        s.renameConstraint(k,('Chamfer' if chamfer else 'Fillet')+str(n+1))
        check(s)
        return n

def extend_to(s,i,end,j):
    if i==j or not isinstance(s.Geometry[i],Part.LineSegment):
        raise ValueError('Pick a line end then a boundary • اختار طرف خط ثم الحد')
    p=point(s,i,end)
    v=p-point(s,i,3-end)
    v.normalize()
    target=s.Geometry[j].toShape()
    length=max((p-q.Point).Length for q in target.Vertexes)+target.Length+1
    hits=Part.makeLine(p,p+v*length).section(target).Vertexes
    dist=min(((q.Point-p).Length for q in hits if (q.Point-p).Length>1e-6),default=None)
    if not dist:raise ValueError('No intersection ahead • مفيش تقاطع في الاتجاه ده')
    with M.transaction(s.Document,'Extend'):
        s.extend(i,float(dist),end)
        check(s)
        if (point(s,i,end)-(p+v*dist)).Length>1e-5:raise ValueError('Constrained end • الطرف مقيد')

def convert(obj,sub):
    d=obj.Document
    face=obj.Shape.getElement(sub)
    if not M.owner(obj) or not isinstance(face.Surface,Part.Plane):
        raise ValueError('Choose a planar body face • اختار وجه مستوٍ من جسم')
    with M.transaction(d,'Convert entities'):
        s=M.owner(obj).newObject(M.SK,'Sketch')
        s.AttachmentSupport=[(obj,[sub])]
        s.MapMode='FlatFace'
        d.recompute()
        for e in face.Edges:
            j=next((k for k,h in enumerate(obj.Shape.Edges,1) if h.isSame(e)),None)
            if j is None:raise ValueError('Face edge missing • تعذّر مطابقة حافة الوجه')
            s.addExternal(obj.Name,'Edge'+str(j),True)
        check(s)
        if len(s.Shape.Edges)!=len(face.Edges):raise ValueError('Incomplete projection')
        import foundation
        foundation.region(s)
    return s

def lock(s,i):
    existing=next((k for k,c in enumerate(s.Constraints) if c.Type=='Block' and c.First==i),None)
    with M.transaction(s.Document,'Fix',s), preserve_labels(s):
        if existing is None:s.addConstraint(C('Block',i))
        else:s.delConstraint(existing)
        check(s)

def symmetry(s,a,b,axis):
    if axis in (a[0],b[0]) or a==b or not isinstance(s.Geometry[axis],Part.LineSegment):
        raise ValueError('Pick two points then a separate axis • اختار نقطتين ثم محور مستقل')
    with M.transaction(s.Document,'Symmetric'):
        s.addConstraint(C('Symmetric',*a,*b,axis))
        check(s)

def projection(s,i,a,j):
    p=point(s,i,a)
    line=s.Geometry[j]
    v=line.EndPoint-line.StartPoint
    v.normalize()
    q=line.StartPoint+v*v.dot(p-line.StartPoint)
    return p,q

def separation(s,first,second,value):
    i,a=first;j,b=second
    if i==j or value<=0:raise ValueError('Pick separate features')
    if b:i,a,j,b=j,b,i,a
    with M.transaction(s.Document,'Separation'):
        if not a:
            g,h=s.Geometry[i],s.Geometry[j]
            u=g.EndPoint-g.StartPoint;v=h.EndPoint-h.StartPoint
            if u.cross(v).Length>1e-7*u.Length*v.Length:raise ValueError('Choose parallel lines')
            if not any(c.Type=='Parallel' and {c.First,c.Second}=={i,j} for c in s.Constraints):
                aligned=any(all(any(c.Type==key and c.First==n for c in s.Constraints) for n in (i,j))
                            for key in ('Horizontal','Vertical'))
                if not aligned:s.addConstraint(C('Parallel',i,j))
            a=1
        k=s.addConstraint(C('Distance',i,a,j,float(value)))
        s.renameConstraint(k,'NormalGap'+str(k+1))
        check(s)
        p,q=projection(s,i,a,j)
        if abs((p-q).Length-value)>1e-5:raise ValueError('Distance conflict')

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
