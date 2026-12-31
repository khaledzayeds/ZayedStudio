"""Free placement of a linked component, prior to mating."""
import FreeCAD as A, Part
import model as M
import face_mate

V=A.Vector

def ours(o):return isinstance(getattr(o,'Proxy',None),Motion)
def fixed(o):return bool(getattr(o,'AssemblyFixed',False))

def check(o):
    if not o or 'Invalid' in o.State or not hasattr(o,'Shape') or len(o.Shape.Solids)!=1:
        raise ValueError('Select one solid • اختار قطعة واحدة')
    if face_mate.ours(o):
        raise ValueError('Edit the mate to reposition this part • عدّل علاقة التركيب لتحريك القطعة')

def pin(o,on):
    check(o)
    with M.transaction(o.Document,'Fix component' if on else 'Float component',o):
        if 'AssemblyFixed' not in o.PropertiesList:
            o.addProperty('App::PropertyBool','AssemblyFixed','Assembly')
        o.AssemblyFixed=on

def values(o):
    return [*o.Translation,*o.RotationXYZ] if ours(o) else [0.]*6

def shift(center,params):
    x,y,z,rx,ry,rz=params
    return A.Placement(V(x,y,z),A.Rotation(rz,ry,rx),center)

def transform(o,params):
    src=o.MoveSource if ours(o) else o
    return shift(src.Shape.BoundBox.Center,params)

class Motion:
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,o):
        src=o.MoveSource
        check(src)
        shape=Part.makeCompound([src.Shape]).childShapes()[0]
        shape.Placement=transform(o,values(o)).multiply(shape.Placement)
        o.Shape=shape
        o.Placement=shape.Placement

def validate(o):
    check(o)
    if fixed(o):raise ValueError('Float this part first • حرّر القطعة الأول')
    if not ours(o) and any(getattr(x,'MoveSource',None)==o or
            (face_mate.ours(x) and o in (x.MatePart[0],x.MateBase[0])) or
            (hasattr(x,'TabEdge') and o in (x.TabEdge[0],x.SlotFace[0])) for x in o.InList):
        raise ValueError('Part used by a joint or mate • راجع علاقات القطعة قبل التحريك')

def apply(o,params):
    validate(o)
    d=o.Document
    with M.transaction(d,'Move component'):
        if not ours(o):
            src=o
            o=d.addObject('Part::FeaturePython','ComponentMove')
            o.addProperty('App::PropertyLink','MoveSource','Assembly')
            for k in ('Translation','RotationXYZ'):
                o.addProperty('App::PropertyVector',k,'Assembly')
            o.MoveSource=src
            o.Label='Move · '+src.Label
            o.Proxy=Motion()
        o.Translation=V(*params[:3])
        o.RotationXYZ=V(*params[3:])
        d.recompute()
        check(o)
    return o
