"""Qt input for placed dimensions and constrained sketch handles."""
from PySide6 import QtCore as C,QtWidgets as W
import FreeCAD as A
import direct_edit as E, model as M
import sketch_shapes as SS
Q=C.Qt

class Handles(C.QObject):
    def __init__(self,w):
        super().__init__(w)
        self.w=w;self.v=w.v;self.notes=self.v.notes
        self.active=None;self.tx=None;self.suppress=False
        self.v.installEventFilter(self)
    def message(self,msg):
        self.w.statusBar().showMessage(self.w.t(msg),4500)
    def coords(self,pos):
        # Intersect the parallel camera ray with the sketch plane.
        inv=self.notes.frame.inverse()
        p=inv.multVec(A.Vector(*self.v.world(pos)))
        direction=inv.Rotation.multVec(A.Vector(*self.v.cam.GetDirectionOfProjection()))
        if abs(direction.z)<.035:raise ValueError('Switch to a face-on view • اختار منظر عمودي على الاسكتش')
        q=p-direction*(p.z/direction.z)
        return q.x,q.y
    def press(self,pos,ctrl=False):
        if self.notes.orient(pos):
            self.suppress=True
            return True
        key=self.notes.label_at(pos)
        pt=None if key is not None else self.notes.handle_at(pos)
        self.v.setFocus()
        if not ctrl:self.notes.selected.clear()
        if ctrl and pt:
            self.selectEdge(*pt,True)
            self.suppress=True
            return True
        if key is None and pt is None:
            hit=self.notes.select(pos)
            if hit:
                self.suppress=True
                if hit[0]=='Geometry':self.selectEdge(hit[1],0,ctrl)
                else:
                    self.notes.selected.clear()
                    self.w.focusElement(self.w.element)
                self.message('Delete to remove selection/اضغط Delete لمسح المحدد')
                return True
            if self.w.editing():
                if not ctrl:self.w.populate()
                self.box=W.QRubberBand(W.QRubberBand.Rectangle,self.v)
                self.origin=pos.toPoint()
                self.active='box'
                self.box.setGeometry(C.QRect(self.origin,self.origin))
                self.box.show()
                return True
            return False
        self.notes.selection=None
        if getattr(self.w,'quickRelations',None):self.w.populate()
        self.s=self.notes.sketch;self.start=self.v.xy(pos)
        self.key=key;self.pt=pt;self.tx=None;self.moved=False
        self.active='label' if key is not None else 'pole' if pt[1]<0 else 'point'
        if key is not None:
            _,x,y,_=next(k for k in self.notes.labels if k[0]==key)
            self.shift=(x-self.start[0],y-self.start[1])
        self.v.setFocus();self.v.setCursor(Q.ClosedHandCursor)
        return True
    def selectEdge(self,i,pt,ctrl):
        ids=self.notes.selected
        if ctrl and i in ids:del ids[i]
        else:ids[i]=pt
        self.notes.selection=('Geometry',next(reversed(ids))) if ids else None
        if ids:self.w.focusElement(next(reversed(ids)))
        else:self.w.populate()
        self.v.draw()
    def boxSelect(self):
        area=self.box.geometry()
        if area.width()<4 or area.height()<4:return
        crossing=area.left()<self.origin.x()
        size=self.v.devicePixelRatioF()
        for item,path in zip(self.notes.items,self.notes.paths):
            pts=[]
            for pt in path:
                x,y=self.notes.project(pt)
                pts.append(C.QPoint(round(x/size),round(self.v.height()-1-y/size)))
            inside=all(area.contains(p) for p in pts)
            if crossing and not inside:
                corners=[area.topLeft(),area.topRight(),area.bottomRight(),area.bottomLeft(),area.topLeft()]
                borders=[C.QLineF(a,b) for a,b in zip(corners,corners[1:])]
                inside=any(area.contains(p) for p in pts) or any(
                    C.QLineF(a,b).intersects(edge)[0]==C.QLineF.BoundedIntersection
                    for a,b in zip(pts,pts[1:]) for edge in borders)
            if inside:self.notes.selected[item[0]]=0
        if self.notes.selected:
            last=next(reversed(self.notes.selected))
            self.notes.selection=('Geometry',last)
            self.w.focusElement(last)
        self.v.draw()
    def move(self,pos):
        if self.active=='box':
            self.box.setGeometry(C.QRect(self.origin,pos.toPoint()).normalized())
            return
        x,y=self.v.xy(pos)
        if not self.moved and abs(x-self.start[0])+abs(y-self.start[1])<4:return
        self.moved=True
        if self.active=='pole':
            i,j=self.pt
            self.pending=self.coords(pos)
            g=SS.moved(self.s.Geometry[i],-j,*self.pending)
            def world(q):return tuple(self.notes.frame.multVec(q))
            self.notes.controls[i]=[world(q) for q in g.getPoles()]
            index=next(k for k,item in enumerate(self.notes.items) if item[0]==i)
            self.notes.paths[index]=[world(q) for q in g.toShape().discretize(Deflection=.06)]
        elif self.active=='label':
            a,b=self.notes.anchors[self.key]
            self.notes.offsets[str(self.key)]=(round(x+self.shift[0]-a,2),round(y+self.shift[1]-b,2))
        else:
            if self.tx is None:
                if E.state(self.s)!='free':
                    self.message('Fully constrained. Edit a dimension instead./الاسكتش مقيد. عدّل المقاس بالدبل كليك.')
                    return
                self.tx=E.Drag(self.s,*self.pt)
            q=self.tx.move(*self.coords(pos))
            self.notes.set(self.s)
            self.w.statusBar().showMessage('X %.2f     Y %.2f mm'%(q.x,q.y),1200)
        self.v.draw()
    def finish(self,cancel=False):
        if not self.active:return
        if self.active=='box':
            self.active=None
            self.box.hide()
            self.box.deleteLater()
            if not cancel:self.boxSelect()
            return
        active=self.active;self.active=None;self.v.unsetCursor()
        tx=self.tx;self.tx=None
        changed=False
        try:
            if cancel:
                if tx:tx.cancel()
            elif self.moved and active=='pole':
                SS.edit_pole(self.s,self.pt[0],-self.pt[1],*self.pending)
                changed=True
            elif self.moved and active=='label':
                E.place(self.s,self.notes.offsets);changed=True
            elif tx:
                changed=tx.finish()
                if not changed:self.message('This point is constrained/النقطة دي مقيّدة')
        finally:
            if changed:self.w.changed(self.s)
            else:
                self.notes.set(self.s)
                self.v.draw()
    def edit(self,key):
        s=self.notes.sketch
        _,kind,_,_,_,idx=next(item for item in self.notes.items if item[0]==key)
        if key>=0:
            import sketch_chain as K
            k,value,_=K.measure(s,key)
        else:
            import math
            c=s.Constraints[idx];value=abs(c.Value)
            if kind=='angle':value=math.degrees(value)
        n,ok=W.QInputDialog.getDouble(self.w,self.w.t('Edit dimension/تعديل البعد'),'°' if kind=='angle' else 'mm',value,.001,179.999 if kind=='angle' else 1e5,3)
        if ok:
            E.dimension(s,key,n)
            self.w.changed(s)
            width,height=self.v.GetRenderWindow().GetSize()
            if any(not (10<x<width-10 and 10<y<height-10) for i,j,(x,y) in self.notes.handles):
                self.v.view('fit')
    def eventFilter(self,obj,e):
        t=e.type();T=C.QEvent
        if self.suppress and t==T.MouseButtonRelease:self.suppress=False;return True
        # A modal dimension editor can consume the double-click release.
        # Any new press starts a fresh gesture, including in a drawing tool.
        if t in (T.MouseButtonPress,T.MouseButtonDblClick):self.suppress=False
        if self.v.mode or self.w.pencil.active or self.v.solidPreview:return False
        if self.active and t==T.KeyPress:
            if e.key()==Q.Key_Escape:self.finish(True)
            return True
        if self.active and t==T.Wheel:return True
        if self.active and t==T.MouseMove:
            try:self.move(e.position())
            except Exception as ex:
                self.finish(True);self.w.statusBar().showMessage(str(ex),5000)
            return True
        if self.active and t==T.MouseButtonRelease:
            self.w.run(lambda:self.finish(e.button()!=Q.LeftButton))
            return True
        if self.notes.sketch is None:return False
        if t==T.KeyPress and e.key()==Q.Key_Delete:
            self.w.run(self.w.erase)
            return True
        if t==T.MouseButtonDblClick and e.button()==Q.LeftButton:
            key=self.notes.label_at(e.position())
            if key is not None:
                self.finish(True);self.suppress=True
                self.w.run(lambda:self.edit(key));return True
        if t==T.MouseButtonPress and e.button()==Q.LeftButton:
            return self.press(e.position(),bool(e.modifiers() & Q.ControlModifier))
        if t==T.MouseMove and not e.buttons():
            cursor=Q.ArrowCursor
            if self.notes.label_at(e.position()) is not None:cursor=Q.SizeAllCursor
            elif self.notes.handle_at(e.position()):cursor=Q.OpenHandCursor
            if self.v.cursor().shape()!=cursor:self.v.setCursor(cursor)
        return False
