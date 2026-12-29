"""A read-only folding study. Frames never touch the document or call OCCT."""
from PySide6 import QtCore as C,QtWidgets as W
from vtkmodules.util.numpy_support import vtk_to_numpy
from Core.flex import timeline
from studio_view import Canvas,actor
from flex_rig import Rig
import wood,wood_view,wood_bend as B
import living_hinge as H
import hinge_ui as HU
Q=C.Qt

def slider():
    s=W.QSlider(Q.Horizontal)
    s.setRange(0,1000)
    s.setLayoutDirection(Q.LeftToRight)
    s.setMinimumHeight(24)
    return s

def silent(s,value):
    with C.QSignalBlocker(s):s.setValue(value)

def highlight(text):
    label=W.QLabel(text)
    label.setStyleSheet('color:#61e5cf;font-size:15px;font-weight:600')
    return label

class Player(W.QDialog):
    def __init__(self,w,rig):
        super().__init__(w)
        self.w=w
        self.rig=rig
        self.setWindowTitle('Zayed Studio   •   '+w.t('Fold study/معاينة الطي'))
        self.setStyleSheet(w.styleSheet()+"""
            QSlider::groove:horizontal{background:#39516a;height:5px;border-radius:2px}
            QSlider::sub-page:horizontal{background:#41cbb7;border-radius:2px}
            QSlider::handle:horizontal{background:#8efce5;width:13px;margin:-5px 0;border-radius:6px}
            """)
        size=w.screen().availableGeometry()
        self.resize(min(1220,size.width()-40),min(675,size.height()-55))
        self.timer=C.QTimer(self)
        self.timer.setInterval(25)
        self.timer.timeout.connect(self.tick)
        self.clock=C.QElapsedTimer()
        self.playing=False
        lay=W.QVBoxLayout(self)
        head=W.QHBoxLayout()
        lay.addLayout(head)
        head.addWidget(highlight(w.t('FOLD STUDY/معاينة الطي')))
        head.addWidget(W.QLabel('   •   '+rig.board.BoardMaterial+'   ·   %.2f mm'%rig.board.Length.Value))
        head.addStretch()
        self.v=Canvas(self)
        for label,code in [('ISO','iso'),('Top/علوي','top'),('Front/أمامي','front'),('Fit/احتواء','fit')]:
            w.button(head,label,lambda c=code:self.v.view(c))
        self.closeButton=w.button(head,'Close/إغلاق',self.accept)
        mid=W.QHBoxLayout()
        lay.addLayout(mid,1)
        mid.addWidget(self.v,1)
        scroll=W.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedWidth(258)
        widget=W.QWidget()
        scroll.setWidget(widget)
        mid.addWidget(scroll)
        pane=W.QVBoxLayout(widget)
        pane.addWidget(highlight(w.t('Bend sequence/ترتيب الثنيات')))
        self.sequence=W.QComboBox()
        self.sequence.addItems([w.t('Together/مع بعض'),w.t('In tree order/بترتيب الشجرة')])
        pane.addWidget(self.sequence)
        self.sequence.currentIndexChanged.connect(self.scrub)
        self.rows=[]
        for i,o in enumerate(rig.seq):
            pane.addSpacing(10)
            label=highlight(o.Label)
            pane.addWidget(label)
            vals=H.settings(o)
            pane.addWidget(W.QLabel(w.t(HU.labels[H.PATTERNS.index(vals[0])])+'   •   R %.2f'%o.InnerRadius.Value))
            s=slider()
            pane.addWidget(s)
            self.rows.append((s,label))
            s.valueChanged.connect(self.individual)
        pane.addStretch()
        self.slots=W.QCheckBox(w.t('Show slots/إظهار الشقوق'))
        self.slots.setChecked(True)
        self.slots.toggled.connect(self.showSlots)
        self.slots.setEnabled(bool(rig.groups[-1][1]))
        pane.addWidget(self.slots)
        w.button(pane,'Saved pose/وضع المشروع',self.reset)
        controls=W.QHBoxLayout()
        lay.addLayout(controls)
        controls.setDirection(W.QBoxLayout.LeftToRight)
        self.play=w.button(controls,'Play/تشغيل',self.toggle,'action')
        self.play.setMinimumWidth(83)
        w.button(controls,'Flat/فرد',lambda:self.seek(0))
        self.master=slider()
        self.master.valueChanged.connect(self.scrub)
        controls.addWidget(self.master,1)
        self.progress=highlight('0 %')
        self.progress.setMinimumWidth(58)
        controls.addWidget(self.progress)
        w.button(controls,'Folded/طي',lambda:self.seek(1000))
        self.speed=W.QComboBox()
        self.speed.addItems(['0.5×','1×','2×'])
        self.speed.setCurrentIndex(1)
        controls.addWidget(self.speed)
        tip=W.QLabel(w.t('Drag to orbit • Scroll to zoom • Geometric preview only, no stress or collision analysis/اسحب للدوران والعجلة للتقريب • معاينة هندسية فقط بدون تحليل إجهاد أو تصادم'))
        tip.setStyleSheet('color:#aac0d3;padding:3px')
        lay.addWidget(tip)
        for button in self.findChildren(W.QPushButton):button.setAutoDefault(False)
        self.mesh=[]
        self.parts=[]
        def bind(span,faces,color,lines):
            if not faces:return
            a=actor(rig.flat[span],faces,color,lines)
            if not lines:wood_view.shade(a,rig.board,rig.flat[span],local=True)
            a.PickableOff()
            self.v.r.AddActor(a)
            mapper=a.GetMapper()
            data=mapper.GetInput() if lines else mapper.GetInputAlgorithm().GetInput()
            pts=data.GetPoints()
            self.mesh.append((span,pts,vtk_to_numpy(pts.GetData())))
            self.parts.append(a)
        bind(slice(0,rig.count),rig.faces,wood.materials[rig.board.BoardMaterial],False)
        for span,paths in rig.groups:bind(span,paths,(.055,.075,.10),True)
        self.v.bounds=rig.bounds()
        self.v.cam.SetPosition(-.58,-1.5,1.15)
        self.v.cam.SetViewUp(0,0,1)
        self.v.r.ResetCamera(self.v.bounds)
        self.v.cam.SetParallelScale(self.v.cam.GetParallelScale()*.76)
        self.ready=False
        C.QTimer.singleShot(0,self.initialize)
    def initialize(self):
        if not self.isVisible():return
        self.v.Initialize()
        self.ready=True
        self.reset()
    def reset(self):
        self.pause()
        self.render(self.rig.initial)
    def showSlots(self,on):
        if len(self.parts)==3:
            self.parts[2].SetVisibility(on)
            self.v.draw()
    def render(self,factors):
        self.factors=list(factors)
        if not self.ready:return
        data=self.rig.motion.pose(factors)
        for span,pts,coords in self.mesh:
            coords[:]=data[span]
            pts.Modified()
        for (s,label),o,t in zip(self.rows,self.rig.seq,factors):
            silent(s,round(t*1000))
            label.setText(o.Label+'   ·   %.1f°'%(o.BendAngle*t))
        progress=sum(factors)/len(factors)
        silent(self.master,round(progress*1000))
        self.progress.setText('%.1f %%'%(progress*100))
        self.v.draw()
    def individual(self):
        self.pause()
        self.render([s.value()/1000 for s,_ in self.rows])
    def seek(self,n):
        self.pause()
        self.render(timeline(n/1000,len(self.rows),self.sequence.currentIndex()))
    def scrub(self):
        self.seek(self.master.value())
    def pause(self):
        self.timer.stop()
        self.playing=False
        self.play.setText(self.w.t('Play/تشغيل'))
    def toggle(self):
        if self.playing:return self.pause()
        if self.master.value()==1000:self.seek(0)
        self.playing=True
        self.play.setText(self.w.t('Pause/إيقاف'))
        self.clock.start()
        self.timer.start()
    def tick(self):
        step=self.clock.restart()/5000*(.5,1,2)[self.speed.currentIndex()]
        value=min(1.,self.master.value()/1000+step)
        self.render(timeline(value,len(self.rows),self.sequence.currentIndex()))
        if self.master.value()==1000:self.pause()
    def done(self,result):
        self.pause()
        super().done(result)

def study(w):
    rig=Rig(B.features(w.d))
    dlg=Player(w,rig)
    try:dlg.exec()
    finally:
        dlg.timer.stop()
        dlg.v.Finalize()
        dlg.deleteLater()
