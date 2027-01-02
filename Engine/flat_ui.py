"""Inspect generated contours before exporting them at sheet coordinates."""
from PySide6 import QtCore as C, QtWidgets as W, QtGui as G
from Core import flat_layout as L
import flat_parts as F
import workspace_ui
from studio_activity import busy


class Layout(W.QDialog):
    def __init__(self,w):
        super().__init__(w)
        self.w=w
        t=w.t
        self.setWindowTitle(t('Prepare for laser/تجهيز الليزر'))
        self.resize(810,520)
        lay=workspace_ui.tool_layout(self,'DXF')
        row=W.QHBoxLayout()
        lay.addLayout(row)
        self.values=[]
        for label,val in [('Width/عرض',600),('Height/ارتفاع',400),('Stock/سمك',3),('Gap/فاصل',3)]:
            row.addWidget(W.QLabel(t(label)))
            field=w.spin(val,0 if label.startswith('Gap') else .01)
            field.setDecimals(2)
            field.setSuffix(' mm')
            self.values.append(field)
            row.addWidget(field)
        self.turn=W.QCheckBox(t('Allow 90°/تدوير ٩٠°'))
        self.kerf=w.spin(0,0)
        self.kerf.setSuffix(' mm')
        self.kerf.setSingleStep(.01)
        self.kerf.valueChanged.connect(self.invalidate)
        row.addWidget(W.QLabel(t('Kerf/عرض القطع')))
        row.addWidget(self.kerf)
        self.turn.setChecked(True)
        row.addWidget(self.turn)
        self.scene=W.QGraphicsScene(self)
        self.view=W.QGraphicsView(self.scene)
        self.view.setRenderHint(G.QPainter.Antialiasing)
        self.view.setMinimumSize(480,260)
        self.parts=W.QComboBox()
        self.parts.currentIndexChanged.connect(self.focusPart)
        lay.addWidget(self.parts)
        lay.addWidget(self.view,1)
        self.info=W.QLabel()
        lay.addWidget(self.info)
        self.footer=footer=W.QHBoxLayout()
        lay.addLayout(footer)
        self.build=w.button(footer,'Arrange/توزيع',self.arrange,'action')
        self.outputs=[w.button(footer,ext.upper(),lambda ext=ext:self.export(ext)) for ext in ('dxf','svg')]
        w.button(footer,'Close/إغلاق',self.reject)
        self.cached=None
        for field in self.values:field.valueChanged.connect(self.invalidate)
        self.turn.toggled.connect(self.invalidate)
        self.invalidate()

    def invalidate(self):
        self.parts.clear()
        self.parts.setEnabled(False)
        self.scene.clear()
        self.placed=[]
        if hasattr(self,'nextStep'):self.nextStep.setEnabled(False)
        for b in self.outputs:b.setEnabled(False)
        self.info.setText(self.w.t('Flat plates · Artwork engraving in blue · Kerf affects cuts only/ألواح مسطحة · نقش الزخرفة بالأزرق · التعويض للقص فقط'))

    def focusPart(self,index):
        if index<0:return
        if index==0:rect=self.scene.sceneRect()
        else:
            a,b,x,y=self.placed[index-1][2]
            rect=C.QRectF(a,self.scene.height()-y,x-a,y-b).adjusted(-2,-2,2,2)
        self.view.fitInView(rect,C.Qt.KeepAspectRatio)

    @busy('Flattening and arranging/فرد وتوزيع القطع')
    def arrange(self):
        self.invalidate()
        width,height,t,gap=[f.value() for f in self.values]
        try:
            key=t,self.kerf.value()
            if not self.cached or self.cached[0]!=key:
                self.cached=key,F.extract(self.w.visible_objects(self.w.d),*key)
            self.placed=L.pack(self.cached[1],width,height,gap,self.turn.isChecked())
            self.scene.setSceneRect(0,0,width,height)
            self.scene.addRect(0,0,width,height,G.QPen(G.QColor('#748996'),0),G.QBrush(G.QColor('#15222c')))
            for name,loops,_ in self.placed:
                path=G.QPainterPath()
                for points in loops:
                    path.moveTo(*points[0])
                    for x,y in points[1:]:path.lineTo(x,y)
                    path.closeSubpath()
                item=self.scene.addPath(path,G.QPen(G.QColor('#f3d6a0'),0),G.QBrush(G.QColor('#ae7947')))
                item.setTransform(G.QTransform(1,0,0,-1,0,height))
                item.setToolTip(name)
                if loops.marks:
                    marks=G.QPainterPath()
                    for points in loops.marks:
                        marks.moveTo(*points[0])
                        for x,y in points[1:]:marks.lineTo(x,y)
                    pen=G.QPen(G.QColor('#42caff'),1.5)
                    pen.setCosmetic(True)
                    overlay=self.scene.addPath(marks,pen)
                    overlay.setTransform(item.transform())
                    overlay.setToolTip(name+' · ENGRAVE')
            self.parts.addItem(self.w.t('Full sheet/اللوح بالكامل'))
            for i,(name,loops,(x,y,a,b)) in enumerate(self.placed,1):
                self.parts.addItem(f'{i:02} · {name}   {a-x:.2f} × {b-y:.2f} mm    CUT {len(loops)}    ENGRAVE {len(loops.marks)}')
            self.parts.setEnabled(True)
            self.info.setText(self.w.t('Parts/قطع')+f'  {len(self.placed)}   ·   '+self.w.t('Contours/مسارات')+
                              f'  CUT {sum(len(p[1]) for p in self.placed)}   ·   ENGRAVE {sum(len(p[1].marks) for p in self.placed)}   ·   '+self.w.t('Kerf/عرض القطع')+f' {key[1]:g} mm')
            if hasattr(self,'nextStep'):self.nextStep.setEnabled(True)
            for b in self.outputs:b.setEnabled(True)
        except Exception as exc:
            self.info.setText(str(exc))

    @busy('Exporting sheet/تصدير اللوح')
    def export(self,ext):
        if not self.placed or not self.parts.isEnabled():return
        filename=self.w.output(ext)
        if filename:
            L.write(filename,self.placed,*[f.value() for f in self.values[:2]])
            self.info.setText(str(filename))


def show(w,nesting=False):
    if w.v.mode or w.pencil.active:
        raise ValueError(w.t('Finish the current tool first/أنه العملية الحالية أولاً'))
    dlg=Layout(w)
    if nesting:
        def manufacture():
            w.ribbon(5)
            nextStep.hide()
            for b in dlg.outputs:b.show()
        nextStep=w.button(dlg.footer,'Manufacture/تصنيع',manufacture,'action')
        for b in dlg.outputs:b.hide()
        nextStep.setEnabled(False)
        dlg.nextStep=nextStep
    dlg.exec()
    dlg.deleteLater()
