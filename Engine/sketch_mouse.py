from PySide6 import QtCore as C, QtWidgets as W, QtGui as G
import math
import FreeCAD as A, Part, model as M
import face_ops as O, sketch_chain as K
import sketch_ops as X
import sketch_snap
import sketch_shapes as SS
RELATIONS=['Horizontal/أفقي','Vertical/رأسي','Coincident/تطابق','Equal/تساوي','Concentric/متحد المركز','Perpendicular/تعامد','Symmetry/تماثل','Fix/تثبيت أو تحرير']
EDIT=tuple(k.split('/')[0] for k in RELATIONS)+('Smart Dimension','Gap','Angle','Parallel','Tangent','Trim','Fillet','Chamfer','Extend','Separation')
from studio_view import strokes
Q=C.Qt

class Pencil(C.QObject):
    def __init__(self,w):
        super().__init__(w)
        self.w=w;self.v=w.v;self.v.installEventFilter(self)
        self.active=False;self.snap=True;self.overlays=[];self.hidden=[]
    def message(self,s):
        self.w.statusBar().showMessage(s)
    def lock(self,on):
        self.active=on
        w=self.w
        for part in (w.head,w.tabs,w.views,w.utility):part.parentWidget().setEnabled(not on)
        for part in (w.tree,w.inspector,w.evaluateTab):part.setEnabled(not on)
        for key,b in w.buttons.items():
            b.setEnabled(not on or key in ('Snap','Finish','Back','Cancel') or
                         (self.tool not in SS.CURVES and key in ('Line','Arc','Smart Dimension')))
        for key in ('Line','Arc','Smart Dimension'):
            if key in w.buttons:
                w.buttons[key].setCheckable(True)
                w.buttons[key].setChecked(on and self.tool==key)
        for shortcut in w.findChildren(G.QShortcut):
            shortcut.setEnabled(not on)
        self.v.setFocus()
    def start(self,tool):
        self.v.numeric.reset()
        if not self.active:
            self.typed={}
            self.knots=[]
            self.w.begin(tool)
            self.segs=[];self.first=None;self.tip=None;self.end=None;self.external=[]
            self.snapGeometry=[];self.snapKey=None
            if self.w.support:
                obj,sub=self.w.support
                inv=self.v.frame.inverse()
                for v in obj.Shape.getElement(sub).Vertexes:
                    p=inv.multVec(v.Point);self.external.append((p.x,p.y))
            if self.w.editing():
                s=self.w.item()
                self.snapGeometry=list(s.Geometry)
                for i,g in enumerate(s.Geometry):
                    if isinstance(g,(Part.LineSegment,Part.ArcOfCircle,Part.BSplineCurve)) and not g.isClosed():
                        self.external.extend(tuple(s.getPoint(i,j))[:2] for j in (1,2))
            self.v.highlightFace()
        elif self.tool in EDIT:
            self.stop();return self.start(tool)
        self.end=None;self.tool=tool;self.lock(True);self.update()
    def toggle(self):
        self.snap=not self.snap
        self.w.buttons['Snap'].setChecked(self.snap)
        if self.active:self.v.setFocus()
    def tol(self):
        return self.v.cam.GetParallelScale()*2/max(1,self.v.height())
    def snapped(self,pos,modifiers=None):
        self.guides=[]
        pt=self.v.point(pos);eps=9*self.tol()
        if modifiers is None:modifiers=W.QApplication.keyboardModifiers()
        if not self.snap or modifiers & Q.AltModifier:return pt,''
        if modifiers & Q.ShiftModifier:
            return tuple(round(v,0) for v in pt),self.w.t('1 mm grid/شبكة 1 مم')
        targets=[((0.,0.),'Origin/الأصل')]+[(p,'Vertex/رأس') for p in self.external]
        key=(self.tip,len(self.segs))
        if self.snapKey!=key:
            geometry=list(self.snapGeometry)
            for a,b,m in self.segs:
                geometry.append(Part.LineSegment(A.Vector(*a,0),A.Vector(*b,0)) if m is None else
                                Part.Arc(A.Vector(*a,0),A.Vector(*m,0),A.Vector(*b,0)))
            self.extra=sketch_snap.candidates(geometry,self.tip)
            self.snapKey=key
        targets.extend(self.extra)
        if self.first is not None:targets.insert(0,(self.first,'Close/إغلاق'))
        targets.extend((seg[1],'End/نهاية') for seg in self.segs)
        targets.extend((((a[0]+b[0])/2,(a[1]+b[1])/2),'Midpoint/منتصف') for a,b,m in self.segs if m is None)
        hit,label=min(targets,key=lambda t:math.dist(t[0],pt))
        if math.dist(pt,hit)<=eps:return hit,self.w.t(label)
        x,y=pt
        def align(i,q):
            best=min((p[i] for p,_ in targets),key=lambda k:abs(k-q))
            if abs(best-q)<eps:return best
            k=round(q/10)*10
            if self.v.gridOn and not self.v.frame and abs(q-k)<self.tol()*4:return k
            return q
        if self.tip is not None and self.end is None:
            a,b=self.tip
            if abs(y-b)<=eps and abs(x-a)>eps:return (align(0,x),b),self.w.t('Horizontal/أفقي')
            if abs(x-a)<=eps and abs(y-b)>eps:return (a,align(1,y)),self.w.t('Vertical/رأسي')
        # Align to a projected vertex without adding a persistent constraint.
        if self.end is None and self.tool not in SS.CURVES:
            aligned=[x,y]
            for axis in (0,1):
                ref=min((q for q,_ in targets),key=lambda q:abs(q[axis]-pt[axis]))
                if abs(ref[axis]-pt[axis])<eps*.55:
                    aligned[axis]=ref[axis]
                    self.guides.append(ref)
            if self.guides:return tuple(aligned),self.w.t('Aligned/محاذاة')
        grid=(10*round(x/10),10*round(y/10))
        if self.v.gridOn and not self.v.frame and math.dist(grid,pt)<4*self.tol():return grid,self.w.t('Grid/شبكة')
        return pt,''
    def add(self,paths,rgb,width=2):
        if not paths:return
        frame=self.v.frame
        def world(pt):
            v=A.Vector(*pt,max(.08,self.tol()*.15))
            return tuple(frame.multVec(v) if frame else v)
        a=strokes([[world(p) for p in path] for path in paths],rgb)
        a.GetProperty().SetLineWidth(width);a.PickableOff()
        self.v.r.AddActor(a);self.overlays.append(a)
    def reset(self):
        for a in self.overlays:self.v.r.RemoveActor(a)
        self.overlays=[]
    def update(self,pos=None):
        self.reset()
        if self.tool in SS.CURVES:
            pts=self.knots[:]
            if pos is not None:
                pt,_=self.snapped(pos)
                if not pts or math.dist(pt,pts[-1])>.001:pts.append(pt)
            if len(pts)>1:self.add([pts],(.44,.68,.86),1)
            if len(pts)>=3:
                try:
                    g=SS.curve(self.tool,pts)
                    self.add([[tuple(p)[:2] for p in g.toShape().discretize(Deflection=.08)]],(.22,.98,.79),3)
                except (ValueError,Part.OCCError):pass
            r=4*self.tol()
            self.add([[(x-r,y-r),(x+r,y-r),(x+r,y+r),(x-r,y+r),(x-r,y-r)] for x,y in pts],(1,.7,.2))
            self.message(self.tool+'   '+str(len(self.knots))+'  •  '+self.w.t('Click points, first point closes, Enter finishes, Backspace undoes/اختار النقط، أول نقطة للإغلاق، Enter للإنهاء، Backspace للتراجع'))
            self.v.draw()
            return
        self.add([K.path(*s) for s in self.segs],(.26,.95,.88),3)
        tip=self.w.t('Click start/اختار البداية') if self.tip is None else self.w.t('Click end/اختار النهاية')
        if self.end is not None:tip=self.w.t('Click to set curvature/حدّد انحناء القوس')
        if pos is not None:
            p,label=self.snapped(pos);x,y=p;r=self.tol()*5
            for a,b in self.guides:
                count=max(1,min(60,int(math.dist((a,b),p)/(2*r))))
                def at(n):return a+(x-a)*n/count,b+(y-b)*n/count
                self.add([[at(n),at(n+.55)] for n in range(count)],(.42,.86,.98),1)
            if label and self.tip and math.dist(self.tip,p)>r:
                dx,dy=x-self.tip[0],y-self.tip[1]
                if label in (self.w.t('Horizontal/أفقي'),self.w.t('Vertical/رأسي'),self.w.t('Tangent/تماس'),self.w.t('Perpendicular/عمودي')):
                    scale=10*r/math.hypot(dx,dy)
                    self.add([[(x+dx*scale*n/10,y+dy*scale*n/10),
                               (x+dx*scale*(n+.55)/10,y+dy*scale*(n+.55)/10)] for n in range(10)],(.5,.83,1),1)
            self.add([[(x-r,y-r),(x+r,y-r),(x+r,y+r),(x-r,y+r),(x-r,y-r)]],(1,.57,.16) if label else (.9,.93,1))
            if self.tip is not None:
                try:
                    if self.end is not None:
                        self.add([K.path(self.tip,self.end,p)],(1,.8,.24))
                        tip+='   R %.2f mm'%K.arc(self.tip,self.end,p)[2]
                    else:
                        self.add([[self.tip,p]],(1,.8,.24))
                        tip+='   %.2f mm'%math.dist(self.tip,p)
                except ValueError:pass
            tip+='    '+label+'    X %.1f   Y %.1f'%(x,y)
        self.message(tip+'    •    '+self.w.t('Shift 1 mm · Backspace undo · Enter finish/Shift ١ مم · تراجع Backspace · إنهاء Enter'))
        self.v.draw()
    def click(self,pos,modifiers=None):
        if self.tool in EDIT:return self.edit(pos)
        pt,label=self.snapped(pos,modifiers)
        if self.tool in SS.CURVES:
            if self.knots and math.dist(self.knots[-1],pt)<.001:return
            if pt==self.first and len(self.knots)<3:return
            if self.tool=='Bezier' and len(self.knots)>=11:raise ValueError('Finish with Enter • اضغط Enter للإنهاء')
            self.knots.append(pt)
            self.first=self.knots[0]
            if len(self.knots)>1 and pt==self.first:return self.finish()
            self.update(pos)
            return
        if self.tip is None:self.first=self.tip=pt
        elif math.dist(pt,self.tip)<.001:return
        elif self.tool=='Arc' and self.end is None:self.end=pt
        else:
            if self.end is not None:
                K.arc(self.tip,self.end,pt)
                self.segs.append((self.tip,self.end,pt));self.tip=self.end;self.end=None
            else:self.segs.append((self.tip,pt,None));self.tip=pt
            if self.tip==self.first:
                if len(self.segs)==2 and all(m is None for a,b,m in self.segs):
                    self.segs.pop();self.tip=self.segs[-1][1];return
                return self.finish()
        self.update(pos)
    def back(self):
        if not self.active:return
        if self.tool in SS.CURVES:
            if self.knots:self.knots.pop()
            if not self.knots:self.first=None
            self.update()
            return
        if self.tool in EDIT:return self.stop()
        if self.end is not None:self.end=None
        elif self.segs:
            self.tip=self.segs.pop()[0]
            self.typed.pop(len(self.segs),None)
        else:self.first=self.tip=None
        self.update()
    def stop(self):
        if not self.active:return
        self.reset()
        for a in self.hidden:a.VisibilityOn()
        self.hidden=[];self.lock(False);self.v.cancel()
        s=self.w.item()
        self.v.notes.set(s if s and s.TypeId==M.SK else None)
        self.v.draw()
        self.message(self.w.t('Ready/جاهز'))
    def finish(self):
        if not self.active:return
        if self.tool in SS.CURVES:
            w=self.w
            if not self.knots:return self.stop()
            g=SS.curve(self.tool,self.knots)
            s=K.build(w.d,w.support,self.v.frame,g,w.sketchBody,w.editing())
            self.stop()
            w.drawComplete(s)
            self.message(w.t('Drag the amber control points/اسحب نقط التحكم البرتقالي'))
            return
        if self.tool in EDIT:return self.stop()
        if self.end is not None:raise ValueError(self.w.t('Set the arc curvature first/حدد انحناء القوس الأول'))
        if not self.segs:return self.stop()
        w=self.w
        s=K.build(w.d,w.support,self.v.frame,self.segs,w.sketchBody,w.editing(),self.typed)
        self.stop();w.drawComplete(s)
        self.message(w.t('Closed profile/محيط مغلق') if s.Shape.Wires and s.Shape.Wires[0].isClosed() else w.t('Open profile/مسار مفتوح'))
    def duplicate(self,tool):
        s=self.w.item()
        if not s or s.TypeId!=M.SK:raise ValueError(self.w.t('Select a sketch/اختار اسكتش'))
        if tool=='Offset':
            val,ok=W.QInputDialog.getDouble(self.w,'Offset',self.w.t('Offset · mm/مسافة الإزاحة مم'),5,-10000,10000,3)
        else:
            val,ok=W.QInputDialog.getItem(self.w,'Mirror',self.w.t('Local axis/محور الاسكتش'),['X','Y'],0,False)
        if ok:
            result=X.duplicate(s,tool,val)
            self.w.changed(result);self.v.view('fit')
    def smart(self,tool='Smart Dimension'):
        self.secondHit=None
        if not self.active and tool=='Smart Dimension' and len(self.v.notes.selected)==2:
            self.sk=self.v.notes.sketch
            if any(i in self.v.notes.linked or isinstance(self.sk.Geometry[i],Part.BSplineCurve) for i in self.v.notes.selected):
                raise ValueError('Select original lines, arcs or circles • اختار خطوط أو أقواس أو دوائر أصلية')
            pair=[(i,3 if isinstance(self.sk.Geometry[i],(Part.Circle,Part.ArcOfCircle)) and not pt else pt)
                  for i,pt in self.v.notes.selected.items()]
            self.dimensionPair(*pair)
            return
        if self.active:
            if self.tool in EDIT:return self.stop()
            self.finish()
        w=self.w;s=w.item()
        if not s or s.TypeId!=M.SK:
            self.message(w.t('Select a sketch in the tree first/اختار اسكتش من الشجرة الأول'));return
        w.ribbon(1)
        self.tool=tool;self.sk=s;self.firstHit=None;self.lock(True)
        from part_refs import sketch_frame
        self.v.begin(self.tool,0,sketch_frame(s))
        self.hidden=[a for a in self.v.items if a.GetVisibility()]
        for a in self.hidden:a.VisibilityOff()
        self.v.notes.set(s)
        self.paths={}
        for i,g in enumerate(s.Geometry):
            if i in self.v.notes.linked:continue
            if not isinstance(g,(Part.LineSegment,Part.Circle,Part.ArcOfCircle)):continue
            self.paths[i]=[(p.x,p.y) for p in g.toShape().discretize(Deflection=.04)]
        if not self.paths:
            self.stop();raise ValueError('No supported geometry')
        self.hover(None)
    def hover(self,pos):
        self.reset();self.add(list(self.paths.values()),(.27,.93,.88),3)
        self.hit=None
        if self.firstHit is not None:self.add([self.paths[self.firstHit[0]]],(.43,1,.45),4)
        if pos is not None:
            x,y=self.v.point(pos)
            def dist(a,b):
                u,v=b[0]-a[0],b[1]-a[1]
                t=max(0,min(1,((x-a[0])*u+(y-a[1])*v)/max(1e-16,u*u+v*v)))
                return math.hypot(a[0]+t*u-x,a[1]+t*v-y)
            err,i=min((min(dist(a,b) for a,b in zip(path,path[1:])),i) for i,path in self.paths.items())
            label=self.v.notes.hit(pos) if self.tool=='Smart Dimension' else None
            if label in self.paths:i=label;err=0
            if err<10*self.tol():
                self.hit=i
                self.add([self.paths[i]],(1,.65,.16),5)
            if self.tool in ('Gap','Separation','Coincident','Symmetry'):
                for idx,g in enumerate(self.sk.Geometry):
                    if isinstance(g,Part.Circle) and math.dist((x,y),tuple(g.Location)[:2])<7*self.tol():
                        self.hit=idx;self.add([self.paths[idx]],(1,.65,.16),5)
                        break
        if self.hit is not None:
            kind,value,_=K.measure(self.sk,self.hit)
            self.message('%s    %.3f mm'%(kind,value))
        else:self.message(self.w.t('Click line, arc or circle   ·   Esc exits/اضغط على خط أو قوس أو دائرة   ·   خروج Esc'))
        if self.tool!='Smart Dimension':
            hint=self.w.t('Pick the second element/اختار العنصر الثاني') if self.firstHit else self.w.t('Pick first element/اختار العنصر الأول')
            if self.tool in ('Horizontal','Vertical'):hint=self.w.t('Pick a line/اختار خط')
            if self.tool in ('Fillet','Chamfer'):hint=self.w.t('Click near a corner/اضغط على ضلع بالقرب من الركن')
            if self.tool=='Extend':hint=self.w.t('Pick a boundary/اختار الحد') if self.firstHit else self.w.t('Click near a line end/اضغط قرب طرف الخط')
            if self.tool=='Symmetry':hint=self.w.t('Pick axis/اختار المحور') if self.secondHit else self.w.t('Pick two points/اختار نقطتين')
            if self.tool=='Separation':hint=self.w.t('Pick two parallel lines, or a point and a line/اختار خطين متوازيين أو نقطة وخط')
            if self.tool=='Trim':hint=self.w.t('Click the section to remove/اضغط على الجزء المطلوب حذفه')
            if self.tool=='Gap':hint=self.w.t('Pick two endpoints or circle centers/اختار طرفين أو مركزي دائرتين')
            self.message(self.tool+'  •  '+hint)
        self.v.draw()
    def operation(self,pos):
        i=self.hit;s=self.sk;tool=self.tool
        p=self.v.point(pos)
        def closest():
            ids=(3,) if isinstance(s.Geometry[i],Part.Circle) else (1,2)
            return min(ids,key=lambda j:math.dist(tuple(s.getPoint(i,j))[:2],p))
        if tool=='Fix':X.lock(s,i)
        elif tool in ('Fillet','Chamfer'):
            n,ok=W.QInputDialog.getDouble(self.w,tool,'mm',5,.001,1e5,3)
            if not ok:return
            self.w.element=X.corner(s,i,closest(),n,tool=='Chamfer')
        elif tool=='Extend':
            if self.firstHit is None:
                self.firstHit=(i,closest());return
            X.extend_to(s,*self.firstHit,i)
        elif tool=='Symmetry':
            if self.firstHit is None:self.firstHit=(i,closest());return
            if self.secondHit is None:self.secondHit=(i,closest());return
            X.symmetry(s,self.firstHit,self.secondHit,i)
        elif tool=='Separation':
            pt=closest()
            if isinstance(s.Geometry[i],Part.LineSegment) and math.dist(tuple(s.getPoint(i,pt))[:2],p)>8*self.tol():pt=0
            if self.firstHit is None:self.firstHit=(i,pt);return
            self.dimensionPair(self.firstHit,(i,pt))
            return
        elif tool in ('Horizontal','Vertical'):
            X.relation(s,i,None,tool)
        elif tool=='Trim':
            X.trim(s,i,p)
        else:
            g=s.Geometry[i]
            if tool in ('Angle','Parallel','Perpendicular') and not isinstance(g,Part.LineSegment):
                raise ValueError(self.w.t('Select a straight line/اختار خط مستقيم'))
            pt=0
            if tool in ('Gap','Coincident'):
                ids=(3,) if isinstance(g,Part.Circle) else (1,2)
                pt=min(ids,key=lambda j:math.dist(tuple(s.getPoint(i,j))[:2],p))
            if self.firstHit is None:
                self.firstHit=(i,pt);self.hover(pos);return
            first=self.firstHit
            if tool in ('Gap','Angle'):
                if tool=='Gap':value=(s.getPoint(*first)-s.getPoint(i,pt)).Length
                else:
                    h=s.Geometry[first[0]]
                    value=math.degrees((g.EndPoint-g.StartPoint).getAngle(h.EndPoint-h.StartPoint))
                value,ok=W.QInputDialog.getDouble(self.w,tool,'mm' if tool=='Gap' else '°',value,.001,1e5 if tool=='Gap' else 179.999,3)
                if not ok:self.firstHit=None;return
                X.pair(s,tool,first,(i,pt),value)
            else:X.relation(s,first[0],i,tool,(first[1],pt) if tool=='Coincident' else None)
        self.stop();self.w.changed(s)
    def dimensionPair(self,a,b):
        s=self.sk
        if b[1] and not a[1]:a,b=b,a
        i,k=a;j,h=b
        if i==j:raise ValueError('Pick different elements • اختار عنصرين مختلفين')
        kind='Gap'
        if k and h:value=(s.getPoint(*a)-s.getPoint(*b)).Length
        else:
            if not isinstance(s.Geometry[j],Part.LineSegment):raise ValueError('Choose a line')
            kind='Separation'
            if not k:
                u=s.Geometry[i].EndPoint-s.Geometry[i].StartPoint
                v=s.Geometry[j].EndPoint-s.Geometry[j].StartPoint
                if u.cross(v).Length>1e-7*u.Length*v.Length:
                    kind='Angle';value=math.degrees(u.getAngle(v))
            if kind=='Separation':
                p,q=X.projection(s,i,k or 1,j)
                value=(p-q).Length
        value,ok=W.QInputDialog.getDouble(self.w,'Smart Dimension','°' if kind=='Angle' else 'mm',value,.001,179.999 if kind=='Angle' else 1e5,3)
        if not ok:self.firstHit=None;return
        if kind=='Separation':X.separation(s,a,b,value)
        else:X.pair(s,kind,a,b,value)
        self.stop();self.w.changed(s)
    def edit(self,pos):
        self.hover(pos)
        if self.hit is None:return
        if self.tool!='Smart Dimension':return self.operation(pos)
        i=self.hit;kind,value,_=K.measure(self.sk,i)
        name=self.w.t({'Distance':'Length/الطول','Radius':'Radius/نصف القطر','Diameter':'Diameter/القطر'}.get(kind,kind))
        n,ok=W.QInputDialog.getDouble(self.w,'Smart Dimension',name+'   mm',value,.001,1e5,3)
        if not ok:return
        K.dimension(self.sk,i,n)
        self.stop();self.w.changed(self.sk)
    def eventFilter(self,obj,e):
        if not self.active:return False
        t=e.type();E=C.QEvent
        if t==E.MouseButtonPress and e.button()==Q.MiddleButton:
            self.w.v.navigation=Q.MiddleButton,True,e.position()
            return True
        if self.w.v.navigation and t in (E.MouseMove,E.MouseButtonRelease):return False
        if t==E.MouseMove:
            if self.tool in EDIT:self.hover(e.position())
            else:self.update(e.position())
            return True
        if t==E.MouseButtonPress:
            if e.button()==Q.LeftButton:self.w.run(lambda:self.click(e.position(),e.modifiers()))
            elif e.button()==Q.RightButton:self.back()
            return True
        if t in (E.MouseButtonRelease,E.MouseButtonDblClick):return True
        if t==E.KeyPress:
            if e.key()==Q.Key_Escape:self.stop()
            if e.key() in (Q.Key_Enter,Q.Key_Return):self.w.run(self.finish)
            if e.key()==Q.Key_Backspace:self.back()
            return True
        return False
