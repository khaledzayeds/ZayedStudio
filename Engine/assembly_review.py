"""Non-destructive inspection of the current assembly."""
from PySide6 import QtCore as C,QtWidgets as W
from time import perf_counter
import FreeCAD as A
from feature_panel import Panel
import interference as I
import flat_ui

class Review(Panel):
    def __init__(self,w,objects):
        super().__init__(w)
        t=w.t
        self.objects=objects
        self.parts={o.Name:o for o in objects if o.Shape.Solids}
        if not self.parts:raise ValueError(t('No solid parts/لا توجد قطع مجسمة'))
        self.hint=t('Middle drag to orbit · Select a pair to isolate · Esc restores assembly/اسحب بالبكرة للتدوير · اختار زوج لعزله · Esc لاستعادة التجميع')
        lay=W.QVBoxLayout(self)
        head=W.QLabel(t('Assembly review/مراجعة التجميع'))
        head.setObjectName('toolName')
        lay.addWidget(head)
        self.check=w.button(lay,'Check interference/فحص التداخل',self.scan,'action')
        self.progress=W.QProgressBar()
        self.progress.hide()
        lay.addWidget(self.progress)
        self.info=W.QLabel(t('Visible parts/القطع الظاهرة')+' · '+str(len(self.parts)))
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        self.list=W.QListWidget()
        self.list.setAlternatingRowColors(True)
        self.list.setWordWrap(True)
        self.list.setHorizontalScrollBarPolicy(C.Qt.ScrollBarAlwaysOff)
        self.list.setStyleSheet('QListWidget{background:#131b24;alternate-background-color:#1c2631;color:#dae8ef;border:1px solid #354655;border-radius:5px} QListWidget::item{padding:6px} QListWidget::item:selected{background:#235058;color:#67edda}')
        lay.addWidget(self.list,1)
        self.list.currentRowChanged.connect(self.isolate)
        self.slider=W.QSlider(C.Qt.Horizontal)
        self.slider.setRange(0,200)
        self.slider.valueChanged.connect(self.spread)
        self.amount=W.QLabel()
        lay.addWidget(self.amount)
        lay.addWidget(self.slider)
        row=W.QHBoxLayout()
        lay.addLayout(row)
        w.button(row,'Assemble/تركيب',self.reset)
        w.button(row,'Explode/تفكيك',lambda:self.slider.setValue(100))
        w.button(lay,'Prepare for laser/تجهيز الليزر',self.laser)
        w.button(lay,'Close/إغلاق',self.reject)
        self.camera=self.input.cam.NewInstance()
        self.camera.DeepCopy(self.input.cam)
        self.old={a:(a.GetPosition(),a.GetVisibility()) for a in self.input.items}
        centers={k:o.Shape.BoundBox.Center for k,o in self.parts.items()}
        mean=sum(centers.values(),A.Vector())/len(centers)
        self.delta={k:p-mean for k,p in centers.items()}
        self.owners={}
        self.pending=None
        self.only=None

    def start(self,explode=False):
        self.input.highlightFace()
        self.mount()
        self.list.addItems([o.Label for o in self.parts.values()])
        self.groups=[{name} for name in self.parts]
        self.amount.setText(self.w.t('Explode/تفكيك')+' 0%')
        if explode:self.slider.setValue(100)
        else:self.scan()

    def scan(self):
        if self.pending is not None:
            self.stop(self.w.t('Incomplete · cancelled/فحص غير مكتمل · تم الإلغاء'))
            return
        if self.only or self.slider.value():self.reset()
        self.list.clear()
        self.groups=[]
        self.volumes=[]
        self.info.setText(self.w.t('Checking assembled positions/فحص مواضع التركيب'))
        self.n=len(self.parts)
        self.progress.setRange(0,self.n+self.n*(self.n-1)//2)
        self.progress.setValue(0)
        self.progress.show()
        self.check.setText(self.w.t('Stop/إيقاف'))
        self.pending=self.pairs()
        self.job=self.w.activity.start('Interference check/فحص التداخل')
        self.timer.start(5)

    def pairs(self):
        if getattr(self.w,'scanDocument',None) is not self.w.d:
            self.w.scanDocument=self.w.d
            self.w.scanCache=I.ScanCache()
        yield from self.w.scanCache.run(self.parts.values())

    def stop(self,message):
        self.w.activity.end(self.job)
        self.pending=None
        self.timer.stop()
        self.progress.hide()
        self.info.setText(message)
        self.check.setText(self.w.t('Check interference/فحص التداخل'))

    def preview(self):
        if self.pending is None:return
        end=perf_counter()+.03
        done=self.progress.value()
        try:
            while perf_counter()<end:
                a,b,volume=next(self.pending)
                done+=1
                if volume<=1e-6:continue
                i=next((i for i,v in enumerate(self.volumes) if v<volume),len(self.groups))
                self.volumes.insert(i,volume)
                self.groups.insert(i,{a,b})
                self.list.insertItem(i,f'{self.parts[a].Label}\n× {self.parts[b].Label}\n{volume:.6g} mm³')
        except StopIteration:
            self.progress.setValue(done)
            self.w.activity.step(done,self.progress.maximum())
            self.stop(self.w.t('Pairs checked/أزواج تم فحصها')+f' {self.progress.value()-self.n} · '+
                      self.w.t('Clashes/تداخلات')+f' {len(self.groups)}')
            return
        except Exception as exc:
            self.stop(self.w.t('Incomplete/فحص غير مكتمل')+' · '+str(exc))
            return
        self.progress.setValue(done)
        self.w.activity.step(done,self.progress.maximum())
        self.timer.start(1)

    def pick(self,name,point):
        if not name:self.reset()
        else:
            name=self.owners.get(name,name)
            i=next((i for i,g in enumerate(self.groups) if name in g),-1)
            if i>=0:self.list.setCurrentRow(i)

    def isolate(self,i):
        self.only=self.groups[i] if i>=0 else None
        self.spread(self.slider.value())

    def reset(self):
        self.only=None
        with C.QSignalBlocker(self.list):self.list.setCurrentRow(-1)
        with C.QSignalBlocker(self.slider):self.slider.setValue(0)
        self.spread(0)

    def spread(self,value):
        if not self.owners and any(getattr(o,'LaserOperation','')=='Score' for o in self.objects):
            try:_,self.owners=I.panels.detached(self.objects)
            except Exception as exc:
                self.owners={'':None}
                self.info.setText(str(exc))
        self.amount.setText(self.w.t('Explode/تفكيك')+f' {value}%')
        for a,key in self.input.items.items():
            pos,visible=self.old[a]
            name=self.owners.get(key,key)
            a.SetVisibility(bool(visible and (not self.only or name in self.only) and
                                 (not value or name in self.delta)))
            if name in self.delta:a.SetPosition(*tuple(A.Vector(*pos)+self.delta[name]*(value/100)))
        bounds=[a.GetBounds() for a in self.old if a.GetVisibility() and a.GetBounds()]
        if bounds:
            self.input.r.ResetCamera(tuple((min if i%2==0 else max)(b[i] for b in bounds) for i in range(6)))
        self.input.draw()

    def reject(self):
        if not self.ready:return
        if self.pending is not None:self.stop('')
        for a,(pos,visible) in self.old.items():
            a.SetPosition(*pos)
            a.SetVisibility(visible)
        self.unmount()
        self.input.cam.DeepCopy(self.camera)
        self.input.draw()

    def laser(self):
        self.reject()
        flat_ui.show(self.w)

def show(w,explode=False):
    if w.v.mode or w.pencil.active:raise ValueError(w.t('Finish sketch first/أنه الرسم الأول'))
    objects=w.visible_objects(w.d)
    if not any(o.Shape.Solids for o in objects):
        w.statusBar().showMessage(w.t('Open a model or extrude a sketch first/افتح مجسم أو اعمل بثق لاسكتش الأول'),6000)
        return
    Review(w,objects).start(explode)
