"""Viewport measurements in display coordinates. No geometry is added to the project."""
import math
from part_refs import sketch_pose
import vtkmodules.vtkRenderingFreeType
from vtkmodules.vtkRenderingCore import vtkTextActor,vtkActor2D,vtkPolyDataMapper2D
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkPolyData,vtkCellArray
import Part
import direct_edit as E
import sketch_chain as K
import sketch_ops
import sketch_shapes as SS

def fmt(n):return ('%.3f'%n).rstrip('0').rstrip('.')
def vec(a,b):return (b[0]-a[0],b[1]-a[1])
def plus(p,d,k=1):return (p[0]+d[0]*k,p[1]+d[1]*k)
def unit(d):
    length=max(.0001,math.hypot(*d))
    return (d[0]/length,d[1]/length)
def normal(d):return -d[1],d[0]

class Notes:
    def __init__(self,v):
        self.v=v;self.items=[];self.actors=[];self.labels=[];self.enabled=True;self.sketch=None;self.points=[];self.offsets={};self.paths=[];self.anchors={};self.handles=[];self.status='free'
    def remove(self):
        for a in self.actors:self.v.r.RemoveViewProp(a)
        self.actors=[];self.labels=[]
    def set(self,s=None,preview=None):
        self.selected={}
        self.selection=None;self.marks=[];self.errors=[];self.badges=[];self.construction=set()
        self.remove();self.items=[];self.points=[];self.paths=[];self.handles=[];self.sketch=s
        self.controls={}
        if s is None:return
        linked=self.linked=SS.copies(s)
        self.free=set()
        if E.state(s)=='free':
            getter=getattr(s,'getGeometryWithDependentParameters',None)
            if getter:self.free={i for i,_ in getter() if i>=0}
            if not self.free:self.free=set(range(s.GeometryCount))
        self.opposites=set()
        for c in s.Constraints:
            if c.Name.rstrip('0123456789')=='Width' and c.First>=0:
                start=c.First
                if start+3<s.GeometryCount and all(isinstance(g,Part.LineSegment) for g in s.Geometry[start:start+4]):
                    self.opposites.update((start+2,start+3))
        self.offsets=E.slots(s);self.status=E.state(s)
        self.owner,self.frame=sketch_pose(s)
        if preview is not None:self.frame=preview.multiply(self.frame)
        def world(p):return tuple(self.frame.multVec(p))
        for i,g in enumerate(s.Geometry):
            if s.getConstruction(i):self.construction.add(i)
            if isinstance(g,Part.BSplineCurve):
                path=[world(p) for p in g.toShape().discretize(Deflection=.06)]
                self.paths.append(path)
                self.items.append((i,'curve',path[0],path[-1],'',None))
                if i not in linked:self.controls[i]=[world(p) for p in g.getPoles()]
                continue
            if not isinstance(g,(Part.LineSegment,Part.ArcOfCircle,Part.Circle)):continue
            k,val,idx=K.measure(s,i)
            ids=(1,2,3) if isinstance(g,Part.ArcOfCircle) else (3,) if isinstance(g,Part.Circle) else (1,2)
            if i not in linked:
                for j in ids:self.points.append((i,j,world(s.getPoint(i,j))))
            path=g.toShape().discretize(Deflection=.06)
            self.paths.append([world(p) for p in path])
            if isinstance(g,Part.LineSegment):
                self.items.append((i,'line',world(g.StartPoint),world(g.EndPoint),fmt(val),idx))
            else:
                arc=isinstance(g,Part.ArcOfCircle)
                p=g.value((g.FirstParameter+g.LastParameter)*.5 if arc else .7)
                self.items.append((i,'radial',world(g.Center),world(p),('R' if arc else 'Ø')+fmt(val),idx))
        for j,c in enumerate(s.Constraints):
            symbols={'Horizontal':'H','Vertical':'V','Coincident':'C','Equal':'=','Tangent':'T','Parallel':'//','Perpendicular':'L','Block':'F','Symmetric':'S'}
            if c.Type=='Distance' and c.Name.startswith(('NormalGap','EdgeLeft','EdgeRight','EdgeBottom','EdgeTop')):
                p,q=sketch_ops.projection(s,c.First,c.FirstPos,c.Second)
                kind='edge' if c.Name.startswith('Edge') else 'gap'
                self.items.append((-j-1,kind,world(p),world(q),fmt(c.Value),j))
            if c.Type in symbols and c.First>=0:
                g=s.Geometry[c.First]
                symbol=symbols[c.Type]
                if c.Type=='Coincident' and c.FirstPos==c.SecondPos==3:symbol='O'
                pt=s.getPoint(c.First,c.FirstPos) if c.FirstPos in (1,2,3) else g.value((g.FirstParameter+g.LastParameter)*.5)
                self.marks.append((j,symbol,world(pt)))
            if c.Name.startswith('Gap') and c.Type=='Distance':
                self.items.append((-j-1,'gap',world(s.getPoint(c.First,c.FirstPos)),world(s.getPoint(c.Second,c.SecondPos)),fmt(c.Value),j))
            if c.Name.startswith('Angle') and c.Type=='Angle' and c.Second>=0:
                a,b=s.Geometry[c.First],s.Geometry[c.Second]
                self.items.append((-j-1,'angle',world((a.StartPoint+a.EndPoint)*.5),world((b.StartPoint+b.EndPoint)*.5),fmt(abs(math.degrees(c.Value)))+'°',j))
    def project(self,p):
        r=self.v.r;r.SetWorldPoint(*p,1);r.WorldToDisplay()
        return r.GetDisplayPoint()[:2]
    def hit(self,p):
        x,y=self.v.xy(p)
        return next((i for i,u,v,w in self.labels if abs(u-x)<=w and abs(v-y)<=13 and i>=0),None)
    def label_at(self,p):
        x,y=self.v.xy(p)
        return next((i for i,u,v,w in self.labels if abs(u-x)<=w and abs(v-y)<=13),None)
    def handle_at(self,p):
        xy=self.v.xy(p)
        if not self.handles:return None
        h=min(self.handles,key=lambda h:math.dist(h[2],xy))
        radius=9
        if h[1]==3:
            point=next((b for i,kind,a,b,_,_ in self.items if i==h[0] and kind=='radial'),None)
            if point:radius=min(radius,math.dist(h[2],self.project(point))*.52)
        return h[:2] if math.dist(h[2],xy)<radius else None
    def poly(self,lines,rgb,width):
        pts=vtkPoints();cells=vtkCellArray()
        for path in lines:
            cells.InsertNextCell(len(path))
            for x,y in path:cells.InsertCellPoint(pts.InsertNextPoint(x,y,0))
        pd=vtkPolyData();pd.SetPoints(pts);pd.SetLines(cells)
        mapper=vtkPolyDataMapper2D();mapper.SetInputData(pd)
        stroke=vtkActor2D();stroke.SetMapper(mapper);stroke.PickableOff()
        stroke.GetProperty().SetColor(*rgb);stroke.GetProperty().SetLineWidth(width)
        self.actors.append(stroke);self.v.r.AddViewProp(stroke)
    def select(self,pos):
        x,y=self.v.xy(pos)
        self.selection=None
        for i,u,v in self.badges:
            if abs(x-u)<10 and abs(y-v)<10:self.selection=('Constraint',i);break
        best=7
        if not self.selection:
            for item,path in zip(self.items,self.paths):
                p=self.project(path[0])
                for point in path[1:]:
                    q=self.project(point)
                    dx,dy=vec(p,q)
                    t=max(0,min(1,((x-p[0])*dx+(y-p[1])*dy)/max(1e-10,dx*dx+dy*dy)))
                    err=math.dist((x,y),plus(p,(dx,dy),t))
                    if err<best:best=err;self.selection=('Geometry',item[0])
                    p=q
        self.v.draw()
        return self.selection

    def symbols(self):
        for j,label,pt in self.marks:
            a,b=self.project(pt)
            width,height=self.v.GetRenderWindow().GetSize()
            if not (0<=a<=width and 0<=b<=height):continue
            def positions():
                for r in (14,35,56):
                    for dx,dy in ((1,1),(-1,1),(1,-1),(-1,-1),(0,1),(0,-1),(1,0),(-1,0)):
                        x,y=a+dx*r,b+dy*r
                        if not (12<x<width-12 and 11<y<height-11):continue
                        if any(abs(x-u)<22 and abs(y-v)<21 for _,u,v in self.badges):continue
                        if any(abs(x-u)<w+12 and abs(y-v)<24 for _,u,v,w in self.labels):continue
                        if any(abs(x-u)<12 and abs(y-v)<12 for _,_,(u,v) in self.handles):continue
                        yield x,y
            point=next(positions(),None)
            if point is None:continue
            x,y=point
            self.badges.append((j,x,y))
            text=vtkTextActor();text.SetInput(' '+label+' ')
            t=text.GetTextProperty();t.SetFontSize(13 if self.selection==('Constraint',j) else 11);t.BoldOn()
            t.SetJustificationToCentered();t.SetVerticalJustificationToCentered()
            t.SetColor(1,1,1)
            t.SetBackgroundColor(*((.86,.34,.05) if self.selection==('Constraint',j) else (.07,.38,.45)))
            t.SetBackgroundOpacity(1)
            text.SetDisplayPosition(round(x),round(y));text.PickableOff()
            self.actors.append(text);self.v.r.AddViewProp(text)
        for pt in self.errors:
            x,y=self.project(pt)
            self.poly([[(x-8,y-8),(x+8,y+8)],[(x-8,y+8),(x+8,y-8)]],(1,.14,.18),4)

    def orient(self,pos):
        x,y=self.v.xy(pos)
        for name,polygon in getattr(self,'cube',[]):
            turns=[(b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) for a,b in zip(polygon,polygon[1:])]
            if min(turns)>=0 or max(turns)<=0:
                self.v.view(name)
                return True
        return False

    def orientation(self):
        self.cube=[]
        w,h=self.v.GetRenderWindow().GetSize()
        if self.v.mode or min(w,h)<210:return
        mat=self.v.cam.GetViewTransformMatrix()
        # Camera-relative axis marker stays clear of selectable geometry.
        for axis,rgb in enumerate(((.82,.09,.08),(.03,.51,.14),(.07,.22,.83))):
            u,v=mat.GetElement(0,axis),mat.GetElement(1,axis)
            if abs(u)+abs(v)<.08:continue
            x,y=43+28*u,54+28*v
            self.poly([[(43,54),(x,y)],[(x-5*u+2*v,y-5*v-2*u),(x,y),(x-5*u-2*v,y-5*v+2*u)]],rgb,1.8)
            text=vtkTextActor();text.SetInput('XYZ'[axis])
            text.GetTextProperty().SetFontSize(10)
            text.GetTextProperty().SetColor(*rgb)
            text.SetDisplayPosition(round(x+7*u-3),round(y+7*v-4))
            text.PickableOff();self.actors.append(text);self.v.r.AddViewProp(text)
        def project(pt):
            u,v=[sum(mat.GetElement(i,j)*pt[j] for j in range(3)) for i in range(2)]
            return (w-62+23*u,h-60+23*v)
        for axis,pair in enumerate([('left','right'),('front','back'),('bottom','top')]):
            direction=mat.GetElement(2,axis)
            if abs(direction)<.01:continue
            name=pair[int(direction>0)]
            poly=[]
            for a,b in [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]:
                pt=[a,b];pt.insert(axis,1 if direction>0 else -1)
                poly.append(project(pt))
            self.cube.append((name,poly))
            pts=vtkPoints();cells=vtkCellArray();cells.InsertNextCell(4)
            for x,y in poly[:4]:cells.InsertCellPoint(pts.InsertNextPoint(x,y,0))
            pd=vtkPolyData();pd.SetPoints(pts);pd.SetPolys(cells)
            mapper=vtkPolyDataMapper2D();mapper.SetInputData(pd)
            face=vtkActor2D();face.SetMapper(mapper);face.PickableOff()
            face.GetProperty().SetColor(*[(.23,.31,.38),(.17,.24,.31),(.31,.41,.49)][axis])
            self.actors.append(face);self.v.r.AddViewProp(face)
            self.poly([poly],(.57,.71,.78),1.2)
            if abs(direction)<.30:continue
            text=vtkTextActor();text.SetInput(name.upper())
            style=text.GetTextProperty();style.SetFontSize(8 if abs(direction)<.8 else 10)
            style.SetJustificationToCentered();style.SetVerticalJustificationToCentered()
            style.SetColor(.9,.96,1)
            text.SetDisplayPosition(*[round((a+b)/2) for a,b in zip(poly[0],poly[2])])
            text.PickableOff();self.actors.append(text);self.v.r.AddViewProp(text)

    def render(self):
        self.remove()
        self.orientation()
        if getattr(self.v,'featurePanel',None):self.v.featurePanel.annotate(self)
        self.anchors={};self.handles=[];self.badges=[]
        if not self.items or self.v.solidPreview:return
        if not self.v.mode or self.v.mode in ('Rectangle','Circle','Line','Arc')+SS.CURVES:
            color=E.COLORS[self.status]
            rgb=tuple(int(color[i:i+2],16)/255 for i in (1,3,5))
            fixed=(.29,.89,.67)
            for free in (True,False):
                group=[[self.project(p) for p in path] for item,path in zip(self.items,self.paths)
                       if (item[0] in self.free)==free]
                if group:self.poly(group,rgb if free or self.status=='error' else fixed,2.5)
            for item,path in zip(self.items,self.paths):
                i=item[0]
                if self.selection==('Geometry',i) or i in self.selected or i in self.construction:
                    color=(1,.51,.07) if self.selection==('Geometry',i) or i in self.selected else (.72,.52,1)
                    self.poly([[self.project(p) for p in path]],color,4)
            self.handles=[(i,j,self.project(p)) for i,j,p in self.points]
            for free in (True,False):
                group=[[(x-4,y-4),(x+4,y-4),(x+4,y+4),(x-4,y+4),(x-4,y-4)]
                       for i,j,(x,y) in self.handles if (i in self.free)==free]
                if group:self.poly(group,rgb if free or self.status=='error' else fixed,2.8)
            if not self.v.mode:
                for i,pts in self.controls.items():
                    screen=[self.project(p) for p in pts]
                    self.poly([screen],(.48,.68,.86),1.3)
                    self.handles.extend((i,-j,pt) for j,pt in enumerate(screen,1))
                    self.poly([[(x-5,y-5),(x+5,y-5),(x+5,y+5),(x-5,y+5),(x-5,y-5)] for x,y in screen],(1,.68,.19),3)
        if not self.enabled:
            if not self.v.mode:self.symbols()
            return
        W,H=self.v.GetRenderWindow().GetSize()
        if min(W,H)<80:return
        lines=[]
        def arrow(a,d):
            for sign in [-1,1]:lines.append([a,plus(plus(a,d,8),normal(d),3*sign)])
        center=[self.project(p) for _,k,a,b,_,_ in self.items for p in (a,b)]
        bounds=[(min(v),max(v)) for v in zip(*center)]
        center=tuple(sum(v)/len(v) for v in zip(*center))
        # Reserve dragged positions before automatic labels.
        for i,k,a,b,label,idx in sorted(self.items,key=lambda row:str(row[0]) not in self.offsets):
            if k=='curve' or i in self.linked:continue
            if i in self.opposites and idx is None and str(i) not in self.offsets and i not in self.selected:continue
            start=len(lines)
            p,q=self.project(a),self.project(b)
            d=unit(vec(p,q));n=normal(d)
            mid=plus(p,vec(p,q),.5)
            half=max(22,len(label)*5+7)
            anchor=q if k=='radial' else mid
            self.anchors[i]=anchor
            offsetXY=self.offsets.get(str(i))
            placed=plus(anchor,offsetXY) if offsetXY else None
            if placed:placed=(max(half+2,min(W-half-2,placed[0])),max(14,min(H-14,placed[1])))
            if k=='radial':
                u=plus(q,d,31);side=1 if d[0]>=0 else -1
                x,y=plus(u,(side,0),half)
                if placed:
                    x,y=placed;u=(x-half if x>q[0] else x+half,y);d=unit(vec(q,u))
                lines.extend([[p,q,u,(x,y)],[(p[0]-4,p[1]),(p[0]+4,p[1])],[(p[0],p[1]-4),(p[0],p[1]+4)]])
                arrow(q,d)
            else:
                if math.dist(p,q)<8:continue
                if math.dist(center,plus(mid,n))<math.dist(center,mid):n=(-n[0],-n[1])
                offset=59 if k in ('gap','angle') else 33
                if k=='edge' and not placed:
                    # Reserve the inner dimension row for the panel width and height.
                    axis=int(abs(n[1])>abs(n[0]))
                    side=int(n[axis]>0)
                    outer=bounds[axis][side]
                    target=outer+(65 if side else -65)
                    margin=14 if axis else half+2
                    if margin<target<(H if axis else W)-margin:
                        offset=(target-mid[axis])/n[axis]
                if placed:
                    r=vec(mid,placed);offset=r[0]*n[0]+r[1]*n[1]
                    if offset<0:n=(-n[0],-n[1]);offset=-offset
                u,v=plus(p,n,offset),plus(q,n,offset)
                x,y=plus(mid,n,offset)
                if placed:
                    x,y=placed;lines.append([plus(mid,n,offset),placed])
                lines.extend([[plus(p,n,4),plus(u,n,6)],[plus(q,n,4),plus(v,n,6)],[u,v]])
                arrow(u,d);arrow(v,(-d[0],-d[1]))
            if not (-half<x<W+half and -15<y<H+15):
                if not (min(p[0],q[0])<W and max(p[0],q[0])>0 and min(p[1],q[1])<H and max(p[1],q[1])>0):continue
            x=max(half+2,min(W-half-2,x));y=max(14,min(H-14,y))
            if not placed:
                location=None
                for ring in range(7):
                    for dx,dy in ((0,ring),(0,-ring),(ring,0),(-ring,0)):
                        tx,ty=x+dx*(2*half+5),y+dy*27
                        if not (half<=tx<=W-half and 13<=ty<=H-13):continue
                        if any(abs(tx-u)<half+w+2 and abs(ty-v)<26 for _,u,v,w in self.labels):continue
                        if any(abs(tx-u)<half+5 and abs(ty-v)<17 for _,_,(u,v) in self.handles):continue
                        location=tx,ty
                        break
                    if location:break
                if not location:
                    del lines[start:]
                    continue
                if location!=(x,y):lines.append([(x,y),location])
                x,y=location
            self.labels.append((i,x,y,half))
            text=vtkTextActor();text.SetInput(' '+label+' ')
            t=text.GetTextProperty();t.SetFontSize(16);t.BoldOn()
            t.SetJustificationToCentered();t.SetVerticalJustificationToCentered()
            t.SetColor(*((1,.82,.37) if idx is not None else (.77,.91,1)))
            t.SetBackgroundColor(.065,.12,.19);t.SetBackgroundOpacity(.96)
            text.SetDisplayPosition(round(x),round(y));text.PickableOff()
            self.actors.append(text)
        if not self.v.mode:self.symbols()
        pts=vtkPoints();cells=vtkCellArray()
        for path in lines:
            cells.InsertNextCell(len(path))
            for x,y in path:cells.InsertCellPoint(pts.InsertNextPoint(x,y,0))
        pd=vtkPolyData();pd.SetPoints(pts);pd.SetLines(cells)
        mapper=vtkPolyDataMapper2D();mapper.SetInputData(pd)
        stroke=vtkActor2D();stroke.SetMapper(mapper);stroke.PickableOff()
        stroke.GetProperty().SetColor(.69,.83,.97);stroke.GetProperty().SetLineWidth(1.35)
        self.actors.insert(0,stroke)
        for a in self.actors:
            if not self.v.r.HasViewProp(a):self.v.r.AddViewProp(a)
