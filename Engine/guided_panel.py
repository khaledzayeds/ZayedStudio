"""Edit the three longitudinal Bezier guides of a quadratic cross-section."""
import math
import FreeCAD as A, Part
from PySide6 import QtCore as C, QtWidgets as W
from feature_panel import PickPanel
import zayed_forms as F

V=A.Vector

class GuidedPanel(PickPanel):
    def __init__(self,w,mode,obj):
        super().__init__(w)
        self.mode,self.obj=mode,obj
        self.resultObject=None
        self.skipped=set()
        self.sources=[s for s in w.visible_objects(w.d) if s!=obj and (not obj or s not in obj.InListRecursive)]
        lay=self.setup('Guided patch/سطح موجّه')
        self.hint=w.t('Select a numbered pole and drag XYZ • three Bezier rails/اختار نقطة واسحب الأسهم • ثلاثة منحنيات بيزيه')
        source=obj or (w.item() if getattr(w.item(),'Operation',None)==mode else None)
        self.points=list(source.Points) if source else [V(x,y,z) for x in (0,20,40,60) for y,z in [(-12,0),(0,4),(12,0)]]
        form=W.QFormLayout()
        lay.addLayout(form)
        self.angle=w.spin(source.Degrees if source else 0,-360,True)
        self.angle.setMaximum(360)
        self.depth=w.spin(source.SignedThickness if source else 0)
        form.addRow(w.t('Rotate Z/دوران Z'),self.angle)
        form.addRow(w.t('Thickness ±/السمك ±'),self.depth)
        for f in (self.angle,self.depth):
            f.setKeyboardTracking(False)
            f.valueChanged.connect(self.queue)
        note=W.QLabel(w.t('0 mm = surface. Edit local XYZ or paste one row per station, left, middle, right./صفر لسطح فقط. عدل الإحداثيات المحلية أو الصق صف لكل مقطع، يسار ووسط ويمين.'))
        note.setWordWrap(True)
        lay.addWidget(note)
        self.number=W.QComboBox()
        form.addRow(w.t('Pole/النقطة'),self.number)
        self.fields=[]
        for name in 'XYZ':
            field=w.spin(0)
            field.setKeyboardTracking(False)
            form.addRow(name,field)
            self.fields.append(field)
            field.valueChanged.connect(self.updatePoint)
        self.number.currentIndexChanged.connect(self.toggle)
        buttons=W.QHBoxLayout()
        lay.addLayout(buttons)
        w.button(buttons,'+ Row/+ صف',self.insert)
        w.button(buttons,'− Row/− صف',self.remove)
        self.data=W.QPlainTextEdit()
        self.data.setLayoutDirection(C.Qt.LeftToRight)
        self.data.setLineWrapMode(W.QPlainTextEdit.NoWrap)
        self.data.setMaximumHeight(90)
        lay.addWidget(self.data)
        w.button(lay,'Use XYZ rows/استخدام الصفوف',self.replace)
        self.autoFit=True
        self.reset(1)

    def reset(self,i):
        with C.QSignalBlocker(self.number):
            self.number.clear()
            self.number.addItems([f'{j//3+1} · {"LMR"[j%3]}' for j in range(len(self.points))])
        self.toggle(i)
        self.syncText()

    def syncText(self):
        self.data.setPlainText('\n'.join('  '.join(' '.join(f'{x:.10g}' for x in p) for p in self.points[i:i+3]) for i in range(0,len(self.points),3)))

    def replace(self):
        try:
            rows=[[float(x) for x in line.replace(',',' ').split()] for line in self.data.toPlainText().splitlines() if line.strip()]
            if not 2<=len(rows)<=10 or any(len(row)!=9 or not all(math.isfinite(x) and abs(x)<=1e6 for x in row) for row in rows):
                raise ValueError()
        except ValueError:
            self.info.setText(self.w.t('2–10 rows, nine numbers each/من صفين إلى عشرة، تسعة أرقام لكل صف'))
            self.apply.setEnabled(False)
            return
        self.points=[V(*r[i:i+3]) for r in rows for i in (0,3,6)]
        self.autoFit=True
        self.reset(1)

    def insert(self):
        if len(self.points)>=30:return
        k=min(self.index//3*3,len(self.points)-6)
        self.points[k+3:k+3]=[(self.points[j]+self.points[j+3])*.5 for j in range(k,k+3)]
        self.reset(k+4)

    def remove(self):
        if len(self.points)<=6:return
        k=self.index//3*3
        del self.points[k:k+3]
        self.reset(min(k+1,len(self.points)-2))

    def toggle(self,i):
        self.index=i
        with C.QSignalBlocker(self.number):self.number.setCurrentIndex(i)
        for f,x in zip(self.fields,self.points[i]):
            with C.QSignalBlocker(f):f.setValue(x)
        self.preview()

    def updatePoint(self):
        self.points[self.index]=V(*[f.value() for f in self.fields])
        self.syncText()
        self.queue()

    def eventFilter(self,obj,event):
        end=obj is self.input and self.drag and event.type()==C.QEvent.MouseButtonRelease
        handled=super().eventFilter(obj,event)
        if end and getattr(self,'draft',False):self.preview()
        return handled

    def render(self):
        angle=self.angle.value()
        rot=A.Rotation(V(0,0,1),angle)
        pts=[rot.multVec(p) for p in self.points]
        self.handles(pts[self.index],self.fields,[rot.multVec(v) for v in (V(1,0,0),V(0,1,0),V(0,0,1))])
        for i,p in enumerate(pts):
            self.callouts.append((p,str(i//3+1)+'LMR'[i%3],i,0,18))
        for i in range(3):
            rail=Part.BezierCurve()
            rail.setPoles(pts[i::3])
            self.markShape(rail.toShape(),i)
        self.args=dict(points=self.points,angle=angle,thickness=self.depth.value())
        # Offset only when the drag ends.
        draft=self.draft=bool(self.drag and self.depth.value())
        shape=F.patch(self.points,angle) if draft else F.build(self.mode,**self.args)
        self.drawShape(shape,(.31,.83,.83),.72)
        if self.autoFit:
            self.autoFit=False
            self.frameView('iso')
        self.info.setText(self.w.t('Surface preview/معاينة السطح') if draft else
                          f'{shape.Volume:.2f} mm³' if shape.Solids else f'{shape.Area:.2f} mm²')

    def commit(self):
        self.resultObject=F.change(self.w.d,self.mode,obj=self.obj,**self.args)
        self.accept()
