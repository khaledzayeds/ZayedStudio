"""Independent PartDesign bodies and persistent native Part booleans."""
import model as M
import wood
import FreeCAD as A
import body_pattern as P

OPS={'Union':'Part::Fuse','Subtract':'Part::Cut','Intersect':'Part::Common'}

def operands(d):
    used={x.Name for o in d.Objects if M.boolean(o)
          for x in ((o.Base,) if getattr(o,'KeepTool',False) else (o.Base,o.Tool)) if x}
    for o in d.Objects:
        if getattr(o,'MoveSource',None):
            used.add(o.MoveSource.Name)
            parent=M.owner(o.MoveSource)
            if parent:used.add(parent.Name)
        for part in getattr(o,'LapParts',()):
            used.add(part.Name)
            if M.owner(part):used.add(M.owner(part).Name)
        if hasattr(o,'TabEdge'):
            for ref in (o.TabEdge,o.SlotFace):
                if ref:
                    used.add(ref[0].Name)
                    parent=M.owner(ref[0])
                    if parent:used.add(parent.Name)
        if getattr(o,'MatePart',None):
            mobile=o.MatePart[0]
            used.add(mobile.Name)
            body=M.owner(mobile)
            if body:used.add(body.Name)
    return used|{o.Source.Name for o in d.Objects if P.ours(o) and o.PatternKind!='Instance' and o.Source}

def available(d):
    import zayed_forms as F
    used=operands(d)
    return [o for o in d.Objects if (o.TypeId==M.BODY or M.boolean(o) or P.ours(o) or F.ours(o)
            or hasattr(o,'JointSource') or getattr(o,'InsertedSolid',False) or (getattr(o,'VectorProfile',None) and o.Visibility))
            and o.Name not in used and not o.Shape.isNull() and o.Shape.Solids]

def new(d):
    if d.getObject('AssemblyData') or d.getObject('BoxParameters') or d.getObject('SheetBend') or any(wood.tagged(o) for o in d.Objects):
        raise ValueError('Use a regular part • افتح ملف قطعة عادي')
    if any(not M.features(b) for b in M.bodies(d)):
        raise ValueError('Extrude the empty body first • اعمل بثق للجسم الفاضي الأول')
    with M.transaction(d,'New Body'):
        b=d.addObject(M.BODY,'Body')
        b.Label='Body '+str(len(M.bodies(d)))
        b.Visibility=True
    return b

def preview(op,a,b):
    if op=='Slot':op='Subtract'
    if not a or not b or a==b:raise ValueError('Select two different bodies • اختار جسمين مختلفين')
    x,y=a.Shape,b.Shape
    shape={'Union':x.fuse,'Subtract':x.cut,'Intersect':x.common}[op](y)
    if shape.isNull() or not shape.Solids or not shape.isValid() or shape.Volume<1e-7:
        raise ValueError('No valid solid • راجع التقاطع')
    if op=='Subtract' and abs(shape.Volume-x.Volume)<1e-7:
        raise ValueError('Tool misses target • مفيش تداخل')
    return shape

class CompoundBoolean:
    """Use the same whole compound as the preview, including every instance."""
    def dumps(self):return None
    def loads(self,state):pass
    def execute(self,obj):
        obj.Shape=preview(obj.StudioBoolean,obj.Base,obj.Tool)

def combine(op,a,b):
    d=a.Document
    if a not in available(d) or b not in available(d):raise ValueError('Select available bodies • اختار جسمين متاحين')
    expected=preview(op,a,b)
    with M.transaction(d,op):
        if any(len(src.Shape.Solids)>1 or P.ours(src) or hasattr(src,'StudioBoolean') for src in (a,b)):
            obj=d.addObject('Part::FeaturePython',op)
            obj.addProperty('App::PropertyString','StudioBoolean','Studio')
            obj.StudioBoolean=op
            obj.setEditorMode('StudioBoolean',1)
            for key in ('Base','Tool'):obj.addProperty('App::PropertyLink',key,'Studio')
            obj.Proxy=CompoundBoolean()
        else:
            obj=d.addObject(OPS['Subtract' if op=='Slot' else op],op)
            obj.Refine=True
        if op=='Slot':
            obj.addProperty('App::PropertyBool','KeepTool','Joint')
            obj.KeepTool=True
            obj.Label='Slot · '+a.Label+' ← '+b.Label
        obj.Base=a
        obj.Tool=b
        d.recompute()
        if obj.Shape.isNull() or abs(obj.Shape.Volume-expected.Volume)>max(.0001,expected.Volume*1e-7):
            raise ValueError('Invalid boolean • العملية غير صالحة')
        a.Visibility=False
        if op!='Slot':b.Visibility=False
        obj.Visibility=True
    return obj
