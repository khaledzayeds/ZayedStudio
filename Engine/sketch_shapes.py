"""Planar curves and linked repetitions within a native SketchObject."""
import json, math
import FreeCAD as A, Part
import model as M
V=A.Vector
CURVES=('Spline','Bezier')

def curve(kind,points):
    poles=[V(x,y,0) for x,y in points]
    if len(poles)<3:raise ValueError('Pick at least three points • اختار ثلاث نقط على الأقل')
    closed=(poles[0]-poles[-1]).Length<1e-6
    if closed and len(poles)<4:raise ValueError('Need three distinct points • اختار ثلاث نقط مختلفة')
    g=Part.BSplineCurve()
    if kind=='Bezier':
        n=len(poles)
        if n>11:raise ValueError('Up to 11 Bezier points • أقصى عدد ١١ نقطة')
        g.buildFromPolesMultsKnots(poles,[n,n],[0.,1.],False,n-1)
    else:
        g.interpolate(Points=poles[:-1] if closed else poles,PeriodicFlag=closed)
    return g

def moved(g,index,x,y):
    p=V(x,y,0)
    closed=g.isClosed() and not g.isPeriodic()
    g.setPole(index,p)
    if closed and index in (1,g.NbPoles):g.setPole(g.NbPoles if index==1 else 1,p)
    return g

def edit_pole(s,i,index,x,y):
    import sketch_ops as X
    with M.transaction(s.Document,'Control point',s):
        geometries=s.Geometry
        moved(geometries[i],index,x,y)
        s.Geometry=geometries
        X.check(s)
        if (s.Geometry[i].getPole(index)-V(x,y,0)).Length>.001:
            raise ValueError('Constrained point • نقطة مقيّدة')

def groups(s):
    return json.loads(getattr(s,'StudioPatterns','') or '[]')

def store(s,data):
    if 'StudioPatterns' not in s.PropertiesList:
        s.addProperty('App::PropertyString','StudioPatterns','Zayed Studio')
    s.StudioPatterns=json.dumps(data)

def lookup(s):
    return {s.getGeometryId(i):i for i in range(s.GeometryCount)}

def pattern_for(s,i):
    uid=s.getGeometryId(i)
    return next((p for p in groups(s) if uid in p['source']+p['copies']),None)

def copies(s):
    data=groups(s)
    if not data:return set()
    ids=lookup(s)
    return {ids[k] for p in data for k in p['copies'] if k in ids}

def generate(geometry,indices,kind,count,x,y,angle=360):
    if not indices or count<2 or count>128 or len(indices)*count>512:
        raise ValueError('Select geometry, 2–128 instances, max 512 elements • اختار عناصر وراجع العدد')
    if kind=='Linear':
        if math.hypot(x,y)<.001:raise ValueError('Zero step • أدخل خطوة التكرار')
    elif kind!='Circular' or not .001<=abs(angle)<=360:
        raise ValueError('Check sweep • راجع زاوية الدوران')
    step=angle/(count if abs(angle)==360 else count-1)
    for n in range(1,count):
        for i in indices:
            g=geometry[i].copy()
            if kind=='Linear':g.translate(V(x*n,y*n,0))
            else:
                pivot=V(x,y,0)
                g.translate(-pivot)
                g.rotate(A.Placement(V(),A.Rotation(V(0,0,1),step*n)))
                g.translate(pivot)
            yield g

def signature(g):
    if isinstance(g,Part.BSplineCurve):points=g.getPoles()
    else:points=[g.value(g.FirstParameter+(g.LastParameter-g.FirstParameter)*t) for t in (0,.25,.5,1)]
    return tuple(round(a,7) for p in points for a in p)

def sync(s):
    data=groups(s)
    if not data:return
    ids=lookup(s)
    geom=s.Geometry
    changed=[]
    for p in data:
        if any(k not in ids for k in p['source']+p['copies']):
            raise ValueError('Dissolve the pattern before deleting members • فك التكرار قبل حذف عناصره')
        for k,g in zip(p['copies'],generate(geom,[ids[u] for u in p['source']],**p['params'])):
            i=ids[k]
            if signature(geom[i])!=signature(g):
                if any(i in (c.First,c.Second,c.Third) for c in s.Constraints):
                    raise ValueError('Edit the pattern source • عدّل أصل التكرار')
                geom[i]=g
                changed.append(i)
    if changed:
        s.Geometry=geom
        for p in data:p['copies']=[s.getGeometryId(ids[k]) for k in p['copies']]
        store(s,data)
        s.Document.recompute()

def apply(s,selected,params,old=None,dissolve=False):
    import sketch_ops as X
    data=groups(s)
    with M.transaction(s.Document,'Sketch pattern',s),X.preserve_labels(s):
        if old:
            data.remove(old)
            if dissolve:
                store(s,data)
                return
            ids=lookup(s)
            for i in sorted((ids[k] for k in old['copies']),reverse=True):s.delGeometry(i)
            ids=lookup(s)
            selected=[ids[k] for k in old['source']]
        if any(s.getConstruction(i) or any(s.getGeometryId(i) in p['source']+p['copies'] for p in data) for i in selected):
            raise ValueError('Choose independent profile geometry • اختار عناصر رسم مستقلة')
        geo=s.Geometry
        new=list(generate(geo,selected,**params))
        def key(g):
            if isinstance(g,Part.Circle):return ('circle',round(g.Location.x,6),round(g.Location.y,6),round(g.Radius,6))
            return signature(g)
        seen={key(g) for g in geo if isinstance(g,(Part.LineSegment,Part.Circle,Part.ArcOfCircle,Part.BSplineCurve))}
        for g in new:
            if key(g) in seen:raise ValueError('Duplicate geometry • فيه عناصر متطابقة، راجع المركز أو الخطوة')
            seen.add(key(g))
        indices=s.addGeometry(new,False)
        data.append(dict(source=[s.getGeometryId(i) for i in selected],
                         copies=[s.getGeometryId(i) for i in indices],params=params))
        store(s,data)
        X.check(s)
