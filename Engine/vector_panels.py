"""Split a cutting drawing into editable vector sketches with individual frames."""
import json
import FreeCAD as A
import vector_sketch as V
import model as M
from Core import vector_art


def read(path):
    data=vector_art.read(path,preserve_scores=True)
    marks=[]
    cuts=[]
    for row in data['paths']:
        label=row['label'].lower()
        opened=row['points'][0]!=row['points'][-1]
        if opened and ('cut' in label or 'قص' in label):
            raise ValueError('Open CUT path • مسار القص مفتوح')
        if opened or vector_art.score_label(label):
            marks.append(row)
        else:cuts.append(row)
    data['paths']=cuts
    polys=V.classify(data)
    if len(polys)!=len(data['paths']):
        raise ValueError('Only closed cut paths • اختار مسارات قص مغلقة فقط')
    from shapely.strtree import STRtree
    bounds=[p.boundary for p in polys.values()]
    tree=STRtree(bounds)
    for i,line in enumerate(bounds):
        if any(j!=i for j in tree.query(line,predicate='intersects')):
            raise ValueError('Contours touch or cross • المسارات متلامسة أو متقاطعة')
    data['selected']=list(polys)
    parts=[]
    regions=list(V.parts(V.region(data)))
    for poly in regions:
        a,b,c,d=poly.bounds
        w,h=c-a,d-b
        x,y=(a+c)/2,(b+d)/2
        paths=[]
        for ring in (poly.exterior,*poly.interiors):
            paths.append(dict(label='CUT',op='Cut',points=[((u-x)/w,(v-y)/h) for u,v in ring.coords]))
        part=dict(data,paths=paths,scores=[],selected=list(range(len(paths))),width=w,height=h,x=x,y=y)
        parts.append(part)
    if marks:
        from shapely.geometry import LineString
        # Curve flattening uses a 0.035 mm chord tolerance. Keep original points.
        tree=STRtree([p.buffer(.05) for p in regions])
        for i,row in enumerate(marks,1):
            pts=[(u*data['width'],v*data['height']) for u,v in row['points']]
            owners=tree.query(LineString(pts),predicate='covered_by')
            if len(owners)!=1:
                raise ValueError(f'Score {i} needs exactly one panel • راجع مسار التحزيز رقم {i}')
            p=parts[owners[0]]
            p['scores'].append(dict(op='Engrave',label=row['label'],points=[
                ((x-p['x'])/p['width'],(y-p['y'])/p['height']) for x,y in pts]))
    return sorted(parts,key=lambda p:(round(p['x'],4),round(p['y'],4)))

def scores(data):
    import artwork
    return [pts for _,pts in artwork.paths(dict(data,paths=data.get('scores',[])))]

def marked_face(obj):
    s=getattr(obj,'VectorProfile',None)
    if not s or not hasattr(s,'PlaneOffset'):return None
    data=json.loads(s.VectorData)
    if not data.get('scores'):return None
    f=V.frame(s)
    f.Base=f.multVec(A.Vector(0,0,obj.Depth.Value))
    return f,scores(data)


def position(data,plane,point,angle):
    local=M.plane_frame(plane).inverse().multVec(A.Vector(*point))
    return dict(data,x=local.x,y=local.y,angle=angle),local.z


def make(doc,rows,thickness,wood):
    result=[]
    with M.transaction(doc,'Panels from drawing'):
        for data,label,plane,point,angle in rows:
            profile,z=position(data,plane,point,angle)
            sketch=V.save(doc,profile,plane,batch=True)
            sketch.addProperty('App::PropertyFloat','PlaneOffset','Vector')
            sketch.PlaneOffset=z
            sketch.Label=label+' · Sketch'
            obj=V.apply(sketch,False,thickness,batch=True)
            obj.Label=label+' · Extrude'
            if wood:
                obj.addProperty('App::PropertyString','LaserStock','Component')
                obj.LaserStock='Birch'
            result.append(obj)
        doc.recompute()
        if any('Invalid' in o.State or len(o.Shape.Solids)!=1 for o in result):
            raise ValueError('Invalid panel • راجع الألواح')
    return result


def relocate(sketch,plane,point,angle,tilt=None):
    data,z=position(json.loads(sketch.VectorData),plane,point,angle)
    if tilt is not None:data['tilt']=tilt
    with M.transaction(sketch.Document,'Panel placement'):
        sketch.VectorPlane=plane
        sketch.PlaneOffset=z
        sketch.VectorData=json.dumps(data,allow_nan=False)
        sketch.Document.recompute()
