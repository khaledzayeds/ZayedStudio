"""Numeric input stays on the canvas, including Tab and Escape."""
import math
from PySide6 import QtWidgets as W,QtCore as C
Q=C.Qt

class Input(C.QObject):
    def __init__(self,w):
        super().__init__(w)
        self.w=w;self.v=w.v
        self.label=W.QLabel(self.v,Q.ToolTip|Q.FramelessWindowHint)
        self.label.setAttribute(Q.WA_ShowWithoutActivating)
        self.label.setAttribute(Q.WA_TransparentForMouseEvents)
        self.label.setLayoutDirection(Q.LeftToRight)
        self.label.setStyleSheet('background:#102738;color:#69edd9;border:1px solid #49c8ba;padding:6px;font: bold 14px Segoe UI')
        self.reset()
        self.v.installEventFilter(self)
    def reset(self):
        self.label.hide()
        self.values=['',''];self.index=0;self.pos=None;self.live=None
    def context(self):
        p=self.w.pencil
        if p.active and p.tool=='Line' and p.tip is not None and p.end is None:return 'Line',p.tip
        if self.v.mode in ('Rectangle','Circle') and self.v.anchor:return self.v.mode,self.v.anchor
        return '',None
    def show(self,pos):
        kind,a=self.context()
        if not kind:return self.reset()
        self.pos=pos
        b=self.w.pencil.snapped(pos)[0] if kind=='Line' else self.v.point(pos)
        dx,dy=b[0]-a[0],b[1]-a[1]
        if kind=='Rectangle':names=['W','H'];self.live=[dx,dy]
        elif kind=='Circle':names=['Ø'];self.live=[2*math.hypot(dx,dy)]
        else:names=['L','°'];self.live=[math.hypot(dx,dy),math.degrees(math.atan2(dy,dx))]
        self.index=min(self.index,len(names)-1)
        parts=[]
        for i,name in enumerate(names):
            n=self.values[i] or ('%.3f'%self.live[i]).rstrip('0').rstrip('.')
            part=name+' '+n
            parts.append('[ '+part+' ]' if i==self.index else part)
        self.label.setText('    '.join(parts)+'    '+('Tab  ' if len(names)>1 else '')+'↵')
        self.label.adjustSize()
        x=max(0,min(self.v.width()-self.label.width(),int(pos.x())+18))
        y=max(0,min(self.v.height()-self.label.height(),int(pos.y())+22))
        self.label.move(self.v.mapToGlobal(C.QPoint(x,y)))
        self.label.show()
    def accept(self):
        kind,a=self.context()
        try:vals=[float(self.values[i] or n) for i,n in enumerate(self.live)]
        except ValueError:return self.invalid()
        if any(not math.isfinite(n) or abs(n)>1e6 for n in vals):return self.invalid()
        if kind=='Rectangle':
            if min(map(abs,vals))<.01:return self.invalid()
            b=a[0]+vals[0],a[1]+vals[1]
        elif kind=='Circle':
            if vals[0]<=0:return self.invalid()
            b=a[0]+vals[0]*.5,a[1]
        else:
            length,angle=vals
            if length<=0:return self.invalid()
            t=math.radians(angle)
            b=(a[0]+length*round(math.cos(t),14),a[1]+length*round(math.sin(t),14))
            p=self.w.pencil
            p.typed[len(p.segs)]=(length,angle if self.values[1] else None)
            p.segs.append((a,b,None))
            p.tip=b
            self.reset()
            p.update()
            return
        self.reset()
        self.v.cancel()
        self.v.drawn.emit(kind,a,b)
    def invalid(self):
        self.w.statusBar().showMessage(self.w.t('Check size or angle/راجع المقاس أو الزاوية'),4000)
    def eventFilter(self,obj,e):
        E=C.QEvent;t=e.type()
        if t in (E.Hide,E.FocusOut):self.reset()
        if t==E.MouseButtonPress:self.reset()
        if t==E.MouseMove:
            self.show(e.position())
            return False
        if t not in (E.KeyPress,E.ShortcutOverride):return False
        kind,a=self.context()
        if not kind:return False
        key=e.key()
        char=e.text().translate(str.maketrans('٠١٢٣٤٥٦٧٨٩,٫','0123456789..'))
        if key==Q.Key_Escape:
            self.reset()
            return False
        numeric=len(char)==1 and char in '0123456789.-'
        if not numeric and key!=Q.Key_Tab and not (any(self.values) and key in (Q.Key_Backspace,Q.Key_Return,Q.Key_Enter)):
            return False
        e.accept()
        if t==E.ShortcutOverride:return True
        if self.pos is None:self.show(self.v.mapFromGlobal(self.v.cursor().pos()))
        if key==Q.Key_Tab:self.index=(self.index+1)%len(self.live)
        elif key==Q.Key_Backspace:self.values[self.index]=self.values[self.index][:-1]
        elif numeric:
            current=self.values[self.index]
            if (char=='-' and current) or (char=='.' and '.' in current):return True
            self.values[self.index]+=char
        else:
            self.w.run(self.accept)
            return True
        self.show(self.pos)
        return True
