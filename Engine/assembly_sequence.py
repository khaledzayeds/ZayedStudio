"""Conservative axis-aligned order planning and non-destructive playback."""
from PySide6 import QtWidgets as W,QtCore as C
from feature_panel import Panel
import FreeCAD as A
import model as M
import time

DIRECTIONS=('+Z','−Z','+X','−X','+Y','−Y')
def unit(label):
    return A.Vector(*[(1 if label[0]=='+' else -1) if label[1]==axis else 0 for axis in 'XYZ'])

def distances(items):
    lo=[min(getattr(o.Shape.BoundBox,k+'Min') for o in items) for k in 'XYZ']
    hi=[max(getattr(o.Shape.BoundBox,k+'Max') for o in items) for k in 'XYZ']
    return [b-a+5 for a,b in zip(lo,hi)]

def plan(objects):
    """Reverse a greedy disassembly. A swept box overlap means unknown, never impossible."""
    boxes={}
    for o in objects:
        box=o.Shape.BoundBox
        boxes[o.Name]=[(getattr(box,k+'Min'),getattr(box,k+'Max')) for k in 'XYZ']
    def free(name,direction):
        idx='XYZ'.index(direction[1])
        for key,b in boxes.items():
            if key==name:continue
            a=boxes[name]
            if any(min(a[j][1],b[j][1])-max(a[j][0],b[j][0])<1e-6 for j in range(3) if j!=idx):continue
            if direction[0]=='+':
                if b[idx][1]>a[idx][0]+1e-6:return False
            elif b[idx][0]<a[idx][1]-1e-6:return False
        return True
    removed=[]
    while boxes:
        choice=next(((n,k) for n in reversed(boxes) for k in DIRECTIONS if free(n,k)),None)
        if not choice:break
        removed.append(choice)
        del boxes[choice[0]]
    return [(name,'?') for name in boxes]+removed[::-1]

def stored(doc,parts):
    obj=doc.getObject('AssemblySteps')
    if not obj or not hasattr(obj,'PartNames'):return
    rows=list(zip(obj.PartNames,obj.Withdrawal))
    if (len(rows)==len(parts) and {n for n,_ in rows}==set(parts)
        and all(k in DIRECTIONS+('?',) for _,k in rows)):return rows

def save(doc,rows):
    with M.transaction(doc,'Save assembly order'):
        obj=doc.getObject('AssemblySteps')
        if not obj:
            obj=doc.addObject('App::FeaturePython','AssemblySteps')
            obj.addProperty('App::PropertyStringList','PartNames','Assembly')
            obj.addProperty('App::PropertyStringList','Withdrawal','Assembly')
        obj.PartNames=[n for n,k in rows]
        obj.Withdrawal=[k for n,k in rows]

class Sequence(Panel):
    def __init__(self,w):
        super().__init__(w)
        self.parts={o.Name:o for o in w.visible_objects(w.d) if o.Shape.Solids}
        if len(self.parts)<2:raise ValueError(w.t('Two parts required/مطلوب قطعتان'))
        saved=stored(w.d,self.parts)
        self.order=saved or plan(self.parts.values())
        self.spans=distances(self.parts.values())
        self.old={a:(a.GetPosition(),a.GetVisibility()) for a in self.input.items}
        self.hint=w.t('? needs review · Refine checks straight paths on a mesh/؟ تحتاج مراجعة · التدقيق يفحص مسارات مستقيمة على شبكة تقريبية')
        lay=W.QVBoxLayout(self)
        self.info=W.QLabel()
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        self.steps=W.QListWidget()
        lay.addWidget(self.steps)
        self.steps.currentRowChanged.connect(self.select)
        row=W.QHBoxLayout()
        lay.addLayout(row)
        self.up=w.button(row,'↑',lambda:self.reorder(-1))
        self.down=w.button(row,'↓',lambda:self.reorder(1))
        self.direction=W.QComboBox()
        self.direction.addItems(['?',*DIRECTIONS])
        self.direction.activated.connect(self.change)
        row.addWidget(self.direction)
        self.slider=W.QSlider(C.Qt.Horizontal)
        self.slider.setRange(0,len(self.order)*20)
        self.slider.valueChanged.connect(self.display)
        lay.addWidget(self.slider)
        self.play=w.button(lay,'Play · Pause/تشغيل · إيقاف',self.toggle)
        self.saveButton=w.button(lay,'Save order/حفظ الترتيب',self.saveOrder)
        self.resetButton=w.button(lay,'Recalculate/إعادة الحساب',self.resetOrder)
        self.job=None
        self.refined=False
        self.conflicts={}
        self.scan=C.QTimer(self)
        self.scan.timeout.connect(self.advance)
        self.check=w.button(lay,'Refine by shape/تدقيق بالشكل',self.refine)
        w.button(lay,'Close/إغلاق',self.reject)
        self.manual=bool(saved)
        self.timer.setSingleShot(False)
        self.timer.setInterval(60)
        self.mount()
        self.updateList(0)
    def scanning(self,active):
        for item in (self.up,self.down,self.direction,self.saveButton,self.resetButton,self.play,self.steps,self.slider):
            item.setEnabled(not active)
        self.check.setText(self.w.t('Stop check/وقف الفحص' if active else 'Refine by shape/تدقيق بالشكل'))
        if not active:
            self.scan.stop()
            self.job=None

    def refine(self):
        self.timer.stop()
        if self.job is not None:
            self.scanning(False)
            self.info.setText(self.w.t('Stopped · order unchanged/توقف الفحص · الترتيب لم يتغير'))
            return
        import sweep_paths
        self.pendingConflicts={}
        self.job=sweep_paths.refine({n:o.Shape for n,o in self.parts.items()},self.pendingConflicts)
        self.started=time.monotonic()
        self.scanning(True)
        self.scan.start(12)

    def advance(self):
        if self.job is None:return
        start=time.monotonic()
        self.info.setText(self.w.t('Checking mesh/فحص الشكل')+f' · {start-self.started:.1f} s')
        try:
            while time.monotonic()-start<.022:
                result=next(self.job)
                if result is None:continue
                self.scanning(False)
                self.order=result
                self.manual=False
                self.refined=True
                self.conflicts=self.pendingConflicts
                self.updateList(0)
                return
        except Exception as exc:
            self.scanning(False)
            self.info.setText(self.w.t('Review failed/فشل الفحص')+' · '+str(exc))

    def saveOrder(self):
        self.timer.stop()
        save(self.w.d,self.order)
        self.w.dirty=True
        self.w.caption()
        self.info.setText(self.w.t('Order recorded · save the document/سُجل الترتيب · احفظ الملف'))
    def resetOrder(self):
        self.refined=False
        self.order=plan(self.parts.values())
        self.manual=False
        self.updateList(0)
    def updateList(self,index):
        with C.QSignalBlocker(self.steps):
            self.steps.clear()
            for i,(key,axis) in enumerate(self.order,1):
                self.steps.addItem(f'{i:02} · {axis} · '+self.parts[key].Label)
                if self.refined and not self.manual and axis=='?':
                    lines=[self.w.t('Possible blockers/عوائق محتملة')]
                    for k in DIRECTIONS:
                        name=self.conflicts.get((key,k))
                        if name:lines.append(k+' · '+self.parts[name].Label)
                    self.steps.item(i-1).setToolTip('\n'.join(lines))
        self.steps.setCurrentRow(index)
        self.info.setText(self.w.t('Manual order · unverified/ترتيب يدوي غير مفحوص') if self.manual else
                          self.w.t('Mesh estimate · unresolved/تقدير تقريبي · غير محسوم' if self.refined else 'Box check · unresolved/فحص الحدود · غير محسوم')+' '+str(sum(k=='?' for _,k in self.order)))
        self.display()
    def reorder(self,delta):
        i=self.steps.currentRow()
        j=i+delta
        if not 0<=j<len(self.order):return
        self.manual=True
        self.order[i],self.order[j]=self.order[j],self.order[i]
        self.updateList(j)
    def change(self,index):
        i=self.steps.currentRow()
        self.manual=True
        self.order[i]=(self.order[i][0],self.direction.currentText())
        self.updateList(i)
    def select(self,index):
        if index<0:return
        self.timer.stop()
        self.direction.setCurrentText(self.order[index][1])
        self.slider.setValue(20*(index+1))
    def toggle(self):
        if self.timer.isActive():self.timer.stop()
        else:
            if self.slider.value()==self.slider.maximum():self.slider.setValue(0)
            self.timer.start()
    def preview(self):
        self.slider.setValue(self.slider.value()+1)
        if self.slider.value()==self.slider.maximum():self.timer.stop()
    def display(self):
        progress=self.slider.value()/20
        positions={k:(i,axis) for i,(k,axis) in enumerate(self.order)}
        for actor,name in self.input.items.items():
            if name not in positions:continue
            i,axis=positions[name]
            actor.SetVisibility(i<progress)
            p=A.Vector(*self.old[actor][0])
            if axis!='?' and i<progress<i+1:
                p+=unit(axis)*(self.spans['XYZ'.index(axis[1])]*(1+i-progress))
            actor.SetPosition(*tuple(p))
        current=max(0,(self.slider.value()-1)//20)
        with C.QSignalBlocker(self.steps):self.steps.setCurrentRow(current)
        self.direction.setCurrentText(self.order[current][1])
        self.input.draw()
    def pick(self,name,point):
        if self.job is not None:return
        for i,(key,_) in enumerate(self.order):
            if name==key:self.steps.setCurrentRow(i)
    def reject(self):
        if not self.ready:return
        self.scanning(False)
        self.timer.stop()
        for actor,(pos,visible) in self.old.items():
            actor.SetPosition(*pos)
            actor.SetVisibility(visible)
        self.unmount()
        self.input.draw()
