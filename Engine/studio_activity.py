"""Status bar progress for foreground CAD work. No parallel access to the document."""
from functools import wraps
from time import monotonic
from PySide6 import QtWidgets as W,QtCore as C

class Activity(W.QWidget):
    def __init__(self,w):
        super().__init__(w)
        self.w=w
        self.jobs=[]
        row=W.QHBoxLayout(self)
        row.setContentsMargins(4,0,4,0)
        self.text=W.QLabel()
        self.bar=W.QProgressBar()
        self.bar.setFixedSize(110,12)
        self.bar.setTextVisible(False)
        self.bar.setStyleSheet('QProgressBar{background:#334250;border:0;border-radius:4px} QProgressBar::chunk{background:#32c6af;border-radius:4px}')
        row.addWidget(self.text)
        row.addWidget(self.bar)
        w.statusBar().addPermanentWidget(self)
        self.timer=C.QTimer(self)
        self.timer.setInterval(400)
        self.timer.timeout.connect(self.paintStatus)
        self.hide()

    def start(self,title):
        job=[title,monotonic(),0,0,monotonic()]
        self.jobs.append(job)
        self.show()
        self.timer.start()
        self.paintStatus()
        return job

    def step(self,done,total):
        if not self.jobs:return
        job=self.jobs[-1]
        changed=job[3]!=total
        job[2:]=[done,total,monotonic()]
        if changed or done in (0,total) or monotonic()-self.last>.15:
            self.paintStatus()

    def paintStatus(self):
        if not self.jobs:return
        title,start,n,total,last=self.jobs[-1]
        self.last=monotonic()
        detail=f'  {n}/{total}' if total else ''
        if self.last-last>5:detail+=' · '+self.w.t('Waiting for engine/في انتظار المحرك')
        self.bar.setRange(0,total)
        self.bar.setValue(n)
        self.text.setText(self.w.t(title)+detail+f'   {self.last-start:.1f} s')
        self.w.statusBar().layout().activate()
        self.w.statusBar().repaint()
        self.repaint()

    def end(self,job):
        self.jobs=[j for j in self.jobs if j is not job]
        if self.jobs:self.paintStatus()
        else:
            self.timer.stop()
            self.hide()

def busy(title):
    def decorate(fn):
        @wraps(fn)
        def call(self,*args,**kwargs):
            owner=getattr(self,'w',self)
            status=getattr(owner,'activity',None)
            if status is None:return fn(self,*args,**kwargs)
            token=status.start(title)
            try:return fn(self,*args,**kwargs)
            finally:status.end(token)
        return call
    return decorate
