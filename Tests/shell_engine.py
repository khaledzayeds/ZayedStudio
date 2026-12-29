import FreeCAD as A
import model as M,face_finish as F
from pathlib import Path
import math
root=Path(__file__).parent
d=A.newDocument()
d.UndoMode=1
s=M.sketch(d)
M.profile(s,'box',(120,80))
p=M.solid(s,False,40)
def face(o,axis,direction):
    return next('Face%d'%i for i,f in enumerate(o.Shape.Faces,1) if f.normalAt(0,0)[axis]*direction>.999)
top=face(p,2,1)
bot=face(p,2,-1)
side=face(p,0,1)
sh=F.apply(p,'Shell',[top],3)
def volume(x):return 120*80*40-(120-2*x)*(80-2*x)*(40-x)
print('Shell',sh.Shape.Volume,volume(3),flush=True)
assert abs(sh.Shape.Volume-volume(3))<.001
F.apply(p,'Shell',[top],4,edit=sh)
assert abs(sh.Shape.Volume-volume(4))<.001
d.saveAs(str(root/'Shell.FCStd'))
A.closeDocument(d.Name)
d=A.openDocument(str(root/'Shell.FCStd'))
assert abs(d.Shell.Shape.Volume-volume(4))<.001
print('PASS shell reopen',flush=True)
d=A.newDocument()
d.UndoMode=1
s=M.sketch(d)
M.profile(s,'box',(120,80))
p=M.solid(s,False,40)
draft=F.apply(p,'Draft',[side],6,bot)
delta=80*40**2*math.tan(math.radians(6))/2
print('Draft',draft.Shape.Volume,p.Shape.Volume,delta,flush=True)
assert abs(abs(draft.Shape.Volume-p.Shape.Volume)-delta)<.001
old=draft.Shape.Volume
F.apply(p,'Draft',[side],6,bot,True,draft)
assert abs(old+draft.Shape.Volume-2*p.Shape.Volume)<.001
sh=F.apply(draft,'Shell',[face(draft,2,1)],3)
M.resize(p,-1,50)
assert abs(sh.Shape.BoundBox.ZLength-50)<.001
d.saveAs(str(root/'Draft-Shell.FCStd'))
A.closeDocument(d.Name)
d=A.openDocument(str(root/'Draft-Shell.FCStd'))
M.check(d.Body)
assert abs(d.Shell.Shape.BoundBox.ZLength-50)<.001
print('PASS END')
