"""Assembly-level references, rigid branches and linear removal checks."""
import math
import FreeCAD as A, Part
import model as M, component_motion as CM, face_mate as FM

V=A.Vector
def source(o):
    seen=set()
    while o and o.Name not in seen:
        seen.add(o.Name)
        if getattr(o,'LapSource',None):o=o.LapSource.LapParts[o.Side]
        elif FM.ours(o):o=o.MatePart[0]
        elif getattr(o,'MoveSource',None):o=o.MoveSource
        elif getattr(o,'ArraySource',None):o=o.ArraySource
        else:return o
    raise ValueError('Broken assembly reference')

def group(leader,followers,name):
    followers=list(followers)
    if not followers or len(set(o.Name for o in followers))!=len(followers):
        raise ValueError('Select other independent parts • اختر قطعًا مستقلة')
    for obj in followers:CM.can_link(leader,obj)
    with M.transaction(leader.Document,'Rigid subassembly'):
        nodes=[]
        for obj in followers:
            node=CM._follow(leader,obj)
            node.Label=name+' · '+obj.Label
            nodes.append(node)
        return nodes

def duplicate(shape,kind,axis,step,index):
    if axis not in range(3) or not math.isfinite(step):raise ValueError('Check pattern')
    direction=V(*[int(i==axis) for i in range(3)])
    if kind=='Mirror':return shape.mirror(direction*step,direction)
    result=Part.makeCompound([shape]).childShapes()[0]
    if kind=='Linear':
        if abs(step)<1e-6:raise ValueError('Use nonzero spacing')
        result.translate(direction*(step*index))
    elif kind=='Circular':
        if abs(step*index)%360<1e-6:raise ValueError('Repeated angular position')
        result.rotate(V(),direction,step*index)
    else:raise ValueError(kind)
    return result

class Copy:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        if 'Invalid' in o.ArraySource.State:raise ValueError('Invalid pattern source')
        shape=duplicate(o.ArraySource.Shape,o.ArrayMode,o.ArrayAxis,o.ArrayStep,o.ArrayIndex)
        o.Shape=shape
        o.Placement=shape.Placement

def ours(o):return isinstance(getattr(o,'Proxy',None),Copy)

def pattern(src,kind,axis,step,count):
    if not 2<=count<=128 or (kind=='Mirror' and count!=2):raise ValueError('Check count')
    if len(src.Shape.Solids)!=1:raise ValueError('Select one component')
    d=src.Document
    result=[]
    with M.transaction(d,'Component pattern'):
        for i in range(1,count):
            obj=d.addObject('Part::FeaturePython','AssemblyCopy')
            for tp,key,val in [('Link','Source',src),('String','Mode',kind),('Integer','Axis',axis),('Float','Step',step),('Integer','Index',i)]:
                obj.addProperty('App::Property'+tp,'Array'+key,'Assembly')
                setattr(obj,'Array'+key,val)
            obj.Label=kind+' · '+src.Label+' · '+str(i+1)
            obj.Proxy=Copy()
            result.append(obj)
        d.recompute()
        if any('Invalid' in obj.State or len(obj.Shape.Solids)!=1 for obj in result):
            raise ValueError('Invalid pattern')
    return result

def path(moving,objects,axis,distance,step):
    """Sample translation from seated to withdrawn. Do not certify continuous clearance."""
    if distance<=0 or step<=0 or axis.Length<1e-8:raise ValueError('Check direction and travel')
    count=math.ceil(distance/step)
    if count>1000:raise ValueError('Use at most 1000 intervals')
    if any('Invalid' in o.State for o in objects):raise ValueError('Repair invalid components first')
    obstacles=[(o,o.Shape) for o in objects if o!=moving and o.Shape.Solids]
    for i in range(count+1):
        pos=distance*i/count
        shape=Part.makeCompound([moving.Shape]).childShapes()[0]
        shape.translate(axis*(pos/axis.Length))
        hits=[]
        for obj,other in obstacles:
            if not shape.BoundBox.intersect(other.BoundBox):continue
            common=shape.common(other)
            if common.isNull() or not common.isValid():raise ValueError('Intersection failed')
            if sum(abs(s.Volume) for s in common.Solids)>1e-6:hits.append(obj.Label)
        yield pos,hits
        if hits:return

def lap_shapes(parts,axis,clearance,reverse):
    """Opposed open-ended notches for a rectangular crossing on a world axis."""
    a,b=parts
    if a==b or a.Document!=b.Document or axis not in range(3) or clearance<0:
        raise ValueError('Select two intersecting boards')
    solids=[o.Shape for o in parts]
    if any(len(s.Solids)!=1 for s in solids):raise ValueError('Choose single solids')
    common=solids[0].common(solids[1])
    if len(common.Solids)!=1:raise ValueError('One crossing required • مطلوب تقاطع واحد')
    box=common.BoundBox
    lo=[box.XMin,box.YMin,box.ZMin]
    hi=[box.XMax,box.YMax,box.ZMax]
    if abs(math.prod(y-x for x,y in zip(lo,hi))-common.Volume)>1e-5:
        raise ValueError('Crossing must be rectangular and axis aligned')
    mid=(lo[axis]+hi[axis])/2
    results=[]
    for i,s in enumerate(solids):
        bb=s.BoundBox
        low,high=list(lo),list(hi)
        spans=[bb.XLength,bb.YLength,bb.ZLength]
        thin=min(range(3),key=lambda j:spans[j])
        if thin==axis or abs(spans[thin]-hi[thin]+lo[thin])>1e-5:
            raise ValueError('Choose the common height axis • اختر محور الارتفاع المشترك')
        across=3-axis-thin
        if spans[across]<=hi[across]-lo[across]+clearance:raise ValueError('Not a crossing')
        low[thin]-=.1
        high[thin]+=.1
        low[across]-=clearance/2
        high[across]+=clearance/2
        if bool(i)==reverse:
            low[axis]=mid
            high[axis]=[bb.XMax,bb.YMax,bb.ZMax][axis]+.1
        else:
            high[axis]=mid
            low[axis]=[bb.XMin,bb.YMin,bb.ZMin][axis]-.1
        tool=Part.makeBox(*[y-x for x,y in zip(low,high)],V(*low))
        result=s.cut(tool).removeSplitter()
        if len(result.Solids)!=1 or not result.isValid():raise ValueError('Notch splits the part')
        results.append(result.Solids[0])
    if results[0].common(results[1]).Volume>1e-6:raise ValueError('Remaining interference')
    return results

class Lap:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        o.Shape=Part.makeCompound(lap_shapes(o.LapParts,o.SplitAxis,o.LapClearance,o.ReverseLap))

class LapResult:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        o.Shape=o.LapSource.Shape.Solids[o.Side]

def lap(parts,axis=2,clearance=0.,reverse=False,edit=None):
    lap_shapes(parts,axis,clearance,reverse)
    d=parts[0].Document
    with M.transaction(d,'Cross lap'):
        obj=edit
        if not obj:
            obj=d.addObject('Part::FeaturePython','CrossLap')
            obj.addProperty('App::PropertyLinkList','LapParts','Joint')
            obj.addProperty('App::PropertyInteger','SplitAxis','Joint')
            obj.addProperty('App::PropertyFloat','LapClearance','Joint')
            obj.addProperty('App::PropertyBool','ReverseLap','Joint')
            obj.LapParts=parts
            obj.Proxy=Lap()
            obj.Visibility=False
            for i,part in enumerate(parts):
                out=d.addObject('Part::FeaturePython','LapResult')
                out.Label='Lap · '+part.Label
                out.addProperty('App::PropertyLink','LapSource','Joint').LapSource=obj
                out.addProperty('App::PropertyInteger','Side','Joint').Side=i
                out.Proxy=LapResult()
        obj.SplitAxis=axis
        obj.LapClearance=clearance
        obj.ReverseLap=reverse
        d.recompute()
        if 'Invalid' in obj.State:raise ValueError(obj.getStatusString())
    return obj
