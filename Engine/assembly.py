import json,math
from itertools import combinations
import FreeCAD as A, Part
import model as M,wood,zayed_panels
from Core.joinery import plan,key,types

FIELDS=('Width','Depth','Height','Thickness','Pitch','Kerf')
DEFAULT=(360,180,260,6,22,.2)

def root(d):return d.getObject('AssemblyData')
def parts(d):return [o for o in d.Objects if isinstance(getattr(o,'Proxy',None),Panel)]
def config(p):return json.loads(p.Layout)
def values(p):return [getattr(p,k).Value for k in FIELDS]
def specs(data):return {n:v[:2] for n,v in data['boards'].items()}

def compute(data,vals):
    w,d,h,t,pitch,kerf=vals
    if not 0<=kerf<t or pitch<.1 or max(w,d,h)/pitch>400:
        raise ValueError('Check pitch and kerf • راجع خطوة الأسنان وعرض القطع')
    return plan([w,d,h],t,pitch,specs(data),data['joints'])

class Panel:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        p=o.Assembly
        vals=values(p)
        data=config(p)
        pos,cuts=compute(data,vals)
        name=o.Name
        o.Shape=panel_shape(data,vals,name,pos,cuts)

def panel_shape(data,vals,name,pos,cuts):
    i=data['boards'][name][0]
    size=vals[:3]
    t=size[i]=vals[3]
    base=[0.,0.,0.]
    base[i]=pos[name]
    shape=Part.makeBox(*size,A.Vector(*base))
    tools=[]
    for j,x,k,lo,hi in cuts[name]:
        dims=[0.,0.,0.]
        at=base.copy()
        at[i]-=1
        dims[i]=t+2
        at[j]=x
        dims[j]=t
        at[k]=lo
        dims[k]=hi-lo
        tools.append(Part.makeBox(*dims,A.Vector(*at)))
    if tools:shape=shape.cut(tools).removeSplitter()
    if len(shape.Solids)!=1 or not shape.isValid():raise ValueError('Disconnected panel')
    return shape.Solids[0]

def sync_joints(data,joins=None):
    boards=data["boards"]
    old=data['joints']
    old.update(joins or {})
    data['joints']={}
    for a,b in combinations(boards,2):
        if boards[a][0]==boards[b][0]:continue
        choices=types(boards[a],boards[b])
        k=key(a,b)
        data['joints'][k]=old[k] if old.get(k) in choices else choices[0]


def create():
    d=A.newDocument('PanelAssembly')
    p=d.addObject('App::VarSet','AssemblyData')
    p.Label='Assembly'
    for k,v in zip(FIELDS,DEFAULT):
        p.addProperty('App::PropertyLength',k,'Design')
        setattr(p,k,v)
    p.addProperty('App::PropertyString','Layout','Design')
    p.Layout=json.dumps(dict(boards={},joints={}))
    d.recompute()
    return d

def validate(d):
    for o in parts(d):
        if 'Invalid' in o.State or o.Shape.isNull() or len(o.Shape.Solids)!=1:
            raise ValueError(o.Label+' • Check joint spacing • راجع مسافات الوصلات')

def update(d,vals=None,target=None,panel=None,joins=None,remove=False):
    p=root(d)
    data=config(p)
    boards=data['boards']
    with M.transaction(d,'Panel assembly'):
        if remove:
            del boards[target.Name]
            d.removeObject(target.Name)
            target=None
        elif panel:
            axis,pct,label=panel
            if not target:
                target=d.addObject('Part::FeaturePython','Board')
                target.addProperty('App::PropertyLink','Assembly','Design')
                target.Assembly=p
                target.Proxy=Panel()
            target.Label=label.strip() or target.Name
            boards[target.Name]=[axis,pct,target.Label]
        sync_joints(data,joins)
        compute(data,vals or values(p))
        if vals:
            for k,v in zip(FIELDS,vals):setattr(p,k,v)
        p.Layout=json.dumps(data,ensure_ascii=False)
        d.recompute()
        validate(d)
    return target or p

def export(d,path):
    validate(d)
    p=root(d)
    data=config(p)
    loops=[]
    cursor=0
    for o in parts(d):
        axis=data['boards'][o.Name][0]
        axes=[i for i in range(3) if i!=axis]
        faces=[f for f in o.Shape.Faces if f.normalAt(0,0)[axis]>.99999]
        if len(faces)!=1:raise ValueError('Check plate • راجع اللوح')
        f=faces[0]
        paths=[]
        for wire in sorted(f.Wires,key=lambda w:w.isSame(f.OuterWire)):
            sign=1 if wire.isSame(f.OuterWire) else -1
            offset=wood.offset(wire,sign*p.Kerf.Value/2)
            pts=[(v.Point[axes[0]],v.Point[axes[1]]) for v in offset.OrderedVertexes]
            paths.append(pts)
        left=min(x for x,y in paths[-1])
        bottom=min(y for x,y in paths[-1])
        for pts in paths:loops.append((o.Name,[(x-left+cursor,y-bottom) for x,y in pts]))
        cursor+=max(x for x,y in paths[-1])-left+12
    if not loops:raise ValueError('Add a panel • أضف لوح')
    zayed_panels.write_paths(loops,path,shared=True)
