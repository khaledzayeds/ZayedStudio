import math
from contextlib import contextmanager
import FreeCAD as App, Part, Sketcher, PartDesign
V=App.Vector
SK='Sketcher::SketchObject'
PAD='PartDesign::Pad'
CUT='PartDesign::Pocket'
BODY='PartDesign::Body'
DRESS=('PartDesign::Fillet','PartDesign::Chamfer')
FACE_OPS=('PartDesign::Thickness','PartDesign::Draft')
SOLIDS=(PAD,CUT)+DRESS+FACE_OPS
BOOL=('Part::Fuse','Part::Cut','Part::Common')
def boolean(obj):
    return obj.TypeId in BOOL or (obj.TypeId=='Part::FeaturePython' and hasattr(obj,'StudioBoolean'))
def bodies(d):
    return [o for o in d.Objects if o.TypeId==BODY]
def owner(o):
    return next((b for b in bodies(o.Document) if o in b.Group),None)
def check(b):
    if not b:return
    for o in b.Group:
        if o.TypeId not in (SK,)+SOLIDS:continue
        if 'Invalid' in o.State or (o.TypeId!=SK and (o.Shape.isNull() or len(o.Shape.Solids)!=1 or not o.Shape.isValid())):
            raise ValueError(o.Label+' • '+o.getStatusString())
@contextmanager
def transaction(d,label,source=None):
    d.openTransaction('Zayed • '+label)
    try:
        yield
        if any('Touched' in x.State for x in d.Objects):d.recompute()
        # Scoped edits validate their dependents, including consumers of the whole body.
        targets=d.Objects
        if source is not None:
            targets=[source,*source.InListRecursive]
            if source.TypeId!=BODY:
                body=owner(source)
                if body:targets.extend([body,*body.InListRecursive])
        for obj in set(targets):
            if hasattr(obj,'PlaneMode') and 'Invalid' in obj.State:
                raise ValueError(obj.Label+' • '+obj.getStatusString())
            if hasattr(obj,'SectionLinks') and 'Invalid' in obj.State:
                raise ValueError(obj.Label+' • '+obj.getStatusString())
            if (hasattr(obj,'TabEdge') or hasattr(obj,'JointSource')) and ('Invalid' in obj.State or
                    (obj.Shape.isNull() and not (getattr(obj,'Side',None)==2 and obj.JointSource.Suppressed))):
                raise ValueError(obj.Label+' • '+obj.getStatusString())
            if any(hasattr(obj,key) for key in ('LapParts','LapSource','ArraySource')) and (
                    'Invalid' in obj.State or obj.Shape.isNull() or not obj.Shape.Solids):
                raise ValueError(obj.Label+' • '+obj.getStatusString())
            if (hasattr(obj,'MatePart') or hasattr(obj,'MoveSource')) and ('Invalid' in obj.State or obj.Shape.isNull()):
                raise ValueError(obj.Label+' • '+obj.getStatusString())
            if (hasattr(obj,'VectorData') or hasattr(obj,'VectorProfile')) and ('Invalid' in obj.State or obj.Shape.isNull()):
                raise ValueError(obj.Label+' • '+obj.getStatusString())
            if hasattr(obj,'ArtFace') and ('Invalid' in obj.State or obj.Shape.isNull()):
                raise ValueError('Check artwork placement • راجع مكان الزخرفة')
            if hasattr(obj,'PatternKind') and ('Invalid' in obj.State or obj.Shape.isNull()):
                raise ValueError('Check pattern spacing • راجع مسافات التكرار')
            if boolean(obj) and ('Invalid' in obj.State or obj.Shape.isNull() or not obj.Shape.Solids or not obj.Shape.isValid()):
                raise ValueError('Boolean result invalid • راجع تقاطع الأجسام')
            if boolean(obj) and getattr(obj,'KeepTool',False) and obj.Base.Shape.Volume-obj.Shape.Volume<1e-7:
                raise ValueError('Slot lost contact • فتحة التعشيق فقدت التقاطع')
            if obj.Name.startswith('WoodBend') and 'Invalid' in obj.State:
                raise ValueError('Check bend clearance • راجع مكان الثنية')
        d.commitTransaction()
    except Exception:
        d.abortTransaction()
        d.recompute()
        raise
def plane_frame(plane):
    if plane=='XZ':return App.Placement(V(),App.Rotation(V(1,0,0),90))
    if plane=='YZ':return App.Placement(V(),App.Rotation(V(1,1,1),120))
    return App.Placement()

def sketch(d,plane='XY',face=None,body=None):
    with transaction(d,'Sketch'):
        bs=bodies(d)
        b=body or (owner(face[0]) if face else None)
        if len(bs)>1 and not b:raise ValueError('Select a body • اختار جسم من الشجرة')
        b=b or (bs[0] if bs else d.addObject(BODY,'Body'))
        s=b.newObject(SK,'Sketch')
        if face:
            obj,sub=face
            if owner(obj)!=b or not sub.startswith('Face') or not isinstance(obj.Shape.getElement(sub).Surface,Part.Plane):
                raise ValueError('Select a flat face • اختار وجه مستوٍ')
            s.AttachmentSupport=[(obj,[sub])]
            s.MapMode='FlatFace'
        else:s.Placement=plane_frame(plane)
        d.recompute()
        check(b)
    return s
def profile(s,kind,values):
    C=Sketcher.Constraint
    if s.GeometryCount: raise ValueError('Use an empty sketch • استخدم اسكتش فاضي')
    if kind=='box':
        w,h=values
        p=[V(0,0,0),V(w,0,0),V(w,h,0),V(0,h,0)]
        for i in range(4):s.addGeometry(Part.LineSegment(p[i],p[(i+1)%4]),False)
        for i in range(4):
            s.addConstraint(C('Coincident',i,2,(i+1)%4,1))
            s.addConstraint(C('Vertical' if i%2 else 'Horizontal',i))
        s.addConstraint(C('Coincident',0,1,-1,1))
        dims=[('Width',C('Distance',0,float(w))),('Height',C('Distance',1,float(h)))]
    else:
        x,y,dia=values
        s.addGeometry(Part.Circle(V(x,y,0),V(0,0,1),dia/2),False)
        dims=[('CenterX',C('DistanceX',0,3,float(x))),('CenterY',C('DistanceY',0,3,float(y))),('Diameter',C('Diameter',0,float(dia)))]
    for label,c in dims:s.renameConstraint(s.addConstraint(c),label)
    s.Document.recompute()
    if not s.FullyConstrained:raise ValueError('Constraint error • راجع الأبعاد')
def features(b):
    return [f for f in b.Group if f.TypeId in SOLIDS]
def solid(s,cut,length,reverse=False,through=False,configure=None):
    b=owner(s)
    if not b or not s.Shape.Wires:raise ValueError('Closed sketch required • ارسم محيط مقفول')
    prev=features(b)
    if any(getattr(o,'Profile',None) and o.Profile[0]==s for o in prev):raise ValueError('Edit the existing feature • عدّل العملية الموجودة')
    if cut and not prev:raise ValueError('Extrude first • اعمل بثق الأول')
    if prev and b.Group.index(s)<b.Group.index(prev[-1]):raise ValueError('Create a new sketch after the last feature • ارسم بعد آخر عملية')
    d=s.Document
    old=prev[-1].Shape.Volume if prev else 0
    with transaction(d,'Cut' if cut else 'Extrude'):
        f=b.newObject(CUT if cut else PAD,'Pocket' if cut else 'Pad')
        f.Label=('Cut ' if cut else 'Extrude ')+str(len(prev)+1)
        f.Profile=s
        f.Length=length
        if cut and through:f.Type='ThroughAll'
        f.Reversed=reverse
        if configure:configure(f)
        d.recompute()
        check(b)
        if (old-f.Shape.Volume if cut else f.Shape.Volume-old)<1e-7:
            raise ValueError('No intersection. Check direction • راجع اتجاه العملية ومكان الرسم')
        b.Tip=f
        for o in prev+[s]:o.Visibility=False
        b.Visibility=True
        f.Visibility=True
    return f
def dimensions(o):
    if o.TypeId==SK:
        for i,c in enumerate(o.Constraints):
            if c.Type not in ('Distance','DistanceX','DistanceY','Radius','Diameter','Angle','AngleViaPoint','Weight'):continue
            if not o.getDriving(i):continue
            if any(k.lstrip('.') in ('Constraints[%d]'%i,'Constraints.'+c.Name) for k,v in o.ExpressionEngine):continue
            angle=c.Type.startswith('Angle')
            yield i,c.Name or (c.Type+' '+str(i+1)),math.degrees(c.Value) if angle else c.Value,angle
        if not o.FullyConstrained:
            for i,g in enumerate(o.Geometry):
                if o.getConstruction(i):continue
                if any(c.First==i and c.Type in ('Distance','DistanceX','DistanceY','Diameter','Radius') for c in o.Constraints):continue
                if isinstance(g,Part.LineSegment):
                    yield -2-i,'Line '+str(i+1)+'/ضلع '+str(i+1),g.length(),False
                elif isinstance(g,Part.Circle):
                    yield -2-i,'Diameter '+str(i+1)+'/قطر '+str(i+1),g.Radius*2,False
    elif o.TypeId in (PAD,CUT) and o.Type=='Length' and not any(k=='Length' for k,v in o.ExpressionEngine):
        yield -1,'Depth' if o.TypeId==CUT else 'Length',o.Length.Value,False
def resize(o,idx,value,angle=False):
    d=o.Document
    b=owner(o)
    with transaction(d,'Dimension',o):
        if idx < -1:
            i=-idx-2
            if value<=0:raise ValueError('Positive length required • المقاس لازم يكون أكبر من صفر')
            t='Diameter' if isinstance(o.Geometry[i],Part.Circle) else 'Distance'
            o.addConstraint(Sketcher.Constraint(t,i,float(value)))
            if o.solve()!=0:raise ValueError('Conflicting dimension • البُعد متعارض مع القيود')
        elif idx==-1:o.Length=value
        else:o.setDatum(idx,math.radians(value) if angle else float(value))
        d.recompute()
        if getattr(o,'StudioPatterns',''):
            import sketch_shapes
            sketch_shapes.sync(o)
        check(b)
        import zayed_forms
        zayed_forms.check(d)
        check_cuts(b)

def check_cuts(b):
    if b:
        seq=features(b)
        for a,f in zip(seq,seq[1:]):
            if f.TypeId==CUT and f.Shape.Volume>=a.Shape.Volume-1e-7:
                raise ValueError('Cut missed • القطع خارج الجسم')
def topface(o):
    return (o,'Face'+str(max(range(1,len(o.Shape.Faces)+1),key=lambda i:o.Shape.Faces[i-1].CenterOfMass.z)))
