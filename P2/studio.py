# -*- coding: utf-8 -*-
import os,sys,json,traceback,time,math,functools

def batched(fn):
    @functools.wraps(fn)
    def wrapper(self,*args,**kwargs):
        redraw=self.win.updatesEnabled()
        if redraw:self.win.setUpdatesEnabled(False)
        try:return fn(self,*args,**kwargs)
        finally:
            if redraw:self.win.setUpdatesEnabled(True)
    return wrapper
from pathlib import Path
from PySide import QtCore as C, QtGui as G, QtWidgets as W
import FreeCAD as App, FreeCADGui as Gui
import model as M
import box_ui
import forms_ui as forms
import workshop_ui as workshop
Q=C.Qt
root=Path(__file__).resolve().parent
cat=json.loads((root/'catalog.json').read_text(encoding='utf8'))
tabs=cat['tabs']
tabs[1][2][:0]=['New Sketch/اسكتش جديد','Finish/إنهاء','Edit Sketch/تعديل الرسم','Sized box/مستطيل بأبعاد','Sized circle/دائرة بأبعاد']
tabs[1][2].pop()
tabs[1][2].insert(8,tabs[1][2].pop(next(i for i,s in enumerate(tabs[1][2]) if s.startswith('Dimension/'))))
native=dict(Line='CreateLine',Polyline='CreatePolyline',Rectangle='CreateRectangle',Circle='CreateCircle',Arc='CreateArc',Ellipse='CreateEllipseByCenter',Polygon='CreateRegularPolygon',Spline='CreateBSpline',Slot='CreateSlot',Dimension='Dimension',Coincident='ConstrainCoincident',Parallel='ConstrainParallel',Tangent='ConstrainTangent',Equal='ConstrainEqual',Horizontal='ConstrainHorizontal',Vertical='ConstrainVertical',Perpendicular='ConstrainPerpendicular',Construction='ToggleConstruction',Project='Projection',Trim='Trimming',Extend='Extend',Mirror='Symmetry')
labels={'Width':'Width/العرض','Height':'Height/الارتفاع','CenterX':'Center X/مركز س','CenterY':'Center Y/مركز ص','Diameter':'Diameter/القطر','Depth':'Depth/العمق','Length':'Length/طول البثق','Radius':'Radius/نصف القطر'}
tabs[11][2].insert(0,'Single bend/صاج بثنية')
special={21:[s.split('/')[0] for s in tabs[21][2]],11:['Single bend','Edit Bend','Reverse','Fold','Unfold','Flat pattern','Strip DXF'],18:['DXF'],13:['Finger'],0:['New','Open','Save','Save as','Undo','Redo'],1:['New Sketch','Finish','Edit Sketch','Sized box','Sized circle'],5:['Extrude','Cut'],8:['Rebuild']}
special.update(forms.live)
special[5]+=forms.live[24][:4]
from ribbon import style,glyph
def log(s):
    with (root/'studio.log').open('a',encoding='utf8') as f: print(time.strftime('%H:%M:%S'),s,file=f)
def layout(w,vert=False,margin=0,gap=3):
    lay=(W.QVBoxLayout if vert else W.QHBoxLayout)(w)
    lay.setContentsMargins(margin,margin,margin,margin)
    lay.setSpacing(gap)
    return lay
def clear(lay):
    while lay.count():
        w=lay.takeAt(0).widget()
        if w:w.hide();w.deleteLater()
def text(s,color=None):
    w=W.QLabel(s)
    if color in ('#ffcc7d','#ffcf84','#ffcb81'):color='#915502'
    elif color in ('#6ce7cc','#69e4ce'):color='#145b93'
    if color:w.setStyleSheet('color:'+color+';font-weight:600;padding:4px')
    return w
def icon(i):
    # Original stroke paths from the two-language studio mockup.
    import re
    im=G.QPixmap(30,30)
    im.fill(Q.transparent)
    p=G.QPainter(im)
    p.setRenderHint(G.QPainter.Antialiasing)
    p.scale(1.2,1.2)
    p.setPen(G.QPen(G.QColor('#1767a8'),1.55))
    path=G.QPainterPath()
    for cmd,data in re.findall('([A-Z])([^A-Z]*)',cat['icons'][i%len(cat['icons'])]):
        nums=[float(n) for n in data.split()]
        if cmd=='M':path.moveTo(*nums)
        elif cmd=='L':path.lineTo(*nums)
        elif cmd=='V':path.lineTo(path.currentPosition().x(),nums[0])
        elif cmd=='H':path.lineTo(nums[0],path.currentPosition().y())
        elif cmd=='Q':path.quadTo(*nums)
        elif cmd=='A':path.addEllipse(C.QRectF(6,6,12,12))
        elif cmd=='Z':path.closeSubpath()
    p.drawPath(path)
    p.end()
    return G.QIcon(im)
class Studio:
    def __init__(self):
        self.win=Gui.getMainWindow()
        self.ar=True
        self.tab=1
        self.selected=''
        self.key=None
        self.testing=False
        self.editName=''
        self.menu=self.win.menuBar()
        self.host=False
        self.commands=set(Gui.listCommands())
        self.icons=[icon(i) for i in range(len(cat['icons']))]
        self.prev=[w for w in self.win.findChildren(W.QToolBar) if w.parent()==self.win and w.isVisible()]
        self.docks=[w for w in self.win.findChildren(W.QDockWidget) if w.parent()==self.win and w.isVisible()]
        self.top,self.upper=self.bar('ZayedRibbon',Q.TopToolBarArea)
        self.bot,self.lower=self.bar('ZayedRoadmap',Q.BottomToolBarArea)
        self.left,self.treebox=self.dock('ZayedTree',218)
        self.right,self.fields=self.dock('ZayedProperties',252)
        self.timer=C.QTimer(self.win)
        self.timer.timeout.connect(self.tick)
        self.shell()
        self.timer.start(950)
        self.trimHost()
        self.win.setWindowIcon(self.icons[0])
        log('ready '+str([(k,self.native(k)) for k in native]))
    def t(self,s):
        return s.split('/',1)[-1 if self.ar else 0]
    def run(self,fn):
        try:return fn()
        except Exception as e:
            log(traceback.format_exc())
            if self.testing:raise
            W.QMessageBox.warning(self.win,'Zayed Studio',str(e))
    def button(self,name,fn,hot=False):
        b=W.QPushButton(self.t(name))
        b.setProperty('hot',hot)
        b.clicked.connect(lambda checked=False:self.run(fn))
        return b
    def bar(self,name,area):
        b=W.QToolBar(name,self.win)
        b.setObjectName(name)
        b.setMovable(False)
        b.setFloatable(False)
        b.setStyleSheet('QToolBar{border:none;background:#f5f7fa;spacing:0;padding:0}')
        w=W.QWidget()
        w.setObjectName('bar');w.setStyleSheet(style)
        w.setSizePolicy(W.QSizePolicy.Expanding,W.QSizePolicy.Preferred)
        b.addWidget(w)
        self.win.addToolBar(area,b)
        return b,layout(w,True,2)
    def dock(self,name,width):
        dock=W.QDockWidget(name,self.win)
        dock.setObjectName(name)
        dock.setFeatures(W.QDockWidget.NoDockWidgetFeatures)
        dock.setTitleBarWidget(W.QWidget())
        w=W.QWidget()
        w.setObjectName('panel');w.setStyleSheet(style)
        w.setMinimumWidth(width-32);w.setMaximumWidth(width)
        dock.setWidget(w)
        return dock,layout(w,True,9,6)
    def horizontal(self,lay):
        w=W.QWidget()
        w.setObjectName('strip')
        lay.addWidget(w)
        return layout(w)
    def scroll(self,lay,height):
        s=W.QScrollArea()
        s.setFixedHeight(height)
        s.setWidgetResizable(True)
        s.setVerticalScrollBarPolicy(Q.ScrollBarAlwaysOff)
        w=W.QWidget()
        w.setObjectName('strip')
        s.setWidget(w)
        lay.addWidget(s)
        row=layout(w,False,0,2)
        row.setSizeConstraint(W.QLayout.SetMinimumSize)
        return row
    @batched
    def shell(self):
        self.menu.hide()
        self.readyTab=None
        self.pages={}
        self.menu.hide()
        for w in self.prev+self.docks:w.hide()
        for w in [self.left,self.right]:self.win.removeDockWidget(w)
        side=Q.RightDockWidgetArea if self.ar else Q.LeftDockWidgetArea
        for w,area in [(self.left,side),(self.right,Q.RightDockWidgetArea if side==Q.LeftDockWidgetArea else Q.LeftDockWidgetArea)]:
            self.win.addDockWidget(area,w)
            w.show()
        for l in [self.upper,self.lower,self.treebox,self.fields]:
            clear(l)
            l.parentWidget().setLayoutDirection(Q.RightToLeft if self.ar else Q.LeftToRight)
        self.bot.hide()
        def quick(label,fn=None,key=None,menu=None):
            b=W.QToolButton()
            b.setText(self.t(label))
            b.setToolTip(self.t(label))
            if key:
                b.setIcon(glyph(key,self.icons[0]))
                b.setIconSize(C.QSize(20,20))
                b.setToolButtonStyle(Q.ToolButtonIconOnly)
            else:b.setToolButtonStyle(Q.ToolButtonTextOnly)
            if menu is not None:
                b.setMenu(menu)
                b.setPopupMode(W.QToolButton.InstantPopup)
            else:b.clicked.connect(lambda checked=False:self.run(fn))
            return b
        head=self.horizontal(self.upper)
        head.addWidget(text('  ZAYED  STUDIO  ','#095499'))
        head.addWidget(text(self.t('P2.8   BETA/P2.8   قيد البناء'),'#94611c'))
        for n,op in [('New/جديد',self.new),('Open/فتح',lambda:self.file('Open')),('Save/حفظ',lambda:self.file('Save')),('Undo/تراجع',lambda:self.file('Undo')),('Redo/إعادة',lambda:self.file('Redo'))]:
            head.addWidget(quick(n,op,n.split('/')[0]))
        head.addStretch()
        self.search=W.QLineEdit()
        self.search.setPlaceholderText(self.t('Search commands   ↵/بحث في الأوامر   ↵'))
        self.search.setFixedWidth(188)
        self.search.returnPressed.connect(lambda:self.run(self.find))
        head.addWidget(self.search)
        plan=W.QMenu(self.win)
        for j,(name,_) in enumerate(cat['phases']):
            plan.addAction('P'+str(j)+'   '+self.t(name)).triggered.connect(lambda checked=False,j=j:self.plan(j))
        head.addWidget(quick('Roadmap ▾/الخطة ▾',menu=plan))
        head.addWidget(quick('Properties/الخصائص',lambda:self.right.setVisible(not self.right.isVisible())))
        head.addWidget(quick('FreeCAD',self.toggle))
        head.addWidget(quick('العربية/English',self.switch))
        self.tools=self.scroll(self.upper,69)
        row=self.horizontal(self.upper)
        row.setSpacing(1)
        self.tabButtons={}
        primary=[0,5,1,24,25,6,11,13,18,21,8]
        titles={5:'Features/مجسمات',11:'Sheet Metal/صاج وثني',24:'Advanced/تشكيل متقدم',13:'Joints/تعشيق',18:'Laser/ليزر'}
        for j in primary:
            b=quick(titles.get(j,tabs[j][1]),lambda j=j:self.ribbon(j))
            b.setObjectName('tab')
            b.setCheckable(True)
            self.tabButtons[j]=b
            row.addWidget(b)
        extra=W.QMenu(self.win)
        for j,(_,name,_) in enumerate(tabs):
            if j not in primary:extra.addAction(self.t(name)).triggered.connect(lambda checked=False,j=j:self.ribbon(j))
        self.more=quick('More ▾/المزيد ▾',menu=extra)
        self.more.setObjectName('tab')
        self.more.setCheckable(True)
        row.addWidget(self.more)
        row.addStretch()
        row.addWidget(quick('Fit/احتواء',self.fit))
        row.addWidget(quick('Isometric/مجسم',self.iso))
        self.treebox.addWidget(text(self.t('Design tree/شجرة التصميم'),'#195e90'))
        self.tree=W.QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(13)
        self.tree.setIconSize(C.QSize(16,16))
        self.tree.itemClicked.connect(lambda item,c:self.run(lambda:self.onItem(item,False)))
        self.tree.itemDoubleClicked.connect(lambda item,c:self.run(lambda:self.onItem(item,True)))
        self.treebox.addWidget(self.tree)
        self.treebox.addWidget(self.button('New Sketch/اسكتش جديد',self.begin,True))
        self.treebox.addWidget(self.button('Finish Sketch/إنهاء الاسكتش',self.finish))
        self.guide=text(self.t('Select a sketch or a feature to change its dimensions./اختار رسم أو عملية من الشجرة لتعديل أبعادها.'))
        self.guide.setWordWrap(True)
        self.treebox.addWidget(self.guide)
        self.guide.hide()
        self.ribbon(self.tab)
        self.sync()
    def trimHost(self):
        if self.host:return
        for bar in self.win.findChildren(W.QToolBar):
            if bar.parent()==self.win and bar not in (self.top,self.bot) and not bar.isHidden():bar.hide()
        task=self.win.findChild(W.QDockWidget,'Tasks')
        if task and not task.isHidden():task.hide()
        if task and not getattr(self,'taskHook',False):
            self.taskHook=True
            task.visibilityChanged.connect(lambda visible:C.QTimer.singleShot(0,self.trimHost) if visible and not self.host else None)
    def toggle(self):
        self.host=not self.host
        self.menu.setVisible(self.host)
        for w in self.prev+self.docks:w.setVisible(self.host)
        if self.host and self.editing():
            task=self.win.findChild(W.QDockWidget,'Tasks')
            if task:task.show()
        self.trimHost()
        for w in (self.left,self.right):w.setVisible(not self.host)
    def switch(self):
        self.ar=not self.ar
        self.host=False
        self.shell()
    def native(self,n):
        if n not in native:return None
        for s in [native[n]]+{'Dimension':['ConstrainDistance'],'Rectangle':['CreateRectangle_Comp'],'Project':['ExternalProjection'],'Arc':['CreateArcOfCircle'],'Mirror':['Symmetry']}.get(n,[]):
            if 'Sketcher_'+s in self.commands:return 'Sketcher_'+s
    @batched
    def ribbon(self,i):
        if self.readyTab==i:
            if i in self.tabButtons:self.tabButtons[i].setChecked(True)
            return
        self.tab=i
        self.readyTab=i
        if not self.pages:clear(self.tools)
        self.toolmap={}
        for j,b in self.tabButtons.items():b.setChecked(j==i)
        self.more.setChecked(i not in self.tabButtons)
        self.more.setText(self.t('More ▾/المزيد ▾') if i in self.tabButtons else self.t(tabs[i][1])+' ▾')
        scroll=self.tools.parentWidget().parentWidget().parentWidget()
        scroll.horizontalScrollBar().setValue(0)
        for page,items in self.pages.values():page.hide()
        if i in self.pages:
            page,self.toolmap=self.pages[i]
            page.show()
            return
        page=W.QWidget()
        page.setObjectName('strip')
        pageRow=layout(page,False,1,3)
        self.tools.addWidget(page)
        self.pages[i]=(page,self.toolmap)
        groups={0:['Undo'],1:['Sized box','Line','Dimension','Coincident','Trim'],5:['Cut','Move section'],6:['Planar face'],24:['Move section','Loft example'],11:['Fold','Strip DXF'],21:['Labor','Quote'],25:['Edit points']}
        def separator():
            line=W.QFrame()
            line.setFixedSize(1,44)
            line.setStyleSheet('background:#c6cfd9')
            pageRow.addWidget(line)
        pageRow.setSizeConstraint(W.QLayout.SetMinimumSize)
        pending=W.QMenu(page)
        grouped={}
        sets=[('Shapes/أشكال',['Ellipse','Polygon','Slot','Polyline']),('Relations/علاقات',['Coincident','Parallel','Tangent','Equal','Horizontal','Vertical','Perpendicular']),('Modify/تعديل',['Project','Trim','Extend','Mirror','Construction'])] if i==1 else []
        for j,name in enumerate(tabs[i][2]):
            n=name.split('/')[0]
            live=n in special.get(i,[]) or (i==1 and self.native(n))
            if not live:
                pending.addAction(self.t(name)).triggered.connect(lambda checked=False,i=i:self.plan(tabs[i][0]))
                continue
            group=next((key for key,tools in sets if n in tools),None)
            if not group and n in groups.get(i,[]):separator()
            b=W.QToolButton()
            b.setToolButtonStyle(Q.ToolButtonTextUnderIcon)
            b.setText(self.t(name))
            b.setToolTip(name)
            action=None
            if i==1 and self.native(n):
                action=self.win.findChild(G.QAction if hasattr(G,'QAction') else W.QAction,self.native(n))
            b.setIcon(action.icon() if action and not action.icon().isNull() else glyph(n,self.icons[(j+i+1)%len(self.icons)]))
            b.setIconSize(C.QSize(28,28))
            b.setFixedSize(max(60,b.fontMetrics().horizontalAdvance(b.text())+22),56)
            b.clicked.connect(lambda checked=False,n=n:self.run(lambda:self.action(n)))
            if group:
                if group not in grouped:
                    mb=W.QToolButton()
                    mb.setText(self.t(group)+' ▾')
                    mb.setIcon(b.icon())
                    mb.setIconSize(C.QSize(26,26))
                    mb.setToolButtonStyle(Q.ToolButtonTextUnderIcon)
                    mb.setPopupMode(W.QToolButton.InstantPopup)
                    grouped[group]=W.QMenu(mb)
                    mb.setMenu(grouped[group])
                    mb.setFixedSize(max(74,mb.fontMetrics().horizontalAdvance(mb.text())+24),56)
                    pageRow.addWidget(mb)
                b.setParent(page)
                b.hide()
                grouped[group].addAction(b.icon(),b.text()).triggered.connect(lambda checked=False,b=b:b.click())
            else:pageRow.addWidget(b)
            self.toolmap[n]=b
        if pending.actions():
            if self.toolmap:
                separator()
                b=W.QToolButton()
                b.setText(self.t('Planned ▾/قيد التطوير ▾'))
                b.setMenu(pending)
                b.setPopupMode(W.QToolButton.InstantPopup)
                pageRow.addWidget(b)
            else:
                pageRow.addWidget(text(self.t('Planned/قيد التطوير'),'#94611c'))
                for a in pending.actions():
                    b=W.QToolButton()
                    b.setProperty('future',True)
                    b.setText(a.text())
                    b.clicked.connect(lambda checked=False,i=i:self.plan(tabs[i][0]))
                    pageRow.addWidget(b)
        pageRow.addStretch()
        scroll.horizontalScrollBar().setValue(0)
    def plan(self,j):
        W.QMessageBox.information(self.win,'P'+str(j)+' • '+self.t(cat['phases'][j][0]),self.t(cat['phases'][j][1])+'\n\n'+self.t('Grey commands are planned./الأوامر الرمادية مخططة للتطوير.'))
    def find(self):
        q=self.search.text().strip().casefold()
        if not q:return
        m=W.QMenu(self.win)
        for i,(_,name,tools) in enumerate(tabs):
            for s in tools:
                if q in (name+' '+s).casefold():
                    a=m.addAction(self.t(name)+'  •  '+self.t(s))
                    a.triggered.connect(lambda checked=False,i=i,s=s:self.run(lambda:(self.ribbon(i),self.action(s.split('/')[0]))))
        if m.isEmpty():m.addAction(self.t('No results/لا توجد نتائج'))
        m.exec_(self.search.mapToGlobal(self.search.rect().bottomLeft()))
    def box(self):
        self.outside()
        box_ui.E.create()
        return box_ui.show(self)
    def price(self,focus):
        self.outside()
        workshop.Pricing(self,focus).exec_()
    def action(self,n):
        if self.tab in (24,25,6,5) and n in special[self.tab] and n not in ('Extrude','Cut'):return forms.command(self,n)
        if self.tab==21:return self.price(n)
        if self.tab==11 and n in special[11]:
            if n=='Single bend':return workshop.new(self)
            if n=='Strip DXF':return workshop.export(self)
            if n=='Edit Bend':
                workshop.current(self)
                self.sheetInputs[5].setFocus()
                self.sheetInputs[5].selectAll()
                return
            return workshop.update(self,n)
        if self.tab==18 and n=='DXF':
            if box_ui.isbox(App.ActiveDocument):return box_ui.save_dxf(self)
            return workshop.export(self)
        if self.tab==13 and n=='Finger':return self.box()
        if self.tab==0 and n in special[0]:return self.file(n)
        if self.tab==1:
            if n=='New Sketch':return self.begin()
            if n=='Finish':return self.finish()
            if n=='Edit Sketch':return self.edit()
            if n in ['Sized box','Sized circle']:return self.quick('box' if n=='Sized box' else 'circle')
            cmd=self.native(n)
            if cmd:
                if not self.editing():self.begin()
                if self.editing():Gui.runCommand(cmd,0)
                return
        if self.tab==5 and n in ['Extrude','Cut']:return self.extrude(n=='Cut')
        if self.tab==8 and n=='Rebuild':self.doc().recompute();self.sync();return
        self.plan(tabs[self.tab][0])
    def doc(self):
        if not App.ActiveDocument:raise ValueError(self.t('Open a part first/افتح بارت الأول'))
        return App.ActiveDocument
    def new(self):
        self.outside()
        d=App.newDocument('Part')
        d.UndoMode=1
        self.selected=''
        self.ribbon(1);self.sync()
        if not self.host:
            for bar in self.win.findChildren(W.QToolBar):
                if bar.parent()==self.win and bar not in (self.top,self.bot):bar.hide()
        return d
    def editing(self):
        g=Gui.activeDocument()
        return g.getInEdit() if g else None
    def outside(self):
        if self.editing():raise ValueError(self.t('Finish the active sketch first/اضغط إنهاء الاسكتش الأول'))
    def file(self,n):
        if n=='New':return self.new()
        if n not in ['Undo','Redo']:self.outside()
        if n=='Open':
            path=W.QFileDialog.getOpenFileName(self.win,self.t('Open/فتح'),'','FreeCAD (*.FCStd *.fcstd)')[0]
            if path:
                opened=App.openDocument(path)
                self.selected=''
                if workshop.S.sheet(opened):return workshop.show(self)
                if box_ui.isbox(opened):return box_ui.show(self)
                self.iso()
        elif n in ['Save','Save as']:
            d=self.doc()
            if d.FileName and n=='Save':d.save()
            else:
                path=W.QFileDialog.getSaveFileName(self.win,self.t('Save/حفظ'),d.Label+'.FCStd','FreeCAD (*.FCStd)')[0]
                if path:
                    if not path.lower().endswith('.fcstd'):path+='.FCStd'
                    d.saveAs(path)
        else:Gui.runCommand('Std_'+n,0)
        self.sync()
    def fit(self):Gui.activeDocument().activeView().fitAll()
    def iso(self):
        Gui.activeDocument().activeView().viewAxonometric();self.fit()
    def item(self):
        d=App.ActiveDocument
        return d.getObject(self.selected) if self.selected and d else None
    def choose(self):
        o=self.item()
        if o and o.TypeId in (M.PAD,M.CUT):o=o.Profile[0]
        if not o or o.TypeId!=M.SK:raise ValueError(self.t('Select a sketch in the tree/اختار اسكتش من الشجرة'))
        return o
    def begin(self,plane=None):
        if workshop.S.sheet(App.ActiveDocument) or box_ui.isbox(App.ActiveDocument):raise ValueError(self.t('Use a new part for sketches/افتح بارت جديد للرسم'))
        self.outside()
        d=self.doc()
        sels=Gui.Selection.getSelectionEx()
        face=None
        if sels and sels[0].SubElementNames:
            if len(sels)!=1 or len(sels[0].SubElementNames)!=1 or not sels[0].SubElementNames[0].startswith('Face'):
                raise ValueError(self.t('Pick one flat face or clear selection/اختار وش مستوٍ واحد أو الغي التحديد'))
            face=(sels[0].Object,sels[0].SubElementNames[0])
        if plane is None and not face:
            plane,yes=W.QInputDialog.getItem(self.win,self.t('New Sketch/اسكتش جديد'),self.t('Plane/المستوى'),['XY','XZ','YZ'],0,False)
            if not yes:return
        Gui.Selection.clearSelection()
        s=M.sketch(d,plane,face)
        self.selected=s.Name
        self.edit()
        return s
    def edit(self):
        self.outside()
        s=self.choose()
        Gui.Selection.clearSelection()
        Gui.activeDocument().activeView().setActiveObject('pdbody',M.owner(s))
        self.editName=s.Name
        if hasattr(s.ViewObject,'RestoreCamera'):s.ViewObject.RestoreCamera=False
        Gui.activeDocument().setEdit(s.Name)
        self.trimHost()
        if not s.GeometryCount and not M.features(M.owner(s)):
            view=Gui.activeDocument().activeView()
            camera=view.getCamera()
            import re
            view.setCamera(re.sub(r'\bheight\s+[+\d.eE-]+','height 155',camera))
        C.QTimer.singleShot(150,self.trimHost)
        if not self.editing():raise ValueError('Cannot edit sketch')
        self.ribbon(1)
        self.sync()
    def finish(self):
        if self.editing():
            name=self.editing().Object.Name
            Gui.activeDocument().resetEdit()
            self.doc().recompute()
            self.selected=name
        Gui.Selection.clearSelection()
        self.trimHost()
        self.ribbon(5)
        self.sync()
        self.fit()
        C.QTimer.singleShot(120,self.trimHost)
    def form(self,title,entries,flags=()):
        dlg=W.QDialog(self.win)
        dlg.setWindowTitle(self.t(title))
        dlg.setLayoutDirection(Q.RightToLeft if self.ar else Q.LeftToRight)
        form=W.QFormLayout(dlg)
        fields=[]
        for name,val,low in entries:
            spin=self.spin(val,low)
            fields.append(spin)
            form.addRow(self.t(name),spin)
        cb=[]
        for name in flags:
            w=W.QCheckBox(self.t(name));form.addRow(w);cb.append(w)
        if len(cb)>1:cb[-1].toggled.connect(fields[0].setDisabled)
        bar=W.QDialogButtonBox(W.QDialogButtonBox.Ok|W.QDialogButtonBox.Cancel)
        bar.accepted.connect(dlg.accept);bar.rejected.connect(dlg.reject);form.addRow(bar)
        if dlg.exec_():return [s.value() for s in fields]+[s.isChecked() for s in cb]
    def quick(self,kind,values=None):
        if not self.editing() and not self.begin():return
        s=self.editing().Object
        if values is None:
            entries=[(labels['Width'],120,.001),(labels['Height'],80,.001)] if kind=='box' else [(labels['CenterX'],60,-1e6),(labels['CenterY'],40,-1e6),(labels['Diameter'],20,.001)]
            values=self.form('Size/الأبعاد',entries)
        if values:
            with M.transaction(self.doc(),'Profile'):M.profile(s,kind,values)
            self.selected=s.Name
            self.fit();self.sync()
    def extrude(self,cut,params=None):
        if self.editing():self.finish()
        s=self.choose()
        if params is None:
            params=self.form('Cut/قطع' if cut else 'Extrude/بثق',[(labels['Depth' if cut else 'Length'],5 if cut else 10,.001)],['Reverse/عكس الاتجاه']+(['Through all/نافذ بالكامل'] if cut else []))
        if not params:return
        Gui.Selection.clearSelection()
        f=M.solid(s,cut,*params)
        self.selected=f.Name
        self.sync()
        self.iso()
        self.trimHost()
        return f
    def spin(self,value,low=-1e6,angle=False):
        w=W.QDoubleSpinBox()
        w.setDecimals(4)
        w.setMinimumWidth(88)
        w.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Fixed)
        w.setRange(low,1e6)
        w.setLocale(C.QLocale.c())
        w.setSuffix('°' if angle else ' mm')
        w.setValue(value)
        w.setSingleStep(1)
        w.setLayoutDirection(Q.LeftToRight)
        return w
    def onItem(self,item,double):
        data=item.data(0,Q.UserRole)
        if not data:return
        name,idx=data
        if not self.host:self.right.show()
        if self.selected!=name:
            self.selected=name
            self.properties()
        if idx is not None and idx in self.inputs:
            self.inputs[idx].setFocus()
            self.inputs[idx].selectAll()
        elif double and not self.editing() and forms.F.ours(self.item()):forms.command(self,self.item().Operation,self.item())
        elif double and not self.editing() and self.item().TypeId==M.SK:self.edit()
    def apply(self,o,idx,w,angle):
        if o.Document!=self.doc():raise ValueError('Inactive document')
        self.outside()
        M.resize(o,idx,w.value(),angle)
        self.key=self.signature()
        for name,node in self.nodes.items():
            obj=self.doc().getObject(name)
            dims=list(M.dimensions(obj))
            if len(dims)!=node.childCount() or any(node.child(j).data(0,Q.UserRole)[1]!=k for j,(k,*_) in enumerate(dims)):
                self.sync()
                return
            for j,(k,n,v,ang) in enumerate(dims):
                node.child(j).setText(0,self.t(labels.get(n,n))+'   '+('%g'%v)+('°' if ang else ' mm'))
                if name==self.selected and k in self.inputs:self.inputs[k].setValue(v)
    @batched
    def properties(self):
        clear(self.fields)
        f=self.fields
        self.inputs={}
        self.applyButtons={}
        f.addWidget(text(self.t('PROPERTIES   •   mm/الخصائص   •   مم'),'#69e4ce'))
        o=self.item()
        if self.editing():
            f.addWidget(text(self.t('Editing Sketch/جاري رسم الاسكتش'),'#ffcc7d'))
            note=text(self.t('Draw a closed profile. Esc ends a tool. Finish before changing dimensions here./ارسم محيط مقفول. Esc ينهي الأداة. انهي الرسم قبل تعديل الأبعاد من هنا.'))
            note.setWordWrap(True);f.addWidget(note)
            f.addWidget(self.button('Finish Sketch/إنهاء الاسكتش',self.finish,True))
        elif forms.F.ours(o):return forms.properties(self,o)
        elif o and o.TypeId in (M.SK,M.PAD,M.CUT):
            f.addWidget(text(o.Label,'#ffcf84'))
            if o.TypeId==M.SK:
                if o.MapMode=='Deactivated':f.addWidget(self.button('Move section/نقل مقطع',lambda:forms.command(self,'Move section')))
                f.addWidget(self.button('Edit Sketch/تعديل الاسكتش',self.edit))
                f.addWidget(self.button('Extrude/بثق',lambda:self.extrude(False),True))
                f.addWidget(self.button('Cut/قطع',lambda:self.extrude(True)))
            elif o.TypeId==M.CUT and o.Type=='ThroughAll':f.addWidget(text(self.t('Through all/نافذ بالكامل')))
            area=W.QScrollArea()
            area.setWidgetResizable(True)
            area.setHorizontalScrollBarPolicy(Q.ScrollBarAlwaysOff)
            host=W.QWidget()
            host.setObjectName('strip')
            stack=layout(host,True,2)
            area.setWidget(host);f.addWidget(area,1)
            for idx,label,val,angle in M.dimensions(o):
                stack.addWidget(text(self.t(labels.get(label,label))))
                w=self.spin(val,.001 if idx<0 else -1e6,angle)
                self.inputs[idx]=w
                stack.addWidget(w)
                fn=lambda idx=idx,w=w,angle=angle:self.apply(o,idx,w,angle)
                self.applyButtons[idx]=self.button('Apply/تطبيق',fn,True)
                stack.addWidget(self.applyButtons[idx])
                w.lineEdit().returnPressed.connect(lambda fn=fn:self.run(fn))
            if o.TypeId==M.SK and not self.inputs:
                info=text(self.t('Add dimensional constraints in Edit Sketch./أضف قيود أبعاد داخل تعديل الاسكتش.'))
                info.setWordWrap(True);stack.addWidget(info)
            stack.addStretch()
        else:
            tip=text(self.t('1   Start a sketch on a plane or flat face.\n\n2   Draw and constrain the profile.\n\n3   Finish, then Extrude or Cut./١   ابدأ اسكتش على مستوى أو وجه مستوٍ.\n\n٢   ارسم الشكل واضبط الأبعاد.\n\n٣   انهي الاسكتش واختار بثق أو قطع.'))
            tip.setWordWrap(True);f.addWidget(tip)
            f.addWidget(self.button('New Sketch/اسكتش جديد',self.begin,True))
        if not self.inputs:f.addStretch()
    def signature(self):
        d=App.ActiveDocument
        if not d:return None
        if self.editing():return (d.Name,"sketch")
        return d.Name,d.Label,tuple((o.Name,o.Label) for o in d.Objects if o.TypeId in (M.SK,M.PAD,M.CUT) or forms.F.ours(o)),bool(self.editing()),d.UndoCount,d.RedoCount
    def tick(self):
        try:
            if self.testing:return
            updated=self.signature()
            if not self.host and self.key!=updated:
                for bar in self.win.findChildren(W.QToolBar):
                    if bar.parent()==self.win and bar not in [self.top,self.bot] and bar.isVisible():bar.hide()
            if updated!=self.key:self.sync()
        except Exception:
            log(traceback.format_exc())
            self.timer.stop()
    @batched
    def sync(self):
        key=self.signature()
        if key and self.key and key[0]!=self.key[0]:self.selected=''
        self.key=key
        self.tree.clear()
        self.nodes={}
        d=App.ActiveDocument
        if d:
            if not self.host and (workshop.S.sheet(d) or box_ui.isbox(d)):self.right.show()
            top=W.QTreeWidgetItem(self.tree,[d.Label])
            top.setIcon(0,glyph('Extrude',self.icons[0]))
            if workshop.S.sheet(d):return workshop.populate(self,top)
            if box_ui.isbox(d):return box_ui.populate(self,top)
            for o in d.Objects:
                if forms.F.ours(o):
                    node=W.QTreeWidgetItem(top,[forms.title(self,o.Operation)+' • '+o.Name])
                    node.setIcon(0,glyph(o.Operation,self.icons[0]))
                    node.setData(0,Q.UserRole,(o.Name,None))
                    if o.Name==self.selected:self.tree.setCurrentItem(node)
                    continue
                if o.TypeId not in (M.SK,M.PAD,M.CUT):continue
                node=W.QTreeWidgetItem(top,[o.Label])
                node.setIcon(0,glyph('New Sketch' if o.TypeId==M.SK else 'Cut' if o.TypeId==M.CUT else 'Extrude',self.icons[0]))
                node.setData(0,Q.UserRole,(o.Name,None))
                self.nodes[o.Name]=node
                if o.Name==self.selected:self.tree.setCurrentItem(node)
                for idx,name,val,a in M.dimensions(o):
                    value=self.t(labels.get(name,name))+'   '+('%g'%val)+('°' if a else ' mm')
                    child=W.QTreeWidgetItem(node,[value])
                    child.setData(0,Q.UserRole,(o.Name,idx))
            self.tree.expandAll()
        self.properties()
