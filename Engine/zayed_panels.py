"""FreeCAD 26.3 adapter. All source dimensions live on one VarSet."""
from pathlib import Path
import FreeCAD as App
import Part
from Core.fingers import NAMES,outline,laser_path

def sizes(p):
    return tuple(float(getattr(p,k).Value) for k in ('Width','Depth','Height','Thickness'))

class FingerPanel:
    def __init__(self,obj,p,i):
        obj.addProperty('App::PropertyLink','Parameters','Zayed')
        obj.Parameters=p
        obj.addProperty('App::PropertyInteger','PanelIndex','Zayed')
        obj.PanelIndex=i
        for k in ('PanelIndex','Parameters','Placement'):obj.setEditorMode(k,1)
        obj.Proxy=self
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,obj):
        i=obj.PanelIndex
        axis=i//2
        vals=sizes(obj.Parameters)
        t=vals[-1]
        pts=outline(i,*vals)
        def world(x,y):
            coords=[x,y]
            coords.insert(axis,vals[axis]-t if i%2 else 0.)
            return App.Vector(*coords)
        poly=Part.makePolygon([world(*p) for p in pts+[pts[0]]])
        vec=[0.,0.,0.]
        vec[axis]=t
        obj.Shape=Part.Face(poly).extrude(App.Vector(*vec))

def create():
    doc=App.newDocument('ZayedBox')
    p=doc.addObject('App::VarSet','BoxParameters')
    p.Label='Box parameters'
    for k,n in [('Width',200),('Thickness',3),('Kerf',.15),('Depth',120),('Height',90)]:
        p.addProperty('App::PropertyLength',k,'Box' if k not in ('Depth','Height') else 'Fixed')
        setattr(p,k,n)
        if k in ('Height','Depth'):p.setEditorMode(k,1)
    for i,name in enumerate(NAMES):
        o=doc.addObject('Part::FeaturePython',name)
        FingerPanel(o,p,i)
        if App.GuiUp:
            o.ViewObject.Proxy=0
            o.ViewObject.ShapeColor=[(.85,.61,.32),(.95,.76,.47),(.98,.84,.56)][i//2]
    doc.recompute()
    return doc

def panels(doc):
    p=doc.BoxParameters
    doc.recompute()
    for i,name in enumerate(NAMES):
        obj=doc.getObject(name)
        if obj.Parameters!=p or obj.PanelIndex!=i or not isinstance(obj.Proxy,FingerPanel) or 'Invalid' in obj.State or obj.Shape.isNull() or len(obj.Shape.Solids)!=1 or not obj.Shape.isValid():
            raise ValueError('Invalid or disconnected panel '+name)
        yield obj

def contours(doc):
    p=doc.BoxParameters
    dims=sizes(p)
    t=dims[3]
    kerf=p.Kerf.Value
    if not 0<=kerf<min(t,min(d/n for d,n in zip(dims,(11,7,5)))-t):
        raise ValueError('Kerf out of range')
    for obj in panels(doc):
        a=obj.PanelIndex//2
        face=max(obj.Shape.Faces,key=lambda f:f.Area)
        uv=[j for j in range(3) if j!=a]
        coords=[tuple(v.Point[j] for j in uv) for v in face.OuterWire.OrderedVertexes]
        def area(r):return sum(x*Y-y*X for (x,y),(X,Y) in zip(r,r[1:]+r[:1]))/2
        if area(coords)<0:coords.reverse()
        if abs(area(coords)*t-obj.Shape.Volume)>1e-5 or len(face.Wires)!=1:raise ValueError(obj.Name+' cross-section')
        path=laser_path(coords,kerf)
        yield obj.Name,path

def export(doc,filename):
    # Six individual 1:1 outlines, fixed inspection strip with 20 mm gaps.
    write_paths(list(contours(doc)),filename)

def write_paths(paths,filename,shared=False,open_count=0):
    data=[]
    def put(code,v):
        if isinstance(v,float):v=format(v,'.9f')
        data.extend([str(code),str(v)])
    put(0,'SECTION');put(2,'HEADER')
    for name,code,val in [('$ACADVER',1,'AC1015'),('$INSUNITS',70,4),('$MEASUREMENT',70,1)]:
        put(9,name);put(code,val)
    put(0,'ENDSEC');put(0,'SECTION');put(2,'TABLES')
    layers=list(dict.fromkeys(['0']+[name for name,path in paths]))
    put(0,'TABLE');put(2,'LAYER');put(5,'A');put(100,'AcDbSymbolTable');put(70,len(layers))
    for i,n in enumerate(layers):
        put(0,'LAYER');put(5,format(20+i,'X'));put(330,'A');put(100,'AcDbSymbolTableRecord');put(100,'AcDbLayerTableRecord')
        put(2,n);put(70,0);put(62,7);put(6,'CONTINUOUS')
    put(0,'ENDTAB');put(0,'ENDSEC');put(0,'SECTION');put(2,'ENTITIES')
    cursor=0.
    for i,(name,path) in enumerate(paths):
        x0=min(x for x,y in path);y0=min(y for x,y in path)
        if shared:x0=y0=cursor=0.
        put(0,'LWPOLYLINE');put(5,format(256+i,'X'));put(100,'AcDbEntity');put(8,name)
        put(100,'AcDbPolyline');put(90,len(path));put(70,0 if i<open_count else 1)
        for x,y in path:put(10,x-x0+cursor);put(20,y-y0)
        cursor+=max(x for x,y in path)-x0+20.
    put(0,'ENDSEC');put(0,'EOF')
    Path(filename).write_bytes(('\r\n'.join(data)+'\r\n').encode('ascii'))
