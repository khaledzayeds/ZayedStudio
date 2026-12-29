"""Geometric profile solver. Sketch coordinates in mm, arcs ordered start/end/through."""
import math
import FreeCAD as A, Part, Sketcher
import model as M, face_ops as O, zayed_forms as F
V=A.Vector
C=Sketcher.Constraint

def arc(a,b,p):
    dx,dy=b[0]-a[0],b[1]-a[1]
    ux,uy=p[0]-a[0],p[1]-a[1]
    det=2*(dx*uy-dy*ux)
    if abs(det)<1e-6*max(1,dx*dx+dy*dy):raise ValueError('Arc points are collinear • حرّك المؤشر بعيد عن الخط')
    g=dx*dx+dy*dy;h=ux*ux+uy*uy
    x=a[0]+(uy*g-dy*h)/det;y=a[1]+(dx*h-ux*g)/det
    radius=math.hypot(a[0]-x,a[1]-y)
    start=math.atan2(a[1]-y,a[0]-x)
    sweep=(math.atan2(b[1]-y,b[0]-x)-start)%math.tau
    if det>0:sweep-=math.tau
    return x,y,radius,start,sweep

def path(a,b,p):
    if p is None:return [a,b]
    x,y,r,start,sweep=arc(a,b,p)
    return [(x+r*math.cos(start+sweep*i/64),y+r*math.sin(start+sweep*i/64)) for i in range(65)]

def build(d,support,frame,segments,active=None,existing=None,typed=None):
    if not segments:raise ValueError('Empty profile • ارسم الأول')
    obj,sub=support or (None,None)
    with M.transaction(d,'Sketch chain'):
        if existing:s=existing
        elif obj and obj.TypeId not in M.SOLIDS:
            s=d.addObject(M.SK,'Sketch')
        else:
            bodies=M.bodies(d)
            body=M.owner(obj) if obj else active
            if not body and len(bodies)>1:raise ValueError('Select a body • اختار جسم')
            body=body or (bodies[0] if bodies else d.addObject(M.BODY,'Body'))
            s=body.newObject(M.SK,'Sketch')
        if not existing and obj:
            s.AttachmentSupport=[(obj,[sub])]
            s.MapMode='FlatFace';d.recompute()
            s.AttachmentOffset=s.Placement.inverse().multiply(frame);d.recompute()
        elif not existing and frame:s.Placement=frame
        if isinstance(segments,Part.BSplineCurve):
            import sketch_ops
            s.addGeometry(segments,False)
            sketch_ops.check(s)
            return s
        ends={}
        for i,g in enumerate(s.Geometry):
            if isinstance(g,(Part.LineSegment,Part.ArcOfCircle,Part.BSplineCurve)) and not g.isClosed():
                for j in (1,2):ends[tuple(s.getPoint(i,j))[:2]]=(i,j)
        constraints=[]
        def vec(a):return V(a[0],a[1],0)
        for index,(a,b,p) in enumerate(segments):
            if math.dist(a,b)<.001:raise ValueError('Zero length')
            if p is None:
                i=s.addGeometry(Part.LineSegment(vec(a),vec(b)),False)
                if a[0]==b[0]:constraints.append(C('Vertical',i))
                elif a[1]==b[1]:constraints.append(C('Horizontal',i))
                if typed and index in typed:
                    length,angle=typed[index]
                    constraints.append(C('Distance',i,float(length)))
                    if angle is not None and a[0]!=b[0] and a[1]!=b[1]:
                        constraints.append(C('Angle',i,math.atan2(b[1]-a[1],b[0]-a[0])))
            else:
                if arc(a,b,p)[4]<0:a,b=b,a
                i=s.addGeometry(Part.Arc(vec(a),vec(p),vec(b)),False)
            for j,pt in enumerate((a,b),1):
                if pt in ends:constraints.append(C('Coincident',i,j,*ends[pt]))
                else:
                    ends[pt]=(i,j)
                    if pt==(0,0):constraints.append(C('Coincident',i,j,-1,1))
        if constraints:s.addConstraint(constraints)
        d.recompute()
        if s.solve()!=0 or 'Invalid' in s.State or s.Shape.isNull():
            raise ValueError('Conflicting constraints • راجع العلاقات التلقائية')
        M.check(M.owner(s));O.validate(d);F.check(d)
        return s

def measure(s,i):
    g=s.Geometry[i]
    if isinstance(g,Part.LineSegment):kind,val='Distance',g.length()
    elif isinstance(g,Part.ArcOfCircle):kind,val='Radius',g.Radius
    elif isinstance(g,Part.Circle):kind,val='Diameter',g.Radius*2
    else:raise ValueError('Select line, arc or circle')
    for j,c in enumerate(s.Constraints):
        if c.Name.startswith(('Gap','NormalGap')):continue
        if c.Type not in ('Distance','DistanceX','DistanceY','Radius','Diameter') or c.First!=i or not s.getDriving(j):continue
        if c.Type==kind or (kind=='Distance' and c.Type in ('DistanceX','DistanceY') and c.FirstPos in (1,2) and c.Second==i):
            return c.Type,abs(c.Value),j
        if kind=='Distance' and c.Type=='Distance' and c.FirstPos==0:return kind,val,j
    return kind,val,None

def dimension(s,i,value):
    kind,old,idx=measure(s,i)
    if value<=0 or not math.isfinite(value):raise ValueError('Positive size required')
    with M.transaction(s.Document,'Smart Dimension'):
        if idx is None:
            k=s.addConstraint(C(kind,i,float(value)))
            s.renameConstraint(k,dict(Distance='Length',Radius='Radius',Diameter='Diameter')[kind]+str(i+1))
        else:
            if any(key in ('Constraints[%d]'%idx,'Constraints.'+s.Constraints[idx].Name) for key,v in s.ExpressionEngine):
                raise ValueError('Dimension is driven by an expression')
            s.setDatum(idx,float(value))
        s.Document.recompute()
        if getattr(s,'StudioPatterns',''):
            import sketch_shapes
            sketch_shapes.sync(s)
        if s.solve()!=0 or 'Invalid' in s.State or abs(measure(s,i)[1]-value)>.001:
            raise ValueError('Conflicting dimension • البعد متعارض مع القيود')
        M.check(M.owner(s));O.validate(s.Document);F.check(s.Document)
