"""One tool at a time, with screen-space controls attached to model points."""
from PySide6 import QtWidgets as W,QtCore as C,QtGui as G
from vtkmodules.vtkRenderingCore import vtkTextActor
from studio_view import actor,strokes

Q=C.Qt

class Panel(W.QWidget):
    def __init__(self,w):
        super().__init__(w.tools)
        self.w=w
        self.input=w.v
        self.ready=False
        self.overlays=[]
        self.callouts=[]
        self.hits=[]
        self.mark=None
        self.timer=C.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.preview)
        self.escape=G.QShortcut(G.QKeySequence('Esc'),self)
        self.escape.activated.connect(self.reject)
        self.hint=w.t('Click a value on the model to edit  ·  Drag to orbit  ·  Esc to cancel/اضغط على المقاس للتعديل  •  اسحب للدوران  •  Esc للإلغاء')

    def actions(self,layout,accept):
        row=W.QHBoxLayout()
        layout.insertLayout(1,row)
        self.apply=self.w.button(row,'✓   Apply/✓   تطبيق',accept)
        self.cancel=self.w.button(row,'✕   Cancel/✕   إلغاء',self.reject)
        for b,bg,fg in [(self.apply,'#196148','#b1ffdb'),(self.cancel,'#572e38','#ffbec1')]:
            b.setStyleSheet('QPushButton{background:'+bg+';color:'+fg+';font-weight:600;padding:6px;border-radius:5px} QPushButton:hover{border:1px solid white} QPushButton:disabled{color:#85909a;background:#273542}')
        self.apply.setEnabled(False)

    def mount(self):
        w=self.w
        if getattr(w,'edgeEditor',None):raise ValueError('Finish the active tool')
        self.sizes=w.split.sizes()
        self.hidden=[x for x in (w.head.parentWidget(),w.strip,
                     w.views.parentWidget(),w.tree,w.meta,w.search,w.treeTitle,w.inspector) if not x.isHidden()]
        self.oldTools=w.tools.isHidden()
        self.shortcuts=[s for s in w.findChildren(G.QShortcut) if s!=self.escape and s.isEnabled()]
        for s in self.shortcuts:s.setEnabled(False)
        for x in self.hidden:x.hide()
        w.tools.show()
        w.tools.layout().addWidget(self)
        w.split.setSizes([290,max(200,sum(self.sizes)-290),0])
        self.show()
        w.edgeEditor=self
        w.v.featurePanel=self
        w.v.installEventFilter(self)
        w.statusBar().showMessage(self.hint)
        self.ready=True

    def start(self):
        self.mount()
        self.input.rebuild(self.sources())
        C.QTimer.singleShot(0,self.initial)

    def initial(self):
        if self.ready:
            self.fit('iso')
            self.queue()

    def fit(self,key):
        self.input.view(key)

    def dimension(self,point,label,box,dx=90,dy=70):
        if box.isEnabled():
            value=box.specialValueText() if box.specialValueText() and box.value()==box.minimum() else f'{box.value():g}'
            if self.w.ar:
                label={'عرض':'W','عمق':'D','زاوية':'°','نصف القطر':'R'}.get(label,'')
                if value==box.specialValueText():value='ALL'
            self.callouts.append((point,label+'  '+value,box,dx,dy))

    def annotate(self,notes):
        self.hits=[]
        if not self.ready:return
        width,height=self.input.GetRenderWindow().GetSize()
        for point,label,target,dx,dy in self.callouts:
            a,b=notes.project(point)
            if not (0<=a<=width and 0<=b<=height):continue
            half=13 if isinstance(target,int) else 10+len(label)*4.5
            x=max(half,min(width-half,a+dx))
            y=max(16,min(height-16,b+dy))
            while any(abs(x-u)<half+h and abs(y-v)<27 for u,v,h,_ in self.hits) and y<height-44:y+=28
            color=(.98,.68,.26) if isinstance(target,int) else (.38,.96,.88)
            if isinstance(target,int) and target in self.skipped:color=(1,.42,.48)
            notes.poly([[(a,b),(x,y)]],color,1.4)
            text=vtkTextActor()
            text.SetInput(' '+label+' ')
            prop=text.GetTextProperty()
            prop.SetFontSize(15)
            prop.SetBold(True)
            prop.SetJustificationToCentered()
            prop.SetVerticalJustificationToCentered()
            prop.SetColor(*color)
            prop.SetBackgroundColor(.045,.095,.15)
            prop.SetBackgroundOpacity(.98)
            text.SetDisplayPosition(round(x),round(y))
            text.PickableOff()
            notes.actors.append(text)
            self.input.r.AddViewProp(text)
            self.hits.append((x,y,half,target))

    def eventFilter(self,obj,event):
        if obj is self.input and event.type()==C.QEvent.MouseButtonPress and event.button()==Q.LeftButton:
            x,y=obj.xy(event.position())
            for u,v,h,target in self.hits:
                if abs(x-u)<=h and abs(y-v)<=13:
                    if isinstance(target,int):self.toggle(target)
                    else:
                        dialog=W.QInputDialog(self)
                        dialog.setWindowTitle(self.w.windowTitle().split('•')[0])
                        dialog.setLabelText(self.w.t('Edit dimension/تعديل المقاس'))
                        dialog.setInputMode(W.QInputDialog.DoubleInput)
                        dialog.setDoubleDecimals(target.decimals())
                        dialog.setDoubleRange(target.minimum(),target.maximum())
                        dialog.setDoubleValue(target.value())
                        dialog.doubleValueSelected.connect(target.setValue)
                        dialog.setAttribute(Q.WA_DeleteOnClose)
                        dialog.open()
                        dialog.move(event.globalPosition().toPoint()-C.QPoint(90,45))
                    return True
        return super().eventFilter(obj,event)

    def clearPreview(self):
        for item in self.overlays:self.input.r.RemoveActor(item)
        self.overlays.clear()
        self.callouts.clear()
        self.hits.clear()
        for item,opacity in getattr(self,'original',[]):item.GetProperty().SetOpacity(opacity)
        self.original=[]

    def drawShape(self,shape,color,opacity=.88):
        pts,tri=shape.tessellate(.07)
        solid=actor([tuple(p) for p in pts],tri,color)
        solid.GetProperty().SetOpacity(opacity)
        edges=strokes([[tuple(p) for p in e.discretize(Deflection=.07)] for e in shape.Edges],(.03,.1,.13))
        for item in (solid,edges):
            item.PickableOff()
            self.input.r.AddActor(item)
            self.overlays.append(item)

    def ghost(self,names):
        self.original=[(item,item.GetProperty().GetOpacity()) for item,name in self.input.items.items() if name in names]
        for item,_ in self.original:item.GetProperty().SetOpacity(.005)

    def unmount(self):
        w=self.w
        self.ready=False
        self.timer.stop()
        self.clearPreview()
        w.v.removeEventFilter(self)
        w.v.featurePanel=w.edgeEditor=None
        self.hide()
        self.escape.setEnabled(False)
        for x in self.hidden:x.show()
        for s in w.findChildren(G.QShortcut):
            if s in self.shortcuts:s.setEnabled(True)
        if self.oldTools:w.tools.hide()
        w.split.setSizes(self.sizes)
        w.statusBar().clearMessage()
        self.deleteLater()

    def reject(self):
        self.finish(None)

    def finish(self,obj):
        if not self.ready:return
        self.unmount()
        if obj:self.w.changed(obj)
        else:self.w.refresh()
        self.input.view('iso')

class PreviewPanel(Panel):
    """Keep synchronous command callers while the canvas stays interactive."""
    def setup(self,title):
        layout=W.QVBoxLayout(self)
        heading=W.QLabel(self.w.t(title))
        heading.setObjectName('toolName')
        layout.addWidget(heading)
        self.actions(layout,self.commit)
        self.info=W.QLabel()
        self.info.setWordWrap(True)
        return layout

    def exec(self):
        self.accepted=False
        self.loop=C.QEventLoop()
        self.mount()
        try:
            self.preview()
            self.loop.exec()
        finally:
            self.unmount()
            self.input.showResult()
        return self.accepted

    def pick(self,name,point):pass

    def accept(self):
        self.accepted=True
        self.loop.quit()

    def reject(self):
        self.loop.quit()

    def queue(self,*_):
        self.apply.setEnabled(False)
        self.callouts.clear()
        self.hits.clear()
        self.timer.start(85)

    def preview(self):
        self.callouts.clear()
        try:
            self.render()
            self.input.draw()
            self.apply.setEnabled(True)
        except Exception as exc:
            self.input.showResult()
            self.info.setText(str(exc)[:180])
            self.apply.setEnabled(False)
