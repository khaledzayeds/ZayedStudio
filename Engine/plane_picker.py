"""Interactive isometric reference plane chooser for the sketch command."""
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W
Q=C.Qt
P=C.QPointF

class Planes(W.QWidget):
    def __init__(self,w,parent):
        super().__init__(parent)
        self.w=w
        self.setMouseTracking(True)
        self.setFocusPolicy(Q.StrongFocus)
        self.hot='XY'
        self.polys={}
        self.labels={}
        self.panel=W.QWidget()
        w.pages.addWidget(self.panel)
        layout=W.QVBoxLayout(self.panel)
        self.title=W.QLabel()
        self.title.setObjectName('toolName')
        layout.addWidget(self.title)
        self.options={}
        for key in ('XY','XZ','YZ'):
            b=W.QPushButton()
            b.setCheckable(True)
            b.clicked.connect(lambda checked=False,k=key:self.choose(k))
            self.options[key]=b
            layout.addWidget(b)
        self.back=W.QPushButton()
        self.back.clicked.connect(self.closePicker)
        layout.addWidget(self.back)
        layout.addStretch()

    def showPicker(self):
        w=self.w
        self.names={'XY':w.t('Top/علوي'),'XZ':w.t('Front/أمامي'),'YZ':w.t('Right/جانبي')}
        self.title.setText(w.t('Sketch plane/مستوى الرسم'))
        self.back.setText(w.t('Cancel   Esc/إلغاء   Esc'))
        for k,b in self.options.items():b.setText(self.names[k]+'    '+k)
        self.highlight(w.plane or 'XY')
        w.tools.show()
        w.canvasStack.setCurrentWidget(self)
        w.managerPage(True)
        self.setFocus()
        w.statusBar().showMessage(w.t('Pick a plane · Esc to return to the model/اختار مستوى أو اضغط Esc للرجوع للمجسم'))

    def closePicker(self):
        w=self.w
        if w.canvasStack.currentWidget() is not self:return
        w.canvasStack.setCurrentWidget(w.v)
        w.managerPage(False)
        w.statusBar().clearMessage()
        w.v.setFocus()
        w.v.draw()

    def choose(self,key):
        self.closePicker()
        import classic_ui
        classic_ui.select(self.w,self.w.references[key])

    def highlight(self,key):
        self.hot=key
        for k,b in self.options.items():b.setChecked(key==k)
        self.update()

    def paintEvent(self,event):
        p=G.QPainter(self)
        p.setRenderHint(G.QPainter.Antialiasing)
        o=P(self.width()/2,self.height()/2)
        d=min(self.width()/3.9,self.height()/2.64)
        bg=G.QRadialGradient(o,d*2.5)
        bg.setColorAt(0,'#26394e');bg.setColorAt(1,'#101a27')
        p.fillRect(self.rect(),bg)
        x,y,z=P(.84,.36)*d,P(.84,-.36)*d,P(0,-.84)*d
        colors={'XZ':'#79baff','YZ':'#f6ca74','XY':'#39edce'}
        for k,a,b in [('XZ',x,z),('YZ',y,z),('XY',x,y)]:
            poly=G.QPolygonF([o-a-b,o+a-b,o+a+b,o-a+b])
            self.polys[k]=poly
            color=G.QColor(colors[k])
            p.setPen(G.QPen(color,2 if self.hot==k else 1))
            color.setAlpha(61 if self.hot==k else 16)
            p.setBrush(color)
            p.drawPolygon(poly)
            if self.hot==k:
                color.setAlpha(75);p.setPen(G.QPen(color,1))
                for i in range(-9,10):
                    for u,v in [(a,b),(b,a)]:
                        m=o+u*(i/10)
                        p.drawLine(m-v,m+v)
        p.setFont(G.QFont('Segoe UI',11,600))
        for k,v in [('XZ',P(-1.22,-.91)),('YZ',P(1.22,-.91)),('XY',P(1.46,-.22))]:
            a=o+v*d
            r=C.QRectF(a.x()-57,a.y()-15,114,30)
            self.labels[k]=r
            p.setBrush(G.QColor('#122334'));p.setPen(G.QColor(colors[k]))
            p.drawRoundedRect(r,5,5)
            p.drawText(r,Q.AlignCenter,self.names[k]+' · '+k)
        for axis,v,color in [('X',x,'#ff6379'),('Y',y,'#63ed88'),('Z',z,'#52adff')]:
            tip=o+v*.74
            p.setPen(G.QPen(G.QColor(color),3))
            p.drawLine(o,tip)
            unit=v/d
            side=P(-unit.y(),unit.x())
            for sign in (-1,1):p.drawLine(tip,tip-unit*13+side*sign*5)
            p.drawText(tip+unit*24+P(-5,5),axis)
        p.setPen(Q.NoPen);p.setBrush(Q.white);p.drawEllipse(o,4,4)
        p.end()

    def hit(self,pos):
        for k,r in self.labels.items():
            if r.contains(pos):return k
        for k in ('XY','XZ','YZ'):
            if k in self.polys and self.polys[k].containsPoint(pos,Q.OddEvenFill):return k

    def mouseMoveEvent(self,event):
        key=self.hit(event.position())
        if key!=self.hot:self.highlight(key)
        self.setCursor(Q.PointingHandCursor if key else Q.ArrowCursor)

    def mousePressEvent(self,event):
        key=self.hit(event.position())
        if event.button()==Q.LeftButton and key:self.choose(key)
        elif event.button()==Q.RightButton:self.closePicker()

    def keyPressEvent(self,event):
        if event.key()==Q.Key_Escape:self.closePicker()
        elif event.key() in (Q.Key_Return,Q.Key_Enter) and self.hot:self.choose(self.hot)
        else:super().keyPressEvent(event)
