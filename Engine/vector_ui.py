"""Edit placement and contour selection without rebuilding a CAD solid on each drag."""
import math,json
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W
import vector_sketch as V
import artwork,artwork_ui,workspace_ui
Q=C.Qt

class Sheet(W.QWidget):
    def __init__(self,d):
        super().__init__()
        self.d=d
        self.setMinimumSize(390,330)
        self.setMouseTracking(True)
        self.setCursor(Q.OpenHandCursor)
        self.zoom=1.
        self.pan=C.QPointF()
        self.drag=None
        self.index=None
        self.undo=[]
        self.paths={}
        for i in d.polys:
            row=d.data['paths'][i]
            p=G.QPainterPath()
            p.moveTo(*row['points'][0])
            if row.get('segments'):
                for seg in row['segments']:
                    if len(seg)==3:p.cubicTo(*(k for xy in seg for k in xy))
                    else:p.lineTo(*seg[0])
            else:
                for xy in row['points'][1:]:p.lineTo(*xy)
            p.closeSubpath()
            self.paths[i]=p
        self.reselect()
    def reselect(self):
        self.active=G.QPainterPath()
        self.inactive=G.QPainterPath()
        for i,p in self.paths.items():
            (self.active if i in self.d.selected else self.inactive).addPath(p)
        self.d.count.setText(self.d.trText('Selected/محدد')+'  %d / %d'%(len(self.d.selected),len(self.paths)))
        self.d.finish.setEnabled(bool(self.d.selected))
        self.update()
    def transforms(self):
        w,h=self.d.extent
        self.scale=self.zoom*.79*min(self.width()/w,self.height()/h)
        t=G.QTransform()
        t.translate(self.width()/2+self.pan.x(),self.height()/2+self.pan.y())
        t.scale(self.scale,-self.scale)
        a=G.QTransform(t)
        x,y,width,height,angle=self.d.values()
        a.translate(x,y)
        a.rotate(angle)
        a.scale(width,height)
        return t,a
    def paintEvent(self,e):
        p=G.QPainter(self)
        p.setRenderHint(G.QPainter.Antialiasing)
        p.fillRect(self.rect(),G.QColor('#111b25'))
        base,t=self.transforms()
        def pen(col,size=1):
            b=G.QPen(G.QColor(col),size)
            b.setCosmetic(True);p.setPen(b)
        p.setTransform(base)
        w,h=self.d.extent
        pen('#526575')
        if self.d.board:
            p.fillPath(self.d.board,G.QColor('#303944'))
            p.drawPath(self.d.board)
        pen('#405265')
        p.drawLine(C.QLineF(-w,0,w,0));p.drawLine(C.QLineF(0,-h,0,h))
        p.setTransform(t)
        pen('#8196a7')
        p.drawPath(self.inactive)
        pen('#61decb',1.2)
        p.fillPath(self.active,G.QColor('#216562'))
        p.drawPath(self.active)
        pen('#698ca1')
        p.drawRect(C.QRectF(-.5,-.5,1,1))
        p.resetTransform()
        p.setBrush(G.QColor('#63dccb'))
        for i in [-.5,.5]:
            for j in [-.5,.5]:p.drawEllipse(t.map(C.QPointF(i,j)),5,5)
        if self.index is not None:
            nodes=list(self.nodes(t))
            pen('#a9bbcd')
            for i,pt,control in nodes:
                if control:
                    end=i-1 if not nodes[i-1][2] else (i+1)%len(nodes)
                    p.drawLine(pt,nodes[end][1])
            for i,pt,control in nodes:
                p.setBrush(G.QColor('#ffac4a' if control else '#4a97fa'))
                p.drawEllipse(pt,3.5,3.5)
        p.end()
    def nodes(self,t):
        path=self.paths[self.index]
        # Closed paths duplicate the first anchor at the end.
        for i in range(path.elementCount()-1):
            e=path.elementAt(i)
            yield i,t.map(C.QPointF(e.x,e.y)),e.isCurveTo() or (i>0 and path.elementAt(i-1).isCurveTo())
    def commit_point(self):
        i=self.index
        path=self.paths[i]
        row=self.d.data['paths'][i]
        # Keep cubic handles for subsequent edits and sample only the changed contour.
        scale=max(1000,8*max(self.before[2:4]))
        poly=path.toSubpathPolygons(G.QTransform.fromScale(scale,scale))[0]
        pts=[(p.x()/scale,p.y()/scale) for p in poly]
        segments=[]
        j=1
        while j<path.elementCount():
            count=3 if path.elementAt(j).isCurveTo() else 1
            segments.append([(path.elementAt(k).x,path.elementAt(k).y) for k in range(j,j+count)])
            j+=count
        changed=dict(row,points=pts,segments=segments)
        valid=V.classify(dict(paths=[changed]))
        if sum(len(r['points']) for r in self.d.data['paths'])-len(row['points'])+len(pts)>25000:
            raise ValueError(self.d.trText('Simplify contour/بسّط المسار'))
        self.undo.append((i,row,self.original,self.d.polys[i]))
        self.d.data['paths'][i]=changed
        self.d.polys[i]=valid[0]
        self.d.back.setEnabled(True)
    def undo_point(self):
        if not self.undo:return
        i,row,original,poly=self.undo.pop()
        self.paths[i]=original
        self.d.data['paths'][i]=row
        self.d.polys[i]=poly
        self.d.back.setEnabled(bool(self.undo))
        self.reselect()
    def hit(self,pos):
        point=self.transforms()[1].inverted()[0].map(pos)
        return min((i for i,p in self.paths.items() if p.contains(point)),
                   key=lambda i:self.d.polys[i].area,default=None)
    def wheelEvent(self,e):
        old=self.zoom
        self.zoom=max(.25,min(24,old*1.18**(e.angleDelta().y()/120)))
        cursor=e.position()-C.QPointF(self.width()/2,self.height()/2)
        self.pan=cursor+(self.pan-cursor)*(self.zoom/old)
        self.update()
    def mousePressEvent(self,e):
        t,a=self.transforms()
        pos=e.position()
        self.start=pos
        self.origin=a.map(C.QPointF())
        self.before=self.d.values()
        self.oldPan=self.pan
        self.drag='move'
        if e.button()==Q.RightButton:self.drag='rotate'
        elif e.button()==Q.MiddleButton:self.drag='pan'
        elif self.d.nodes.isChecked():
            self.drag='select'
            if self.index is not None:
                dist,j=min(((pos-pt).manhattanLength(),j) for j,pt,_ in self.nodes(a))
                if dist<11:
                    self.drag='node'
                    self.node=j
                    self.original=G.QPainterPath(self.paths[self.index])
            if self.drag=='select':
                self.index=self.hit(pos)
                self.update()
        elif any((a.map(C.QPointF(x,y))-pos).manhattanLength()<14 for x in [-.5,.5] for y in [-.5,.5]):
            self.drag='scale'
        self.setCursor(Q.ClosedHandCursor)
    def mouseMoveEvent(self,e):
        if not self.drag:return
        delta=e.position()-self.start
        if delta.manhattanLength()<3:return
        x,y,w,h,r=self.before
        def line(pos):return C.QLineF(self.origin,pos)
        if self.drag=='select':return
        if self.drag=='node':
            path=self.paths[self.index]
            pt=self.transforms()[1].inverted()[0].map(e.position())
            path.setElementPositionAt(self.node,pt.x(),pt.y())
            if self.node==0:path.setElementPositionAt(path.elementCount()-1,pt.x(),pt.y())
            self.reselect()
        elif self.drag=='pan':self.pan=self.oldPan+delta
        elif self.drag=='move':
            self.d.fields['x'].setValue(x+delta.x()/self.scale)
            self.d.fields['y'].setValue(y-delta.y()/self.scale)
        elif self.drag=='rotate':
            self.d.fields['angle'].setValue(r+(line(e.position()).angle()-line(self.start).angle()+180)%360-180)
        else:
            ratio=line(e.position()).length()/max(.001,line(self.start).length())
            self.d.fields['width'].setValue(w*ratio)
            if not self.d.lock.isChecked():self.d.fields['height'].setValue(h*ratio)
        self.update()
    def mouseReleaseEvent(self,e):
        if self.drag=='node' and self.paths[self.index]!=self.original:
            try:self.commit_point()
            except (ValueError,IndexError) as err:
                self.paths[self.index]=self.original
                self.reselect()
                W.QMessageBox.warning(self,'Vector Sketch',str(err))
        if self.drag=='move' and (e.position()-self.start).manhattanLength()<3:
            i=self.hit(e.position())
            if i is not None:
                self.d.selected.symmetric_difference_update([i])
                self.reselect()
        self.drag=None
        self.setCursor(Q.OpenHandCursor)

class Editor(W.QDialog):
    def __init__(self,w,data,support):
        super().__init__(w)
        self.data=data
        t=self.trText=w.t
        self.polys=V.classify(data)
        self.selected=set(data.get('selected',self.polys))
        self.setWindowTitle(t('Vector Sketch/اسكتش متجهي')+'   ·   '+data['filename'])
        lay=workspace_ui.tool_layout(self,'Vector',W.QHBoxLayout)
        self.extent=data['width'],data['height']
        self.board=None
        if support:
            face,frame=artwork.support(*support)
            self.board=G.QPainterPath()
            local=face.copy()
            local.Placement=frame.inverse().multiply(local.Placement)
            for wire in local.Wires:
                pts=wire.discretize(Deflection=.1)
                if not pts:continue
                self.board.moveTo(pts[0].x,pts[0].y)
                for p in pts[1:]:self.board.lineTo(p.x,p.y)
                self.board.closeSubpath()
            self.extent=local.BoundBox.XLength,local.BoundBox.YLength
        panel=W.QWidget();panel.setFixedWidth(264)
        side=W.QVBoxLayout(panel)
        side.setContentsMargins(4,0,4,0)
        self.count=W.QLabel()
        self.finish=W.QPushButton(t('Finish Sketch/إنهاء الاسكتش'))
        self.finish.setObjectName('action')
        self.sheet=Sheet(self)
        lay.addWidget(self.sheet,1);lay.addWidget(panel)
        def note(msg):
            label=W.QLabel(t(msg));label.setWordWrap(True);side.addWidget(label)
        note('Drag to move · Corners resize · Right drag rotates · Wheel zooms · Middle drag pans/اسحب للنقل · الأركان للمقاس · يمين للدوران · البكرة للتقريب والسحب')
        self.fields={}
        form=W.QFormLayout()
        side.addLayout(form)
        self.lock=W.QCheckBox(t('Lock ratio/تثبيت النسبة'))
        self.lock.setChecked(True)
        self.ratio=data['width']/data['height']
        for k,name in [('width','Width/العرض'),('height','Height/الارتفاع'),('x','X'),('y','Y'),('angle','Rotation/الدوران')]:
            spin=w.spin(data[k],.01 if k in ('width','height') else -1e5,k=='angle')
            spin.setKeyboardTracking(False)
            if k!='angle':spin.setSuffix(' mm')
            self.fields[k]=spin
            form.addRow(t(name),spin)
            spin.valueChanged.connect(lambda _,key=k:self.update_field(key))
        side.addWidget(self.lock)
        if support:
            b=W.QPushButton(t('Fit inside board/ملاءمة للوح'))
            b.clicked.connect(self.fit)
            side.addWidget(b)
        note('Click inside an outline to toggle it. Teal areas become the solid or cut./اضغط داخل المحيط لتبديله. الفيروزي هو منطقة البثق أو القطع.')
        side.addWidget(self.count)
        n=len(data['paths'])-len(self.polys)
        if n:note(t('Open or invalid paths excluded/مسارات مفتوحة أو غير صالحة مستبعدة')+'  '+str(n))
        row=W.QHBoxLayout()
        for name,mode in [('All/الكل','all'),('Outline/خارجي','outline'),('Details/تفاصيل','detail')]:
            b=W.QPushButton(t(name))
            b.setAutoDefault(False)
            b.clicked.connect(lambda _,mode=mode:self.select(mode))
            row.addWidget(b)
        side.addLayout(row)
        controls=W.QHBoxLayout()
        self.nodes=W.QCheckBox(t('Edit points/تعديل النقط'))
        self.nodes.toggled.connect(self.point_mode)
        self.back=W.QPushButton(t('Undo point/تراجع نقطة'))
        self.back.setEnabled(False)
        self.back.clicked.connect(self.sheet.undo_point)
        controls.addWidget(self.nodes);controls.addWidget(self.back)
        side.addLayout(controls)
        side.addStretch()
        self.finish.clicked.connect(self.accept)
        self.finish.setDefault(True)
        side.addWidget(self.finish)
        cancel=W.QPushButton(t('Cancel/إلغاء'))
        cancel.clicked.connect(self.reject);side.addWidget(cancel)
        self.resize(min(940,w.width()-30),min(620,w.height()-65))
    def point_mode(self,on):
        self.sheet.index=None
        self.sheet.update()
    @property
    def outside(self):return V.outside(self.polys)
    def select(self,mode):
        self.selected=set(self.polys) if mode=='all' else self.outside if mode=='outline' else set(self.polys)-self.outside
        self.sheet.reselect()
    def values(self):
        return tuple(self.fields[k].value() for k in ('x','y','width','height','angle'))
    def update_field(self,k):
        if k in ('width','height'):
            if self.lock.isChecked():
                other='height' if k=='width' else 'width'
                spin=self.fields[other]
                with C.QSignalBlocker(spin):
                    spin.setValue(self.fields[k].value()*(1/self.ratio if k=='width' else self.ratio))
            else:self.ratio=self.fields['width'].value()/self.fields['height'].value()
        self.sheet.update()
    def fit(self):
        x,y,w,h,a=self.values()
        u,v=self.extent
        c,s=abs(math.cos(math.radians(a))),abs(math.sin(math.radians(a)))
        scale=.9*min(u/(c*w+s*h),v/(s*w+c*h))
        with C.QSignalBlocker(self.fields['width']),C.QSignalBlocker(self.fields['height']):
            self.fields['width'].setValue(w*scale)
            self.fields['height'].setValue(h*scale)
        self.fields['x'].setValue(0);self.fields['y'].setValue(0)
        self.sheet.zoom=1;self.sheet.pan=C.QPointF();self.sheet.update()
    def result_data(self):
        return dict(self.data,selected=sorted(self.selected),**{k:s.value() for k,s in self.fields.items()})

def editor(w,edit=None):
    if w.editing():raise ValueError(w.t('Finish the active sketch first/أنهِ الاسكتش الحالي الأول'))
    support=None
    if edit:
        if edit.VectorFace:support=(edit.VectorFace[0],edit.VectorFace[1][0])
        data=json.loads(edit.VectorData)
    else:
        if w.face:support=(w.d.getObject(w.face[0]),w.face[1])
        path=W.QFileDialog.getOpenFileName(w,w.t('Import Vector/استيراد متجهي'),'','SVG DXF (*.svg *.dxf *.SVG *.DXF)')[0]
        if not path:return
        data=artwork_ui.read_file(w,path,True)
        if not data:return
    dlg=Editor(w,data,support)
    try:
        if dlg.exec():
            s=V.save(w.d,dlg.result_data(),w.plane or 'XY',support,edit)
            w.changed(s);w.ribbon(0);w.v.view('iso')
    finally:dlg.deleteLater()

def solid(w,s,cut,edit=None):
    if cut and not s.VectorFace:raise ValueError(w.t('Select a face before importing for Cut/اختار وش اللوح قبل الاستيراد للقطع'))
    if not edit and any(V.feature(o) for o in s.InList):
        raise ValueError(w.t('Edit the existing operation in the tree/عدّل العملية الموجودة في الشجرة'))
    from feature_panel import PickPanel
    from studio_view import actor
    import vector_display

    class VectorOperation(PickPanel):
        def __init__(self):
            super().__init__(w)
            lay=self.setup('Vector Cut/قطع متجهي' if cut else 'Vector Extrude/بثق متجهي')
            self.depth=w.spin(edit.Depth.Value if edit else 3,.001)
            self.depth.setSuffix(' mm')
            lay.addWidget(W.QLabel(w.t('Depth/العمق')))
            lay.addWidget(self.depth)
            self.through=W.QCheckBox(w.t('Through all/نافذ'))
            if cut:
                self.through.toggled.connect(self.depth.setDisabled)
                self.through.setChecked(edit.Through if edit else True)
                lay.addWidget(self.through)
            self.largest=W.QCheckBox(w.t('Keep largest solid only/احتفظ بأكبر جسم فقط'))
            self.largest.setChecked(bool(edit and getattr(edit,'KeepLargest',False)))
            lay.addWidget(self.largest)
            self.depth.valueChanged.connect(self.queue)
            self.through.toggled.connect(self.preview)
            self.largest.toggled.connect(self.preview)
            self.fitOnce=True

        def render(self):
            depth=self.depth.value()
            through=self.through.isChecked()
            spec=V.prism(s,cut,depth,through)
            count=len(V.parts(spec[0])) if spec else 0
            self.largest.setVisible(count>1)
            if count<=1:
                with C.QSignalBlocker(self.largest):self.largest.setChecked(False)
            names=[s.Name]
            if edit:names.append(edit.Name)
            if s.VectorFace:names.append(s.VectorFace[0].Name)
            self.ghost(names)
            frame=V.frame(s)
            if spec:
                poly,height=spec
                if self.largest.isChecked():poly=max(V.parts(poly),key=lambda p:p.area)
                pts,cells=vector_display.mesh(poly,frame,height)
                preview=actor(pts,cells,(.3,.83,.81))
                preview.PickableOff()
                self.input.r.AddActor(preview)
                self.overlays.append(preview)
                count=len(V.parts(poly))
                volume=poly.area*abs(height)
            else:
                shape=V.build(s,cut,depth,through)
                count=len(shape.Solids)
                volume=shape.Volume
                self.drawShape(shape,(.3,.83,.81))
            self.info.setText(w.t('Solids/مجسمات')+f' × {count}   ·   {volume:.2f} mm³')
            center=s.Shape.BoundBox.Center
            normal=frame.Rotation.multVec(V.V(0,0,-1 if cut else 1))
            if self.depth.isEnabled():
                self.dimension(center,'Depth',self.depth)
                self.handles(center,[self.depth],[normal])
            if self.fitOnce:
                self.frameView('iso')
                self.fitOnce=False

        def commit(self):
            W.QApplication.setOverrideCursor(Q.WaitCursor)
            try:self.result=V.apply(s,cut,self.depth.value(),self.through.isChecked(),edit,self.largest.isChecked())
            finally:W.QApplication.restoreOverrideCursor()
            self.accept()

    dlg=VectorOperation()
    if dlg.exec():
        w.changed(dlg.result)
        w.v.view('iso')

def properties(w,o):
    s=o if V.sketch(o) else o.VectorProfile
    d=json.loads(s.VectorData)
    f=w.fields
    for text in [d['filename'],'%.2f × %.2f mm'%(d['width'],d['height'])]:
        label=W.QLabel(text);label.setWordWrap(True);f.addWidget(label)
    w.button(f,'Edit Vector Sketch/تعديل الاسكتش المتجهي',lambda:editor(w,s),'action')
    if hasattr(s,'PlaneOffset'):
        import panel_import_ui
        w.button(f,'Place panel/موضع اللوح',lambda:panel_import_ui.show(w,s))
    if V.feature(o):
        panel=w.v.panels.get(o.Name)
        count=1 if panel and panel[0].isEqual(o.Shape) else len(o.Shape.Solids)
        f.addWidget(W.QLabel(w.t('Solids/أجسام')+'   × '+str(count)))
        w.button(f,'Edit operation/تعديل العملية',lambda:solid(w,s,o.VectorCut,o))
    elif not any(V.feature(x) for x in s.InList):
        w.button(f,'Extrude/بثق',lambda:w.solid(False))
        if s.VectorFace:w.button(f,'Cut/قطع',lambda:w.solid(True))
