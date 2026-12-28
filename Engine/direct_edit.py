"""Safe sketch interaction independent of the view."""
import json, math
import FreeCAD as A
import model as M, sketch_chain as K, sketch_ops as X
COLORS={'fixed':'#4be2ac','free':'#59b9ff','error':'#ff6868'}
def state(s):
    if ('Invalid' in s.State or s.DoF<0 or s.ConflictingConstraints or s.RedundantConstraints or s.MalformedConstraints):
        return 'error'
    return 'fixed' if s.GeometryCount and s.FullyConstrained and s.DoF==0 else 'free'

def slots(s):
    try:
        data=json.loads(getattr(s,'StudioLabels','{}'))
        return {k:(float(v[0]),float(v[1])) for k,v in data.items() if all(math.isfinite(float(n)) and abs(float(n))<50000 for n in v)}
    except (IndexError,TypeError,ValueError,AttributeError):return {}

def place(s,offsets):
    with M.transaction(s.Document,'Dimension position'):
        if 'StudioLabels' not in s.PropertiesList:
            s.addProperty('App::PropertyString','StudioLabels','Zayed Studio')
        s.StudioLabels=json.dumps(offsets,separators=(',',':'))

def dimension(s,key,n):
    if key>=0:return K.dimension(s,key,n)
    j=-key-1
    c=s.Constraints[j]
    angle=c.Type=='Angle'
    if not s.getDriving(j) or any(k in ('Constraints[%d]'%j,'Constraints.'+c.Name) for k,x in s.ExpressionEngine):
        raise ValueError('Read only dimension • البعد مربوط بمعادلة')
    if n<=0 or (angle and n>=180):raise ValueError('Check value • راجع المقاس')
    with M.transaction(s.Document,'Edit dimension'):
        s.setDatum(j,math.copysign(math.radians(n) if angle else n,c.Value))
        X.check(s)

class Drag:
    def __init__(self,s,i,j):
        if state(s)!='free':raise ValueError('Sketch is locked • الاسكتش مقيد')
        self.s=s;self.i=i;self.j=j
        self.d=s.Document
        self.before=s.getPoint(i,j)
        self.closed=False
        self.d.openTransaction('Zayed • Drag point')
    def move(self,x,y):
        self.s.moveGeometry(self.i,self.j,A.Vector(x,y,0),False)
        return self.s.getPoint(self.i,self.j)
    def cancel(self):
        if not self.closed:
            self.d.abortTransaction();self.closed=True;self.d.recompute()
    def finish(self):
        try:
            if (self.s.getPoint(self.i,self.j)-self.before).Length<1e-6:
                self.cancel()
                return False
            X.check(self.s)
            self.d.commitTransaction();self.closed=True
            return True
        except Exception:
            self.cancel()
            raise
