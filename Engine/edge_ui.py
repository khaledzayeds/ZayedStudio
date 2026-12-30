"""Two synchronized renderers in the existing viewport. No extra OpenGL windows."""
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

class SplitEditor(W.QWidget):
    def __init__(self,w):
        super().__init__(w.tools)
        self.w=w
        self.input=w.v
        self.mark=None
        self.ready=False
        self.hideList=[x for x in (w.head.parentWidget(),w.tabs.parentWidget(),w.actions.parentWidget(),w.views.parentWidget(),w.tree,w.meta,w.treeTitle,w.inspector) if not x.isHidden()]
        self.oldTools=w.tools.isHidden()
        self.shortcuts=[s for s in w.findChildren(G.QShortcut) if s.isEnabled()]
        self.escape=G.QShortcut(G.QKeySequence('Esc'),self)
        self.escape.activated.connect(self.reject)
        self.result=vtkRenderer()
        from wood_view import light_studio
        light_studio(self.result)
        self.result.SetBackground(*w.v.r.GetBackground())
        self.result.SetBackground2(*w.v.r.GetBackground2())
        self.result.GradientBackgroundOn()
        self.result.SetViewport(.5,0,1,1)
        self.result.SetActiveCamera(w.v.cam)
        self.result.InteractiveOff()
        self.timer=C.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.preview)
    def sources(self):
        return [self.src]
    def start(self):
        w=self.w
        w.edgeEditor=self
        for x in self.hideList:x.hide()
        for s in self.shortcuts:s.setEnabled(False)
        w.tools.show()
        w.tools.layout().addWidget(self)
        self.show()
        v=w.v
        v.rebuild(self.sources())
        for a in [v.grid]+v.axes:a.VisibilityOff()
        v.r.SetViewport(0,0,.5,1)
        v.GetRenderWindow().AddRenderer(self.result)
        if hasattr(self,"hint"):w.statusBar().showMessage(self.hint)
        elif self.faces:w.statusBar().showMessage(w.t('Left • choose faces   |   Right • preview   |   Esc • cancel/الشمال لاختيار الأوجه    •    اليمين للمعاينة    •    Esc للإلغاء'))
        else:w.statusBar().showMessage(w.t('LEFT   •   Pick edges                    RIGHT   •   Live preview                    Esc   •   Cancel/الشمال لاختيار الحواف    •    اليمين للمعاينة    •    اسحب للدوران    •    Esc للإلغاء'))
        self.ready=True
        C.QTimer.singleShot(0,self.initial)
    def initial(self):
        if self.ready:
            self.fit('iso')
            self.queue()
    def fit(self,key):
        self.input.view(key)
        self.input.cam.SetParallelScale(self.input.cam.GetParallelScale()*1.23)
        self.input.draw()
    def reject(self):
        self.finish(None)
    def finish(self,obj):
        if not self.ready:return
        self.ready=False
        self.timer.stop()
        w=self.w
        w.edgeEditor=None
        w.v.GetRenderWindow().RemoveRenderer(self.result)
        w.v.r.SetViewport(0,0,1,1)
        self.hide()
        self.deleteLater()
        for x in self.hideList:x.show()
        self.escape.setEnabled(False)
        for s in w.findChildren(G.QShortcut):
            if s in self.shortcuts:s.setEnabled(True)
        if self.oldTools:w.tools.hide()
        w.statusBar().clearMessage()
        if obj:w.changed(obj)
        else:w.refresh()
        w.v.view('iso')

class Editor(SplitEditor):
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
        self.apply=w.button(side,'Apply/تطبيق',self.commit,'action')
        self.apply.setEnabled(False)
        self.cancel=w.button(side,'Cancel/إلغاء',self.reject)
        self.options.itemChanged.connect(self.queue)
        self.amount.valueChanged.connect(self.queue)
        self.result=vtkRenderer()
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
        self.result.RemoveAllViewProps()
        self.input.draw()
        if not self.selected:
            if self.faces:self.info.setText(self.w.t('Select faces to remove/اختار الأوجه المفتوحة' if self.kind=='Shell' else 'Pick side faces to tilt/اختار الأوجه اللي هتميل'))
            else:self.info.setText(self.w.t('Select an edge in the first view or list. Drag to orbit./اختار حافة من العرض الأول أو القائمة. اسحب للدوران.'))
            return
        try:
            trial=(F if self.faces else E).preview(*self.args())
            points,tri=trial.tessellate(.07)
            self.result.AddActor(actor([tuple(p) for p in points],tri,(.4,.82,.92)))
            self.result.AddActor(strokes([[tuple(p) for p in edge.discretize(Deflection=.05)] for edge in trial.Edges],(.03,.11,.15)))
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
