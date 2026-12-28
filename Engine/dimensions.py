"""Viewport measurements in display coordinates. No geometry is added to the project."""
import math
import vtkmodules.vtkRenderingFreeType
from vtkmodules.vtkRenderingCore import vtkTextActor,vtkActor2D,vtkPolyDataMapper2D
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkPolyData,vtkCellArray
import Part
import direct_edit as E
import sketch_chain as K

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
    def set(self,s=None):
        self.remove();self.items=[];self.points=[];self.paths=[];self.handles=[];self.sketch=s
        if s is None:return
        self.offsets=E.slots(s);self.status=E.state(s)
        def world(p):return tuple(s.Placement.multVec(p))
        for i,g in enumerate(s.Geometry):
            if s.getConstruction(i):continue
            if not isinstance(g,(Part.LineSegment,Part.ArcOfCircle,Part.Circle)):continue
            k,val,idx=K.measure(s,i)
            ids=(1,2,3) if isinstance(g,Part.ArcOfCircle) else (3,) if isinstance(g,Part.Circle) else (1,2)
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
        return h[:2] if math.dist(h[2],xy)<9 else None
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
    def render(self):
        self.remove()
        self.anchors={};self.handles=[]
        if not self.items or self.v.solidPreview:return
        if not self.v.mode:
            color=E.COLORS[self.status]
            rgb=tuple(int(color[i:i+2],16)/255 for i in (1,3,5))
            self.poly([[self.project(p) for p in path] for path in self.paths],rgb,2.5)
            self.handles=[(i,j,self.project(p)) for i,j,p in self.points]
            self.poly([[(x-4,y-4),(x+4,y-4),(x+4,y+4),(x-4,y+4),(x-4,y-4)] for i,j,(x,y) in self.handles],rgb,2.8)
        if not self.enabled:return
        W,H=self.v.GetRenderWindow().GetSize()
        if min(W,H)<80:return
        lines=[]
        def arrow(a,d):
            for sign in [-1,1]:lines.append([a,plus(plus(a,d,8),normal(d),3*sign)])
        center=[self.project(p) for _,k,a,b,_,_ in self.items for p in (a,b)]
        center=tuple(sum(v)/len(v) for v in zip(*center))
        for i,k,a,b,label,idx in self.items:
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
                if placed:
                    r=vec(mid,placed);offset=r[0]*n[0]+r[1]*n[1]
                    if offset<0:n=(-n[0],-n[1]);offset=-offset
                u,v=plus(p,n,offset),plus(q,n,offset)
                x,y=plus(mid,n,offset)
                if placed:
                    x,y=placed;lines.append([plus(mid,n,offset),placed])
                lines.extend([[plus(p,n,4),plus(u,n,6)],[plus(q,n,4),plus(v,n,6)],[u,v]])
                arrow(u,d);arrow(v,(-d[0],-d[1]))
            if not (-half<x<W+half and -15<y<H+15):continue
            x=max(half+2,min(W-half-2,x));y=max(14,min(H-14,y))
            for _ in range(0 if placed else 4):
                if not any(abs(x-u)<half+w and abs(y-v)<25 for _,u,v,w in self.labels):break
                y+=26 if y<H-42 else -26
            self.labels.append((i,x,y,half))
            text=vtkTextActor();text.SetInput(' '+label+' ')
            t=text.GetTextProperty();t.SetFontSize(16);t.BoldOn()
            t.SetJustificationToCentered();t.SetVerticalJustificationToCentered()
            t.SetColor(*((1,.82,.37) if idx is not None else (.77,.91,1)))
            t.SetBackgroundColor(.065,.12,.19);t.SetBackgroundOpacity(.96)
            text.SetDisplayPosition(round(x),round(y));text.PickableOff()
            self.actors.append(text)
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
