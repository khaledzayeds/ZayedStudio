"""Direct edge and face editing on the model."""
from PySide6 import QtWidgets as W,QtCore as C,QtGui as G
import Part,FreeCAD as A
from studio_view import strokes,actor,vtkRenderer
import edge_finish as E
import face_finish as F

Q=C.Qt
LABELS={'Fillet':'Fillet/تدوير الحواف','Chamfer':'Chamfer/شطف الحواف'}
SIZES={'Fillet':'Radius/نصف القطر','Chamfer':'Equal distance/مسافة الشطف المتساوية'}

LABELS.update(Shell='Shell/تفريغ',Draft='Draft/إمالة')
SIZES.update(Shell='Wall thickness/سُمك الجدار',Draft='Angle/زاوية الميل')

from feature_panel import Panel

class Editor(Panel):
    def sources(self):return [self.src]
    def __init__(self,w,kind,src,edit):
        super().__init__(w)
        self.w,self.kind,self.src,self.edit=w,kind,src,edit
        self.faces=kind in F.KINDS
        self.edges=src.Shape.Faces if self.faces else src.Shape.Edges
        self.selected=list(edit.Base[1]) if edit else []
        side=W.QVBoxLayout(self)
        title=W.QLabel(w.t(LABELS[kind])+'   ·   '+src.Label)
        title.setWordWrap(True)
        title.setStyleSheet('color:#65dfca;font-weight:bold')
        side.addWidget(title)
        side.addWidget(W.QLabel(w.t(SIZES[kind])))
        attr={'Shell':'Value','Draft':'Angle'}.get(kind) or E.prop(kind)
        self.amount=w.spin(getattr(edit,attr).Value if edit else 2,.001)
        self.amount.setSuffix(' mm')
        self.amount.setSingleStep(.5)
        side.addWidget(self.amount)
        if self.faces:
            self.reverse=W.QCheckBox(w.t('Outward/للخارج' if kind=='Shell' else 'Reverse/اعكس الاتجاه'))
            if edit:self.reverse.setChecked(not edit.Reversed if kind=='Shell' else edit.Reversed)
            self.reverse.toggled.connect(self.queue)
            side.addWidget(self.reverse)
        if kind=='Draft':
            self.amount.setSuffix('°')
            self.amount.setMaximum(88.99)
            side.addWidget(W.QLabel(w.t('Neutral plane/الوجه المرجعي الثابت')))
            self.plane=W.QComboBox()
            for ref in F.neutral(src):
                face=src.Shape.getElement(ref)
                n=face.normalAt(0,0)
                self.plane.addItem(ref+'  (%.2g, %.2g, %.2g)'%tuple(n),ref)
            if not self.plane.count():raise ValueError('Planar face required • محتاج وجه مستوٍ')
            initial=edit.NeutralPlane[1][0] if edit else min(F.neutral(src),key=lambda k:src.Shape.getElement(k).CenterOfMass.z)
            self.plane.setCurrentIndex(self.plane.findData(initial))
            self.plane.currentIndexChanged.connect(self.queue)
            side.addWidget(self.plane)
        row=W.QHBoxLayout()
        side.addLayout(row)
        for text,key in [('ISO','iso'),('Top/علوي','top'),('Fit/احتواء','fit')]:
            w.button(row,text,lambda k=key:self.fit(k))
        self.counter=W.QLabel()
        side.addWidget(self.counter)
        self.options=W.QListWidget()
        self.options.setMinimumWidth(145)
        self.options.setLayoutDirection(Q.LeftToRight)
        side.addWidget(self.options,1)
        for i,e in enumerate(self.edges,1):
            key=('Face%d' if self.faces else 'Edge%d')%i
            item=W.QListWidgetItem('%s   ·   %.2f'%(key,e.Area if self.faces else e.Length))
            item.setData(Q.UserRole,key)
            item.setCheckState(Q.Checked if key in self.selected else Q.Unchecked)
            self.options.addItem(item)
        w.button(side,'Clear/مسح الاختيار',self.clear)
        self.info=W.QLabel()
        self.info.setWordWrap(True)
        side.addWidget(self.info)
        self.actions(side,self.commit)
        self.options.itemChanged.connect(self.queue)
        self.amount.valueChanged.connect(self.queue)
    def pick(self,name,point):
        if not name:return
        vertex=Part.Vertex(A.Vector(*point))
        distance,i=min((e.distToShape(vertex)[0],i) for i,e in enumerate(self.edges))
        tol=2*self.input.cam.GetParallelScale()*12/max(1,self.input.height())
        if distance>tol:
            self.info.setText(self.w.t('Click closer to an edge/اضغط أقرب للحافة'))
            return
        item=self.options.item(i)
        item.setCheckState(Q.Unchecked if item.checkState()==Q.Checked else Q.Checked)
        self.options.scrollToItem(item)
    def clear(self):
        with C.QSignalBlocker(self.options):
            for i in range(self.options.count()):self.options.item(i).setCheckState(Q.Unchecked)
        self.queue()
    def queue(self,*_):
        if not self.ready:return
        self.clearPreview()
        self.apply.setEnabled(False)
        self.selected=[self.options.item(i).data(Q.UserRole) for i in range(self.options.count())
                       if self.options.item(i).checkState()==Q.Checked]
        self.counter.setText(self.w.t('Selected/المحدد')+'   %d'%len(self.selected))
        if self.mark is not None:self.input.r.RemoveActor(self.mark)
        self.mark=None
        if self.faces:
            points=[];cells=[]
            for key in self.selected:
                f=self.src.Shape.getElement(key)
                coords,tri=f.tessellate(.08)
                cells.extend(tuple(i+len(points) for i in t) for t in tri)
                points.extend(tuple(p) for p in coords)
            if points:
                self.mark=actor(points,cells,(1,.6,.06))
                self.mark.GetMapper().SetResolveCoincidentTopologyToPolygonOffset()
                self.mark.GetMapper().SetRelativeCoincidentTopologyPolygonOffsetParameters(-2,-2)
                self.mark.PickableOff()
                self.input.r.AddActor(self.mark)
        elif self.selected:
            paths=[[tuple(p) for p in self.src.Shape.getElement(n).discretize(Deflection=.05)] for n in self.selected]
            self.mark=strokes(paths,(1,.66,.09))
            self.mark.GetProperty().SetLineWidth(5)
            self.mark.PickableOff()
            self.input.r.AddActor(self.mark)
        self.input.draw()
        self.timer.start(85)
    def args(self):
        base=(self.src,self.kind,self.selected,self.amount.value())
        if not self.faces:return base
        return base+(self.plane.currentData() if self.kind=='Draft' else None,self.reverse.isChecked())
    def preview(self):
        self.input.draw()
        if not self.selected:
            if self.faces:self.info.setText(self.w.t('Select faces to remove/اختار الأوجه المفتوحة' if self.kind=='Shell' else 'Pick side faces to tilt/اختار الأوجه اللي هتميل'))
            else:self.info.setText(self.w.t('Choose an edge on the model. Middle drag to orbit./اختار حافة من المجسم. اسحب بالبكرة للدوران.'))
            return
        try:
            trial=(F if self.faces else E).preview(*self.args())
            self.ghost([self.src.Name])
            self.drawShape(trial,(.4,.82,.92))
            anchor=self.src.Shape.getElement(self.selected[0]).CenterOfMass
            self.dimension(anchor,self.w.t(SIZES[self.kind]),self.amount)
            self.input.draw()
            self.info.setText(self.w.t('Preview volume/حجم المعاينة')+'   %.2f mm³'%trial.Volume)
            self.apply.setEnabled(True)
        except Exception as e:
            self.info.setText(str(e)[:180])
    def commit(self):
        try:self.obj=(F if self.faces else E).apply(*self.args(),edit=self.edit)
        except Exception as e:
            self.info.setText(str(e)[:180])
            return
        self.finish(self.obj)

def open_editor(w,kind,edit=None):
    if w.pencil.active or w.v.mode:raise ValueError(w.t('Finish sketching first/أنهي الرسم الأول'))
    src=edit.Base[0] if edit else E.source(w.d,w.activeBody())
    Editor(w,kind,src,edit).start()
