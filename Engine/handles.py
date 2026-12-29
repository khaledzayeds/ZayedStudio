"""Qt input for placed dimensions and constrained sketch handles."""
from PySide6 import QtCore as C,QtWidgets as W
import FreeCAD as A
import direct_edit as E, model as M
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
        inv=self.s.Placement.inverse()
        p=inv.multVec(A.Vector(*self.v.world(pos)))
        direction=inv.Rotation.multVec(A.Vector(*self.v.cam.GetDirectionOfProjection()))
        if abs(direction.z)<.035:raise ValueError('Switch to a face-on view • اختار منظر عمودي على الاسكتش')
        q=p-direction*(p.z/direction.z)
        return q.x,q.y
    def press(self,pos):
        key=self.notes.label_at(pos)
        pt=None if key is not None else self.notes.handle_at(pos)
        self.v.setFocus()
        if key is None and pt is None:
            hit=self.notes.select(pos)
            if hit:
                self.suppress=True
                if hit[0]=='Geometry':self.w.focusElement(hit[1])
                self.message('Delete to remove selection/اضغط Delete لمسح المحدد')
                return True
            return False
        self.notes.selection=None
        self.s=self.notes.sketch;self.start=self.v.xy(pos)
        self.key=key;self.pt=pt;self.tx=None;self.moved=False
        self.active='label' if key is not None else 'point'
        if key is not None:
            _,x,y,_=next(k for k in self.notes.labels if k[0]==key)
            self.shift=(x-self.start[0],y-self.start[1])
        self.v.setFocus();self.v.setCursor(Q.ClosedHandCursor)
        return True
    def move(self,pos):
        x,y=self.v.xy(pos)
        if not self.moved and abs(x-self.start[0])+abs(y-self.start[1])<4:return
        self.moved=True
        if self.active=='label':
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
        active=self.active;self.active=None;self.v.unsetCursor()
        tx=self.tx;self.tx=None
        changed=False
        try:
            if cancel:
                if tx:tx.cancel()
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
        if self.v.mode or self.w.pencil.active or self.v.solidPreview:return False
        if t in (T.MouseButtonPress,T.MouseButtonDblClick):self.suppress=False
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
            return self.press(e.position())
        if t==T.MouseMove and not e.buttons():
            cursor=Q.ArrowCursor
            if self.notes.label_at(e.position()) is not None:cursor=Q.SizeAllCursor
            elif self.notes.handle_at(e.position()):cursor=Q.OpenHandCursor
            if self.v.cursor().shape()!=cursor:self.v.setCursor(cursor)
        return False
