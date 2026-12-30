"""Linked whole-body transforms and patterns. Distances in millimetres, angles in degrees."""
import math
import FreeCAD as A, Part
import model as M

V=A.Vector
MODES=('Move','Mirror','Linear','Circular','Instance')
FIELDS={'Move':('Delta','Axis','Degrees','Pivot','UseCenter','Keep'),
        'Instance':('Delta','Axis','Degrees','Pivot','UseCenter'),
        'Mirror':('Axis','Offset','Keep'),
        'Linear':('Delta','Count','RowStep','Rows'),
        'Circular':('Axis','Degrees','Pivot','UseCenter','Count')}
TYPES={'Delta':'Vector','Axis':'Integer','Degrees':'Float','Pivot':'Vector','UseCenter':'Bool',
       'Keep':'Bool','Offset':'Float','Count':'Integer','RowStep':'Vector','Rows':'Integer'}
def ours(o):
    return isinstance(getattr(o,'Proxy',None),Pattern)

def params(o):
    return {k:getattr(o,k) for k in FIELDS[o.PatternKind]}

def source_ok(src):
    return src and not src.Shape.isNull() and src.Shape.Solids and 'Invalid' not in src.State

def placed(s,shift,axis=None,angle=0,pivot=None):
    q=s.copy()
    if angle:q.rotate(pivot,axis,angle)
    if shift.Length:q.translate(shift)
    return q

def instances(s,kind,c):
    axis=V(*[(1 if j==c.get('Axis',2) else 0) for j in range(3)])
    pivot=s.BoundBox.Center if c.get('UseCenter') else c.get('Pivot',V())
    degrees=c.get('Degrees',0.)
    count,rows=c.get('Count',1),c.get('Rows',1)
    if count*rows>256 or rows<1 or (kind in ('Linear','Circular') and count<2):
        raise ValueError('Use 2 to 256 instances • العدد من 2 إلى 256')
    if len(s.Solids)*count*rows>1500:raise ValueError('Too many solids • قلل عدد النسخ')
    if kind in ('Move','Instance'):
        if c['Delta'].Length<1e-7 and abs(degrees)%360<1e-7:
            raise ValueError('Set translation or angle • أدخل مسافة أو زاوية')
        if c.get('Keep'):yield s
        yield placed(s,c['Delta'],axis,degrees,pivot)
    elif kind=='Mirror':
        if c['Keep']:yield s
        yield s.mirror(axis*c['Offset'],axis)
    elif kind=='Linear':
        if c['Delta'].Length<1e-7 or (rows>1 and c['RowStep'].Length<1e-7):
            raise ValueError('Use nonzero spacing • أدخل مسافة بين النسخ')
        for j in range(rows):
            for i in range(count):yield placed(s,c['Delta']*i+c['RowStep']*j)
    elif kind=='Circular':
        if not 0<abs(degrees)<=360:raise ValueError('Set a sweep up to 360° • راجع زاوية التوزيع')
        step=degrees/(count if abs(degrees)==360 else count-1)
        for i in range(count):yield placed(s,V(),axis,i*step,pivot)
    else:raise ValueError(kind)

def separated(a,b,delta):
    """Reject only if exact geometry bounds are disjoint in a shared frame."""
    if delta.Length<1e-7 or not hasattr(a,'optimalBoundingBox'):return False
    frame=A.Placement(V(),A.Rotation(delta,V(1,0,0)))
    def bounds(s):
        q=s.copy()
        q.Placement=frame.multiply(q.Placement)
        return q.optimalBoundingBox(False)
    x,y=bounds(a),bounds(b)
    return x.XMax+1e-5<y.XMin or y.XMax+1e-5<x.XMin

def build(src,kind,c):
    if not source_ok(src):raise ValueError('Invalid source • راجع الجسم الأصلي')
    shapes=list(instances(src.Shape,kind,c))
    bounds=[s.BoundBox for s in shapes]
    # Sweep along the largest center spread. Translated pairs with the same
    # grid displacement have identical overlap, including diagonal row pairs.
    axis=max('XYZ',key=lambda a:max(getattr(b.Center,a.lower()) for b in bounds)
             -min(getattr(b.Center,a.lower()) for b in bounds))
    lo,hi=axis+'Min',axis+'Max'
    active=[]
    tested=set()
    for i in sorted(range(len(bounds)),key=lambda i:getattr(bounds[i],lo)):
        b=bounds[i]
        active=[j for j in active if getattr(bounds[j],hi)>getattr(b,lo)]
        for j in active:
            if not b.intersect(bounds[j]):continue
            if kind=='Circular':
                # A common rotation preserves intersection volume. A complete
                # turn also identifies opposite signed steps across the seam.
                gap=abs(i-j)
                if abs(c['Degrees'])==360:gap=min(gap,c['Count']-gap)
                if gap in tested:continue
                tested.add(gap)
                if separated(shapes[i],shapes[j],b.Center-bounds[j].Center):continue
            if kind=='Linear':
                row,col=divmod(i,c['Count'])
                r,k=divmod(j,c['Count'])
                displacement=(row-r,col-k)
                if displacement in tested:continue
                tested.add(displacement)
            if shapes[i].common(shapes[j]).Volume>1e-6:
                raise ValueError('Copies overlap. Check spacing or axis • النسخ متداخلة، راجع المسافة أو المحور')
        active.append(i)
    result=shapes[0] if len(shapes)==1 else Part.makeCompound([s for q in shapes for s in q.Solids])
    if not result.isValid() or len(result.Solids)!=len(src.Shape.Solids)*len(shapes):
        raise ValueError('Invalid pattern • راجع التكرار')
    return result

class Pattern:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        shape=build(o.Source,o.PatternKind,params(o))
        o.Shape=shape
        o.Placement=shape.Placement

def apply(src,kind,c,edit=None):
    import body_ops as BO
    d=src.Document
    if edit is None and src not in BO.available(d):raise ValueError('Select an available body • اختار جسم متاح')
    if edit and (edit.Source!=src or edit.PatternKind!=kind):raise ValueError('Check source')
    build(src,kind,c)
    with M.transaction(d,kind):
        o=edit
        if o is None:
            o=d.addObject('Part::FeaturePython',kind+'Body')
            o.addProperty('App::PropertyLink','Source','Pattern')
            o.addProperty('App::PropertyString','PatternKind','Pattern')
            o.Source=src
            o.PatternKind=kind
            for k in FIELDS[kind]:o.addProperty('App::Property'+TYPES[k],k,'Pattern')
            o.Proxy=Pattern()
            if kind!='Instance':src.Visibility=False
            else:o.Label='Instance · '+src.Label+' · '+o.Name
            o.Visibility=True
        for k in FIELDS[kind]:setattr(o,k,c[k])
        d.recompute()
        if not source_ok(o):raise ValueError('Invalid result • راجع النتيجة')
    return o
