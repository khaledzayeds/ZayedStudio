"""One tool at a time, with screen-space controls attached to model points."""
from PySide6 import QtWidgets as W,QtCore as C,QtGui as G
from vtkmodules.vtkRenderingCore import vtkTextActor,vtkCellPicker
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
        self.axes=[]
        self.arrowHits=[]
        self.drag=None
        self.mark=None
        self.timer=C.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.preview)
        self.escape=G.QShortcut(G.QKeySequence('Esc'),self)
        self.escape.activated.connect(self.reject)
        self.hint=w.t('Click a value on the model to edit  ·  Middle drag to orbit  ·  Esc to cancel/اضغط على المقاس للتعديل  •  اسحب بالبكرة للدوران  •  Esc للإلغاء')

    def actions(self,layout,accept):
        row=W.QHBoxLayout()
        layout.insertLayout(1,row)
        self.apply=self.w.button(row,'✓   Apply/✓   تطبيق',accept)
        self.cancel=self.w.button(row,'✕   Cancel/✕   إلغاء',self.reject)
        for b,bg,fg in [(self.apply,'#e5f5eb','#10682d'),(self.cancel,'#fff0ee','#b22e25')]:
            b.setStyleSheet('QPushButton{background:'+bg+';color:'+fg+';font-weight:600;padding:4px;border-radius:2px} QPushButton:hover{border:1px solid #6897ba} QPushButton:disabled{color:#85909a;background:#e4e6e9}')
        self.apply.setEnabled(False)

    def mount(self):
        w=self.w
        if getattr(w,'edgeEditor',None):raise ValueError('Finish the active tool')
        self.escape.setParent(w.tools)
        self.oldTools=w.tools.isHidden()
        self.shortcuts=[s for s in w.findChildren(G.QShortcut) if s!=self.escape and s.isEnabled()]
        for s in self.shortcuts:s.setEnabled(False)
        # Keep the command manager in place. Block competing edits, not camera controls.
        self.locked=[widget for widget in (w.head.parentWidget(),w.strip,w.tabRow,
                     w.utility.parentWidget(),w.macros.parentWidget(),w.foot.parentWidget(),
                     w.evaluateTab) if widget.isEnabled()]
        for widget in self.locked:widget.setEnabled(False)
        w.tools.show()
        w.edgeEditor=self
        if hasattr(w,'guidance'):
            w.guidance.setText(self.hint)
            for button in w.selectionActions.values():button.hide()
        w.commandPage.setWidget(self)
        w.managerPage(True)
        w.commandPage.verticalScrollBar().setValue(0)
        self.show()
        w.v.featurePanel=self
        w.v.installEventFilter(self)
        w.tree.installEventFilter(self)
        w.statusBar().showMessage(w.t('Esc to cancel · Middle drag to orbit/إلغاء بـ Esc · اسحب بالبكرة للدوران')
                                  if hasattr(w,'guidance') else self.hint)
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
                label={'عرض':'W','عمق':'D','زاوية':'°','نصف القطر':'R'}.get(label,label if label.isascii() else '')
                if value==box.specialValueText():value='ALL'
            self.callouts.append((point,label+'  '+value,box,dx,dy))

    def handles(self,point,fields,directions=None):
        import FreeCAD as A
        if directions is None:directions=(A.Vector(1,0,0),A.Vector(0,1,0),A.Vector(0,0,1))
        self.axes=[(point,direction,f,i) for i,(direction,f) in enumerate(zip(directions,fields))
                   if f is not None and f.isEnabled()]

    def arrows(self,notes):
        self.arrowHits=[]
        for origin,direction,field,i in self.axes:
            x,y=notes.project(origin)
            u,v=notes.project(origin+direction)
            a,b=u-x,v-y
            scale=(a*a+b*b)**.5
            if scale<.001:continue
            dx,dy=a/scale,b/scale
            p,q=x+dx*64,y+dy*64
            color=((1,.37,.27),(.45,.98,.38),(.37,.7,1))[i]
            notes.poly([[(x,y),(p,q)],[(p-11*dx+6*dy,q-11*dy-6*dx),(p,q),
                                         (p-11*dx-6*dy,q-11*dy+6*dx)]],color,3)
            self.arrowHits.append((p,q,dx/scale,dy/scale,field))

    def annotate(self,notes):
        self.hits=[]
        if not self.ready:return
        width,height=self.input.GetRenderWindow().GetSize()
        self.arrows(notes)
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
        if obj is self.w.tree and event.type()==C.QEvent.KeyPress and event.key()==Q.Key_Escape:
            self.reject()
            return True
        if obj is self.input and self.drag and event.type() in (C.QEvent.MouseMove,C.QEvent.MouseButtonRelease):
            u,v,a,b,field,initial=self.drag
            x,y=obj.xy(event.position())
            value=initial+(x-u)*a+(y-v)*b
            if event.modifiers() & Q.ShiftModifier:value=round(value)
            if event.type()==C.QEvent.MouseButtonRelease:
                self.drag=None
                obj.unsetCursor()
            field.setValue(value)
            if self.drag is None and self.timer.isActive():self.preview()
            return True
        if obj is self.input and event.type()==C.QEvent.MouseButtonPress and event.button()==Q.LeftButton:
            x,y=obj.xy(event.position())
            for p,q,a,b,field in self.arrowHits:
                if (x-p)**2+(y-q)**2<=144:
                    self.drag=(x,y,a,b,field,field.value())
                    obj.start=None
                    obj.setCursor(Q.ClosedHandCursor)
                    return True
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
        self.axes.clear()
        self.arrowHits.clear()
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
        w.v.unsetCursor()
        self.ready=False
        self.timer.stop()
        self.clearPreview()
        w.tree.removeEventFilter(self)
        w.v.removeEventFilter(self)
        w.v.featurePanel=w.edgeEditor=None
        if hasattr(w,'guidance'):w.guideSelection()
        self.hide()
        self.escape.setEnabled(False)
        self.escape.deleteLater()
        w.commandPage.takeWidget()
        w.managerPage(False)
        for widget in self.locked:widget.setEnabled(True)
        if w.current in w.nodes:w.tree.setCurrentItem(w.nodes[w.current])
        else:w.tree.clearSelection()
        for s in w.findChildren(G.QShortcut):
            if s in self.shortcuts:s.setEnabled(True)
        if self.oldTools:w.tools.hide()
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
        saved=self.input.cam.NewInstance()
        saved.DeepCopy(self.input.cam)
        bounds=self.input.bounds
        try:
            self.mount()
            self.preview()
            self.loop.exec()
        finally:
            if self.ready:self.unmount()
            if not self.accepted:
                self.input.cam.DeepCopy(saved)
                self.input.bounds=bounds
            self.input.showResult()
        return self.accepted

    def pick(self,name,point):pass

    def accept(self):
        self.accepted=True
        self.hide()
        self.loop.quit()

    def reject(self):
        self.hide()
        self.loop.quit()

    def queue(self,*_):
        self.apply.setEnabled(False)
        self.callouts.clear()
        self.hits.clear()
        if not self.timer.isActive() or not self.drag:self.timer.start(40 if self.drag else 85)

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

class PickPanel(PreviewPanel):
    """Pick from real source actors, never from the transient preview mesh."""
    colors=((1,.62,.14),(.12,.95,.82),(.48,.69,1),(.98,.45,.67))

    def setup(self,title):
        outer=super().setup(title)
        self.ok=self.apply
        nav=W.QHBoxLayout()
        outer.addLayout(nav)
        for label,key in [('ISO','iso'),('Top/علوي','top'),('Front/أمامي','front'),('Fit/احتواء','fit')]:
            button=self.w.button(nav,label,lambda key=key:self.frameView(key))
            button.setMinimumWidth(0)
            button.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Fixed)
        scroll=W.QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll,1)
        page=W.QWidget()
        scroll.setWidget(page)
        self.info.setMinimumHeight(42)
        outer.addWidget(self.info)
        self.selectors=[]
        self.active=0
        self.sources=None
        self.hoverKey=None
        self.hoverLine=None
        self.hoverTimer=C.QTimer(self)
        self.hoverTimer.setSingleShot(True)
        self.hoverTimer.timeout.connect(self.hover)
        self.body=W.QVBoxLayout(page)
        self.body.setContentsMargins(3,4,6,4)
        self.body.setAlignment(Q.AlignTop)
        return self.body

    def frameView(self,key):
        v=self.input
        v.view(key)
        objects=[*v.items,*v.solidPreview,*self.overlays]
        boxes=[a.GetBounds() for a in objects if a.GetVisibility() and a.GetBounds() and a.GetBounds()[0]<=a.GetBounds()[1]]
        if boxes:
            bounds=tuple((min if i%2==0 else max)(b[i] for b in boxes) for i in range(6))
            v.r.ResetCamera(bounds)
            v.cam.SetParallelScale(v.cam.GetParallelScale()*1.1)
        v.draw()

    def mount(self):
        super().mount()
        if self.sources is not None:self.input.rebuild(self.sources)

    def unmount(self):
        self.dropHover()
        super().unmount()
        if self.sources is not None and not self.accepted:self.w.refresh()

    def dropHover(self):
        self.hoverTimer.stop()
        if self.hoverLine is not None:
            self.input.r.RemoveActor(self.hoverLine)
            self.hoverLine=self.hoverKey=None
            self.input.draw()

    def eventFilter(self,obj,event):
        if obj is self.input and hasattr(self,'candidate'):
            if event.type()==C.QEvent.MouseMove and not event.buttons() and not self.drag:
                self.hoverPos=event.position()
                self.hoverTimer.start(70)
            elif event.type() in (C.QEvent.Leave,C.QEvent.MouseButtonPress,C.QEvent.Wheel):
                self.dropHover()
        return super().eventFilter(obj,event)

    def hover(self):
        if not self.ready:return
        v=self.input
        picker=vtkCellPicker()
        picker.SetTolerance(.002)
        picker.Pick(*v.xy(self.hoverPos),0,v.r)
        name=v.items.get(picker.GetActor())
        if not name or not self.sources:
            self.dropHover()
            return
        try:
            ref=self.candidate(name,picker.GetPickPosition())
            if not ref:
                self.dropHover()
                return
            obj,key=ref
            if (name,key)==self.hoverKey:return
            self.dropHover()
            shape=obj.Shape.getElement(key) if key else obj.Shape
            edges=shape.OuterWire.Edges if shape.ShapeType=='Face' else shape.Edges
            line=strokes([[tuple(p) for p in e.discretize(Deflection=.1)] for e in edges],(1,.87,.26))
            line.GetProperty().SetLineWidth(5)
            line.PickableOff()
            self.hoverLine=line
            self.hoverKey=(name,key)
            v.r.AddActor(line)
            v.draw()
        except (RuntimeError,ValueError,AttributeError):self.dropHover()

    def selector(self,layout,label):
        i=len(self.selectors)
        button=self.w.button(layout,label,lambda:self.activate(i))
        button.setCheckable(True)
        self.selectors.append(button)
        self.activate(self.active)
        return button

    def activate(self,i):
        self.active=i
        for j,b in enumerate(self.selectors):b.setChecked(i==j)

    def markShape(self,shape,i,fill=False):
        color=self.colors[i%len(self.colors)]
        line=strokes([[tuple(p) for p in e.discretize(Deflection=.08)] for e in shape.Edges],color)
        line.GetProperty().SetLineWidth(4)
        marks=[line]
        if fill:
            pts,tri=shape.tessellate(.08)
            face=actor([tuple(p) for p in pts],tri,color)
            face.GetProperty().SetOpacity(.67)
            face.GetMapper().SetResolveCoincidentTopologyToPolygonOffset()
            face.GetMapper().SetRelativeCoincidentTopologyPolygonOffsetParameters(-2,-2)
            marks.append(face)
        for item in marks:
            item.PickableOff()
            self.input.r.AddActor(item)
            self.overlays.append(item)

    def preview(self,*_):
        if not self.ready:return
        self.timer.stop()
        self.clearPreview()
        super().preview()

    def swapIfNeeded(self,boxes,index,name):
        other=1-index
        if boxes[other].currentData()==name:
            with C.QSignalBlocker(boxes[other]):
                boxes[other].setCurrentIndex(boxes[other].findData(boxes[index].currentData()))
            return True
        return False
