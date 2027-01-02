"""Standalone Qt + VTK application. No FreeCAD window, workbench or macros."""
import sys,traceback,math
from studio_activity import Activity,busy
import slot_mate,slot_mate_ui
from pathlib import Path
from PySide6 import QtCore as C, QtWidgets as W, QtGui as G
Q=C.Qt
ROOT=Path(__file__).resolve().parents[1]
W.QApplication.setApplicationName('Zayed Studio')
app=W.QApplication(sys.argv[:1])
app.setStyle('Fusion')
app.setWindowIcon(G.QIcon())
import FreeCAD as A,Part,Sketcher
from sketch_mouse import Pencil, RELATIONS
import foundation as FD, sketch_ops as X
from handles import Handles
import direct_edit as E
from dynamic_input import Input
import body_pattern as BP, pattern_ui as PU
import edge_ui as EU, body_ops as BO, body_ui as BU2
import smart_joint as SJ, joint_ui
import assembly as J, assembly_ui as JU
import hinge_ui as HU, living_hinge as H
import wood, wood_bend as WB, bend_ui as BU
import face_ops as O
from depth_dialog import Depth
import model as M,zayed_forms as F,forms_ui as U,zayed_panels as B,zayed_sheet as S,workshop_ui as P
from studio_view import Canvas
import artwork as ART, artwork_ui as ARTUI
import vector_sketch as VS, vector_ui as VUI
import assembly_ops as AO, assembly_tools as AT
import mate_rules as MR
import face_mate as FM, mate_ui, drive_ui
import component_motion as CM, motion_ui
import context_parts as CP
import reference_planes as RP, reference_ui as RU
import sketch_picture as PIC
import sketch_shapes as SS, sketch_pattern_ui as SP
assert not A.GuiUp
import workspace_ui as UI
from part_refs import sketch_frame
import classic_ui as Classic
from studio_catalog import LINKS
from plane_picker import Planes
style=Classic.STYLE
def row(parent):
    w=W.QFrame();w.setObjectName('bar')
    lay=W.QHBoxLayout(w);lay.setContentsMargins(6,4,6,4);lay.setSpacing(4)
    parent.addWidget(w)
    return lay
def clear(layout):
    while layout.count():
        w=layout.takeAt(0).widget()
        if w:
            w.hide()
            w.setParent(None)
            w.deleteLater()
def title(s):
    v=W.QLabel(s);v.setObjectName('title');v.setWordWrap(True);return v
def working(o):
    if hasattr(o,'LapParts') or hasattr(o,'LapSource'):return True
    if AO.ours(o) or CM.ours(o) or getattr(o,'FollowBase',None):return True
    if RP.ours(o):return True
    if SJ.ours(o):return True
    if FM.ours(o):return True
    if ART.ours(o) or VS.sketch(o) or VS.feature(o):return True
    return BP.ours(o) or o.TypeId==M.BODY or M.boolean(o) or o.Name=='AssemblyData' or isinstance(getattr(o,"Proxy",None),(WB.Bend,J.Panel)) or O.linked(o) or o.TypeId in (M.SK,)+M.SOLIDS or F.ours(o) or hasattr(o,'PanelIndex') or o.Name in ('SheetBend','BoxParameters') or o.TypeId=='Part::Feature'
def visible(d):
    used={s.Name for o in d.Objects if F.ours(o) for s in o.Sources if F.source(s) or o.Operation=='Thicken'}
    used.update(BO.operands(d))
    for body in M.bodies(d):
        if body.Name in used:used.update(k.Name for k in body.Group)
    return [o for o in d.Objects if o.TypeId!=M.BODY and working(o) and hasattr(o,'Shape') and o.Visibility
            and not hasattr(o,'LapParts') and not hasattr(o,'TabEdge') and o.Name not in used and not (SJ.ours(o) and o.Shape.isNull())]
from export_ui import ExportActions
class Studio(W.QMainWindow,ExportActions):
    visible_objects=staticmethod(visible)
    def __init__(self,test=False):
        super().__init__()
        self.face=None;self.pending=None;self.support=None
        self.win=self;self.testing=test;self.ar=False;self.d=None;self.dirty=False;self.current='';self.tab=0
        self.editName=self.plane=''
        self.jobs=[];self.setWindowTitle('Zayed Studio')
        logo=G.QPixmap(64,64);logo.fill(G.QColor('#102a39'))
        p=G.QPainter(logo);p.setPen(G.QColor('#5de5cb'));p.setFont(G.QFont('Segoe UI',35,700));p.drawText(logo.rect(),Q.AlignCenter,'Z');p.end()
        self.setWindowIcon(G.QIcon(logo))
        self.setStyleSheet(style)
        self.activity=Activity(self)
        center=W.QWidget();self.setCentralWidget(center)
        lay=W.QVBoxLayout(center);lay.setContentsMargins(0,0,0,0);lay.setSpacing(0)
        top=row(lay);top.parentWidget().setObjectName('top')
        self.head=W.QHBoxLayout();self.tabs=W.QHBoxLayout()
        top.addLayout(self.head);top.setSpacing(3)
        self.utility=row(lay);self.macros=row(lay)
        for line in (self.utility,self.macros):
            line.setContentsMargins(8,2,5,2)
            line.parentWidget().setFixedHeight(39)
        self.head.setSpacing(2)
        # Shared locking hooks for drawing tools and preview panels.
        self.tabRow=W.QWidget(center)
        self.tabRow.setLayout(self.tabs)
        self.tabRow.hide()
        self.strip=W.QScrollArea();self.strip.setWidgetResizable(True)
        self.strip.setFixedHeight(86)
        self.strip.setVerticalScrollBarPolicy(Q.ScrollBarAlwaysOff)
        self.strip.setHorizontalScrollBarPolicy(Q.ScrollBarAlwaysOff)
        commands=W.QFrame();commands.setObjectName('ribbon')
        self.strip.setWidget(commands)
        self.actions=W.QHBoxLayout(commands);self.actions.setContentsMargins(4,3,4,3);self.actions.setSpacing(1)
        lay.addWidget(self.strip)
        self.split=W.QSplitter()
        self.workspace=W.QWidget()
        scene=W.QHBoxLayout(self.workspace);scene.setContentsMargins(0,0,0,0);scene.setSpacing(0)
        self.leftRail=W.QVBoxLayout()
        self.leftRail.setSpacing(0);self.leftRail.setContentsMargins(2,2,2,2)
        scene.addLayout(self.leftRail);scene.addWidget(self.split,1)
        lay.addWidget(self.workspace,1)
        self.tools=W.QWidget();self.split.addWidget(self.tools)
        self.tools.setMinimumWidth(235);self.tools.setMaximumWidth(400)
        side=W.QVBoxLayout(self.tools);side.setContentsMargins(3,2,3,1);side.setSpacing(1)
        self.manager=row(side);self.manager.setContentsMargins(2,0,0,0);self.manager.setSpacing(1)
        self.pages=W.QStackedWidget()
        self.pages.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Ignored)
        side.addWidget(self.pages,1)
        self.outline=W.QWidget()
        self.pages.addWidget(self.outline)
        side=W.QVBoxLayout(self.outline)
        side.setContentsMargins(2,2,2,1);side.setSpacing(2)
        self.treeTitle=title('');side.addWidget(self.treeTitle);self.treeTitle.hide()
        self.tools.setObjectName('panel')
        self.tools.setAttribute(Q.WA_StyledBackground,True)
        self.treeTitle.setObjectName('heading')
        self.search=W.QLineEdit();self.search.setClearButtonEnabled(True)
        self.search.addAction(Classic.icon('Search'),W.QLineEdit.LeadingPosition)
        self.search.textChanged.connect(lambda:UI.filter_tree(self))
        side.addWidget(self.search)
        self.tree=W.QTreeWidget();self.tree.setHeaderHidden(True);self.tree.setIndentation(20);self.tree.setIconSize(C.QSize(21,21))
        self.tree.itemClicked.connect(lambda i,k:self.run(lambda:Classic.select(self,i)))
        self.tree.itemDoubleClicked.connect(lambda n,k:self.run(self.editSketch) if n.data(0,Q.UserRole) and not getattr(self,"edgeEditor",None) else None)
        self.tree.setContextMenuPolicy(Q.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.treeMenu)
        delete=G.QShortcut(G.QKeySequence('Delete'),self.tree)
        delete.setContext(Q.WidgetShortcut)
        delete.activated.connect(lambda:self.run(self.deleteFeature))
        side.addWidget(self.tree,1)
        self.meta=title('');side.addWidget(self.meta)
        pane=W.QWidget();self.split.addWidget(pane)
        mid=W.QVBoxLayout(pane);mid.setContentsMargins(0,0,0,0);mid.setSpacing(0)
        self.v=Canvas(pane);self.pencil=Pencil(self);self.grips=Handles(self);self.canvasStack=W.QStackedLayout()
        self.canvasStack.addWidget(self.v)
        self.picker=Planes(self,pane);self.canvasStack.addWidget(self.picker)
        mid.addLayout(self.canvasStack,1)
        nav=W.QHBoxLayout();nav.setContentsMargins(0,0,0,4)
        nav.addStretch();self.views=row(nav);nav.addStretch();mid.insertLayout(0,nav);self.views.setContentsMargins(1,0,1,0);nav.setContentsMargins(0,0,0,0)
        self.v.profileSnap=lambda:self.pencil.snap
        self.v.numeric=Input(self)
        self.element=0
        self.v.picked.connect(lambda name,p:self.run(lambda:self.chooseFace(name,p)))
        self.v.drawn.connect(lambda mode,a,b:self.run(lambda:self.profile(mode,a,b)))
        self.v.cursorInfo.connect(lambda s:self.statusBar().showMessage(s,1500))
        self.inspector=W.QScrollArea();self.inspector.setWidgetResizable(True)
        self.inspector.setObjectName("panel")
        props=W.QWidget();self.inspector.setWidget(props);self.fields=W.QVBoxLayout(props)
        self.fields.setSizeConstraint(W.QLayout.SetMinimumSize)
        props.setStyleSheet("QPushButton{min-height:19px;padding:4px 6px} QLabel{min-height:16px}")
        self.pages.addWidget(self.inspector)
        self.commandPage=W.QScrollArea()
        self.commandPage.setWidgetResizable(True)
        self.pages.addWidget(self.commandPage)
        self.split.setCollapsible(0,False)
        self.split.setHandleWidth(1)
        self.foot=row(lay);self.foot.setContentsMargins(0,0,0,0);self.foot.setSpacing(0)
        self.foot.parentWidget().setFixedHeight(30)
        self.units=W.QLabel();self.statusBar().addPermanentWidget(self.units)
        self.split.setStretchFactor(1,1);self.tools.resize(246,500);self.split.setSizes([246,1120]);self.split.setCollapsible(1,False)
        self.shell()
        for k,fn in [('Ctrl+N',self.new),('Ctrl+O',self.open),('Ctrl+S',self.save),('Ctrl+Z',lambda:self.history(False)),('Ctrl+Y',lambda:self.history(True)),('F',lambda:self.v.view('fit')),('1',lambda:self.v.view('front')),('7',lambda:self.v.view('top')),('3',lambda:self.v.view('right'))]:
            G.QShortcut(G.QKeySequence(k),self).activated.connect(lambda fn=fn:self.run(fn))
    def keyPressEvent(self,e):
        if (e.key()==Q.Key_S and not e.modifiers() and self.commandSearch.isEnabled()
                and not self.v.mode and not self.pencil.active and not self.commandSearch.hasFocus()):
            self.commandSearch.setFocus()
            self.commandSearch.selectAll()
            return
        super().keyPressEvent(e)
    def t(self,s):return s.split('/',1)[-1 if self.ar else 0]
    def run(self,fn):
        try:return fn()
        except Exception as e:
            traceback.print_exc()
            if self.testing:raise
            W.QMessageBox.warning(self,'Zayed Studio',str(e)[:600])
    def doc(self):return self.d
    def item(self):return self.d.getObject(self.current) if self.d and self.current else None
    def button(self,lay,label,fn,name=''):
        b=W.QPushButton(self.t(label));b.setObjectName(name)
        b.clicked.connect(lambda checked=False:self.run(fn));lay.addWidget(b);return b
    def spin(self,val,low=-1e6,angle=False):
        w=W.QDoubleSpinBox();w.setLocale(C.QLocale.c());w.setRange(low,1e6);w.setDecimals(4);w.setValue(val)
        w.setSuffix('°' if angle else '');w.setLayoutDirection(Q.LeftToRight);return w
    def shell(self):
        direction=Q.RightToLeft if self.ar else Q.LeftToRight
        for l in (self.head,self.tabs,self.views,self.actions,self.manager,self.foot,self.utility,self.macros,self.leftRail):
            clear(l);l.parentWidget().setLayoutDirection(direction)
        self.inspector.setLayoutDirection(direction)
        self.workspace.setLayoutDirection(Q.LeftToRight)
        self.split.setLayoutDirection(Q.LeftToRight)
        self.tools.setLayoutDirection(direction)
        self.strip.setLayoutDirection(direction)
        Classic.shell(self,lambda:self.load(ROOT/'Loft.FCStd',True))
        self.ribbon(self.tab)
    def guideSelection(self):
        clear(self.foot)
        self.selectionActions={}
        def action(label,fn):
            self.selectionActions[label.split('/')[0]]=self.button(self.foot,label,fn,'quick')
        o=self.item() if self.d else None
        hint={
            0:'Choose a plane or flat face, then New Sketch · S to search/اختر مستوى أو وجهًا مستويًا ثم اسكتش جديد · S للبحث',
            1:'Select a plane and draw · Finish to return to Design/اختر مستوى وارسم ثم إنهاء للرجوع للتصميم',
            6:'Position touching panels, then Joinery · Select an edge and a face/قرّب اللوحين حتى التلامس ثم تعشيق · اختر حافة ووجهًا',
            26:'Arrange the parts, then choose Manufacture/وزّع القطع ثم اختر تصنيع',
            5:'Laser setup → Arrange → DXF or SVG/تجهيز الليزر ← توزيع ← DXF أو SVG',
            21:'Slicing is optional and in development/الشرائح اختيارية وقيد التطوير',
        }.get(self.tab,'Select geometry or press S to search/اختر عنصرًا أو اضغط S للبحث')
        if self.face and o and self.tab in (0,1):
            hint='Selected face · Choose a profile/وجه محدد · اختر شكلًا'
            action('Rectangle/مستطيل',lambda:self.begin('Rectangle'))
            action('Circle/دائرة',lambda:self.begin('Circle'))
            action('Properties/الخصائص',lambda:self.managerPage(True))
            action('Clear/إلغاء التحديد',lambda:self.pick(''))
        elif o and self.tab in (0,1) and o.TypeId==M.SK:
            if self.editing():hint='Draw on this sketch · Finish before switching tools/أضف للرسم الحالي ثم اضغط إنهاء'
            else:
                hint='Sketch selected · Edit dimensions or extrude/اسكتش محدد · عدّل الأبعاد أو ابثق'
                action('Extrude/بثق',lambda:self.solid(False))
                action('Properties/الخصائص',lambda:self.managerPage(True))
        elif o and self.tab==6 and (CM.ours(o) or o.TypeId==M.BODY):
            action('Move component/تحريك المكوّن',lambda:Classic.run_key(self,6,'Move component'))
            action('Joinery/تعشيق',lambda:Classic.run_key(self,6,'Smart Joinery'))
        elif o and self.tab==0 and o.TypeId in (M.BODY,M.PAD,M.CUT):
            hint='Select a face to sketch or send bodies to Assembly/اختر وجهًا للرسم أو أرسل الأجسام للتجميع'
            action('Properties/الخصائص',lambda:self.managerPage(True))
            action('New body/جسم جديد',lambda:Classic.run_key(self,7,'New body'))
        self.guidance=W.QLabel('   '+self.t(hint))
        self.guidance.setMinimumWidth(0)
        self.guidance.setSizePolicy(W.QSizePolicy.Ignored,W.QSizePolicy.Preferred)
        self.guidance.setToolTip(self.t(hint))
        self.guidance.setWordWrap(True)
        self.guidance.setStyleSheet('color:#68e1cc')
        self.foot.insertWidget(0,self.guidance,1)

    def dimToggle(self):
        self.v.notes.enabled=not self.v.notes.enabled
        self.v.draw()
    def panels(self):
        on=self.tools.isHidden()
        if not getattr(self,'edgeEditor',None):self.tools.setVisible(on)
    def managerPage(self,properties):
        command=getattr(self,'edgeEditor',None)
        page=(self.commandPage if command else self.inspector) if properties else self.outline
        if properties and self.canvasStack.currentWidget()==self.picker:page=self.picker.panel
        self.pages.setCurrentWidget(page)
        self.featureTab.setChecked(not properties)
        self.propertyTab.setChecked(properties)
    def showProperties(self,name):
        self.pick(name)
        self.managerPage(True)
    def language(self):
        self.picker.closePicker();self.ar=not self.ar;self.shell();self.refresh()
    def updateMeta(self):
        self.meta.setText('mm    •    '+self.t('Meshes/شبكات')+'  '+str(len(self.v.scene)))
    def ribbon(self,i):
        self.tab=i
        self.picker.closePicker()
        Classic.navigate(self,i)
        clear(self.actions)
        self.buttons={key:UI.tool(self,label,invoke) for key,(label,invoke) in self.commandSpecs(i).items()}
        if i==1:
            self.planes=W.QComboBox()
            self.planes.addItems([self.t(label) for label in ['Auto/تلقائي','Top/علوي','Front/أمامي','Right/جانبي']])
            self.planes.setCurrentIndex(['','XY','XZ','YZ'].index(self.plane))
            self.planes.activated.connect(self.setPlane)
            self.planes.setEnabled(not self.editing())
            self.planes.setToolTip(self.t('Draw until Finish. Select a plane or a flat face/الرسم مستمر لحد إنهاء. اختار مستوى أو وجه مستوٍ'))
            self.buttons['Snap'].setCheckable(True);self.buttons['Snap'].setChecked(self.pencil.snap)
            self.buttons['Snap'].setToolTip(self.t('1 mm for rectangle corners, circle centers and diameters. Hold Alt for fractions/التقاط كل ١ مم لأركان المستطيل ومركز الدائرة وقطرها. اضغط Alt للكسور'))
        if i==8:
            self.buttons['New sheet'].setToolTip(self.t('New parametric sheet example/إنشاء نموذج صاج بارامتري جديد'))
        Classic.arrange(self)
        self.guideSelection()
    def commandSpecs(self,i):
        specs={}
        def add(label,fn,hot=False):
            def invoke():
                self.picker.closePicker()
                return fn()
            specs[label.split('/')[0]]=(label,invoke)
        if i in (0,6) or (i==1 and not self.editing()):
            add(RU.TITLE,lambda:RU.open_panel(self))
        if i==1:add(RU.CONVERT,lambda:RU.open_panel(self,convert=True))
        if i==1:add(PIC.TITLE,lambda:PIC.editor(self))
        if i==0:
            add('Import Vector/استيراد متجهي',lambda:VUI.editor(self))
            add('Extrude/بثق',lambda:self.solid(False),True);add('Cut/قطع',lambda:self.solid(True))
            add('Wood Base/لوح خشب',self.board)
            for kind,label in EU.LABELS.items():add(label,lambda k=kind:EU.open_editor(self,k))
            add('Move section/نقل مقطع',self.moveSketch)
            add('Smart Dimension/بُعد ذكي',self.pencil.smart)
        if i==1:
            if not self.editing():add('Import Vector/استيراد متجهي',lambda:VUI.editor(self))
            add('Sketch/اسكتش',lambda:self.finishSketch() if self.editing() or self.pencil.active else self.picker.showPicker())
            add('Normal/عمودي',self.normalTo)
            add('Relations/قيود',self.sketchMenu)
            add('Modify/تعديل',self.modifyMenu)
            for label in RELATIONS+['Fillet/تدوير ركن','Chamfer/شطف ركن','Extend/تمديد','Separation/مسافة عمودية']:
                add(label,lambda k=label:self.pencil.smart(k.split('/')[0]))
            add('Construction/إنشائي',lambda:self.erase(True))
            add('Delete selection/مسح المحدد',self.erase)
            add('Link holes/ربط الفتحات',self.linkHoles)
            add('Line/خط',lambda:self.pencil.start('Line'),True)
            add('Arc/قوس',lambda:self.pencil.start('Arc'))
            add('Spline/سبلاين',lambda:self.pencil.start('Spline'))
            add('Bezier/بيزيه',lambda:self.pencil.start('Bezier'))
            add('Rectangle/مستطيل',lambda:self.begin('Rectangle'))
            add('Circle/دائرة',lambda:self.begin('Circle'))
            add('Snap/التقاط',self.pencil.toggle)

            add('Smart Dimension/بُعد ذكي',self.pencil.smart)
            add('Back/تراجع',self.pencil.back)
            add('Finish/إنهاء',self.finishSketch,bool(self.editName))
            if self.editing():add('Extrude/بثق',lambda:self.solid(False))
            add('Linear Pattern/تكرار خطي',lambda:SP.editor(self,'Linear'),True)
            add('Circular Pattern/تكرار دائري',lambda:SP.editor(self,'Circular'),True)
            add('Artwork/زخرفة SVG · DXF',lambda:ARTUI.editor(self))
            for k in ['Gap/مسافة','Angle/زاوية','Trim/قص الزيادة','Parallel/توازي','Tangent/تماس']:
                add(k,lambda k=k:self.pencil.smart(k.split('/')[0]))
            for k in ['Mirror/انعكاس','Offset/إزاحة']:
                add(k,lambda k=k:self.pencil.duplicate(k.split('/')[0]))
            add('Cancel/إلغاء',lambda:self.pencil.stop() if self.pencil.active else self.v.cancel())
        for m in {0:F.SOLIDS+('Round sweep',),2:F.CURVES,3:F.SURFACES+('Thicken',)}.get(i,()):
            add(m+'/'+U.names[m],lambda m=m:self.form(m))
        if i==4:
            add('Artwork/زخرفة SVG · DXF',lambda:ARTUI.editor(self),True)
            add('Wood Bend/ثنية خشب',lambda:BU.start(self),True)
            add('Add bend/إضافة ثنية',lambda:BU.add(self))
            add('Living Hinges/شقوق الثني',lambda:HU.edit(self))
            add('Fold study/معاينة الطي',self.study)
            add('Hinge lab/عينات الثني',self.lab)

            add('Wood Base/لوح خشب',self.board)
            add('New sheet/صاج جديد',lambda:self.create(S.create),True)
            add('New box/علبة جديدة',lambda:self.create(B.create))
            add('Fold/طي',lambda:self.bend(False));add('Unfold/فرد',lambda:self.bend(True))
            add('Cost/تكلفة',self.price)
        if i==7:
            import dimension_link
            add('Link dimensions/ربط الأبعاد',lambda:dimension_link.editor(self))
            add('New body/جسم جديد',lambda:BU2.new(self),True)
            for mode,label in PU.LABELS.items():add(label,lambda k=mode:PU.open_editor(self,k))
            for op,label in BU2.LABELS.items():add(label,lambda k=op:BU2.combine(self,k))
            add('STEP',lambda:self.export('STEP'))
        if i==6:
            AT.commands(self,add)
            import assembly_review
            import dimension_link
            add('Link dimensions/ربط الأبعاد',lambda:dimension_link.editor(self))
            import joint_preview
            import panel_import_ui
            add('Panels from drawing/ألواح من رسم',lambda:panel_import_ui.show(self))
            add('Insert part/إدراج قطعة',lambda:CP.load(self))
            add(motion_ui.MOVE,lambda:motion_ui.open_editor(self))
            add(motion_ui.LINK,lambda:motion_ui.rigid(self))
            add(motion_ui.LOCK,lambda:motion_ui.open_editor(self,True))
            add('Smart Joinery/تعشيق ذكي',lambda:joint_ui.open_editor(self,visible(self.d)))
            for kind,label in MR.LABELS.items():
                add(label,lambda k=kind:mate_ui.open_editor(self,kind=k))
            add(slot_mate_ui.TITLE,lambda:slot_mate_ui.show(self))
            add('Concentric/توحيد المحاور',lambda:mate_ui.open_editor(self,axis=True))
            add('Drive joint/تحريك المفصل',lambda:drive_ui.show(self))
            add('Joint preview/معاينة الحركة',lambda:joint_preview.show(self))
            add('New assembly/تجميع جديد',lambda:JU.start(self),True)
            add('Dimensions/الأبعاد',lambda:self.showProperties(JU.require(self).Name))
            add('Add panel/إضافة لوح',lambda:JU.edit(self))
            add('Interference/التداخل',lambda:assembly_review.show(self))
            add('Explode/تفكيك',lambda:JU.explode(self,True) if self.d.getObject('AssemblyData') else assembly_review.show(self,True))
            if self.d and self.d.getObject('AssemblyData'):add('Assemble/تركيب',lambda:JU.explode(self,False))
            add('STEP',lambda:self.export('STEP'))
        if i in (4,5,6):add('DXF',self.dxf)
        if i in (4,5,6):
            import flat_ui
            add('Prepare for laser/تجهيز الليزر',lambda:flat_ui.show(self))
        if i==5:
            add('Blender .blend/ملف Blender',self.blend,True)
            for ext in ('STEP','STL'):add(ext,lambda ext=ext:self.export(ext))
        if i==0:
            add('Curves/منحنيات',lambda:self.ribbon(2))
            for k in ('Linear','Mirror'):add(PU.LABELS[k],lambda k=k:PU.open_editor(self,k))
            add(BU2.LABELS['Intersect'],lambda:BU2.combine(self,'Intersect'))
        if i==7:
            for k,label in EU.LABELS.items():add(label,lambda k=k:EU.open_editor(self,k))
        if i==8:
            add('New sheet/صاج جديد',lambda:self.create(S.create))
            add('Smart Joinery/تعشيق ذكي',lambda:joint_ui.open_editor(self,visible(self.d)))
            add('Cut/قطع',lambda:self.solid(True))
            add('Fold/طي',lambda:self.bend(False));add('Unfold/فرد',lambda:self.bend(True))
            add('Flatten/فرد',lambda:self.bend(True))

        if i==14:
            import assembly_review
            add('Interference/التداخل',lambda:assembly_review.show(self))
        if i==17:add('Loft/لوفت',lambda:self.load(ROOT/'Loft.FCStd',True))
        if i in LINKS:
            source,keys=LINKS[i]
            for key in keys.split('|'):
                add(key,lambda k=key:Classic.run_key(self,source,k))
        return specs
    def confirm(self):
        if not self.dirty:return True
        b=W.QMessageBox
        answer=b.question(self,'Zayed Studio',self.t('Save changes?/حفظ التغييرات؟'),b.Save|b.Discard|b.Cancel,b.Cancel)
        return answer==b.Discard or (answer==b.Save and self.save())
    def closeEvent(self,e):
        if getattr(self,'edgeEditor',None):
            self.edgeEditor.reject();e.ignore();return
        if self.grips.active:self.grips.finish(True)
        if self.pencil.active:
            if W.QMessageBox.question(self,'Zayed Studio',self.t('Discard unfinished sketch?/تجاهل الرسم الجاري؟'))!=W.QMessageBox.Yes:
                e.ignore();return
            self.pencil.stop()
        if self.jobs:
            self.statusBar().showMessage(self.t('Wait for Blender to finish/انتظر انتهاء Blender'))
            e.ignore();return
        if self.confirm():self.v.Finalize();e.accept()
        else:e.ignore()
    def install(self,d,example=False):
        self.picker.closePicker()
        self.v.cancel();self.pending=None
        self.editName=self.plane=''
        self.bodyName=''
        old=self.d;self.d=d;self.d.UndoMode=1;self.example=example;self.dirty=False
        self.managerPage(False)
        self.current='';self.refresh(True)
        if old and old.Name!=d.Name:A.closeDocument(old.Name)
    def create(self,fn):
        if self.confirm():self.install(fn())
    def new(self):
        if self.confirm():self.install(A.newDocument('Part'));self.ribbon(1)
    def open(self):
        path=W.QFileDialog.getOpenFileName(self,'Zayed Studio',str(ROOT),'Project (*.FCStd *.fcstd);;STEP (*.step *.stp)')[0]
        if path:self.load(Path(path))
    @busy('Opening project/فتح المشروع')
    def load(self,path,example=False):
        if not self.confirm():return
        if path.suffix.lower() in ('.step','.stp'):
            shape=Part.read(str(path))
            if shape.isNull():raise ValueError('Empty STEP')
            d=A.newDocument('Import');d.addObject('Part::Feature','Imported').Shape=shape;example=True
        else:
            if self.d and self.d.FileName and Path(self.d.FileName).resolve()==path.resolve():
                self.v.view('iso');return
            d=A.openDocument(str(path))
        d.recompute();self.install(d,example);self.ribbon(6 if J.root(d) else 0)
    def output(self,ext):
        fn=W.QFileDialog.getSaveFileName(self,'Zayed Studio',str(ROOT/(self.d.Label+'.'+ext)),ext+' (*.'+ext+')')[0]
        if fn and not fn.lower().endswith('.'+ext.lower()):fn+='.'+ext
        return fn
    @busy('Saving project/حفظ المشروع')
    def save(self,copy=False):
        path=self.output('FCStd') if copy or self.example or not self.d.FileName else self.d.FileName
        if not path:return False
        self.d.recompute();F.check(self.d);O.validate(self.d)
        if self.d.FileName==path:self.d.save()
        else:self.d.saveAs(path)
        self.example=False;self.dirty=False;self.caption();return True
    def caption(self):
        name=(Path(self.d.FileName).name if self.d.FileName else self.d.Label)+(' *' if self.dirty else '')
        self.setWindowTitle('Zayed Studio   •   '+name)
        self.fileTitle.setText(self.fileTitle.fontMetrics().elidedText(name,Q.ElideMiddle,90 if self.screen().availableGeometry().width()<1250 else 145))
        self.fileTitle.setToolTip(name)
    def history(self,redo):
        if redo:self.d.redo()
        else:self.d.undo()
        self.current='';self.changed()
    def changed(self,o=None):
        self.dirty=True
        if o:self.current=o.Name
        self.refresh()
    @busy('Rebuilding model/تحديث المجسم')
    def refresh(self,fit=False):
        self.d.recompute()
        objects=[o for o in self.d.Objects if working(o)]
        owners={o.Name:b.Name for b in M.bodies(self.d) for o in b.Group}
        owners.update({o.Name:o.JointSource.Name for o in objects if getattr(o,'JointSource',None)})
        self.v.rebuild(visible(self.d),fit,self.activity.step)
        # Preserve expanded branches while editing, and start multi-body files compact.
        expanded={name for name,node in self.nodes.items() if node.isExpanded()} if getattr(self,'nodes',None) else set()
        self.tree.clear();self.nodes={}
        root=Classic.references(self)
        sources={o.MoveSource.Name for o in objects if CM.ours(o) and o.MoveSource}
        assembly=None
        single=len(M.bodies(self.d))==1
        for o in objects:
            parent=self.nodes.get(owners.get(o.Name),root)
            if parent==root and (hasattr(o,'LapSource') or AO.ours(o) or CM.ours(o) or CM.parent(o) or getattr(o,'InsertedSolid',False) or hasattr(o,'JointSource')):
                if not assembly:
                    assembly=W.QTreeWidgetItem(root,[self.t('Assembly/التجميع')])
                    assembly.setIcon(0,Classic.icon('Smart Joinery'))
                parent=assembly
                leader=CM.parent(o)
                if leader and leader.Name in self.nodes and self.nodes[leader.Name].parent()!=root:
                    parent=self.nodes[leader.Name]
            n=W.QTreeWidgetItem(parent,[o.Label])
            if o.TypeId in (M.PAD,M.CUT) and o.Type=='Length':
                n.setText(0,o.Label+' · %g mm'%o.Length.Value)
            if CM.fixed(o):n.setText(0,'(f) '+o.Label)
            if parent!=root and (len(owners)==0 or parent.data(0,Q.UserRole) in expanded or
                                 single or o.Name==self.current):
                parent.setExpanded(True)
            if o.TypeId==M.SK:
                state=E.state(o)
                n.setText(0,{'fixed':'✓  ','free':'○  ','error':'!  '}[state]+o.Label)
                n.setForeground(0,G.QBrush(G.QColor({'fixed':'#4ae5b9','free':'#70baff','error':'#ff7777'}[state])))
            key='Sketch' if o.TypeId==M.SK else 'Extrude' if o.TypeId==M.PAD else 'Cut' if o.TypeId==M.CUT else o.Name.rstrip('0123456789')
            n.setIcon(0,Classic.icon(key))
            tip=n.text(0)
            if o.Name in sources:
                n.setText(0,tip+self.t(' · Source/ · الأصل'))
                tip=self.t('Edit dimensions and features here/عدّل الأبعاد والعمليات هنا')
            elif CM.ours(o):
                tip=self.t('Position in Assembly · Edit shape at source/عدّل الموضع هنا والشكل في الأصل')+' · '+getattr(o.MoveSource,'Label','')
            n.setToolTip(0,tip)
            n.setData(0,Q.UserRole,o.Name);self.nodes[o.Name]=n
        UI.filter_tree(self)
        if not self.item() and objects:self.current=objects[-1].Name
        self.updateMeta()
        self.pick(self.current);self.caption()
    @busy('Selecting face/تحديد الوجه')
    def chooseFace(self,name,point):
        if getattr(self,'edgeEditor',None):return self.edgeEditor.pick(name,point)
        if self.editing() and not name:return
        o=self.d.getObject(name) if name else None
        if FM.ours(o) and self.tab not in (0,1):
            self.pick(name)
            self.ribbon(6)
            return
        panel=self.v.panels.get(name)
        if panel and (not o or not panel[0].isEqual(o.Shape)):panel=None
        assembly_face=o and self.tab in (0,1) and (CM.ours(o) or FM.ours(o) or
            getattr(o,'FollowBase',None) or hasattr(o,'JointSource') or hasattr(o,'LapSource'))
        if not panel and (not o or not (assembly_face or o.TypeId in M.SOLIDS or M.boolean(o) or BP.ours(o) or VS.feature(o) or F.ours(o) or O.linked(o) or o.TypeId=='Part::Feature') or not o.Shape.Solids):
            return self.pick(name)
        if not hasattr(self,'faceIndex'):self.faceIndex=O.FaceIndex()
        self.faceIndex.prism=panel[1] if panel else None
        try:sub=O.nearest(o,point,self.faceIndex)
        except ValueError as e:
            self.pick(name)
            self.statusBar().showMessage(str(e),5000);return
        self.pick(name,sub,panel if self.faceIndex.hit is not None else None)
        self.plane=''
        self.statusBar().showMessage(o.Label+'  •  '+sub+'   '+self.t('Draw a rectangle or circle/ارسم مستطيل أو دائرة'))
        if self.tab!=1:self.ribbon(1)
    def activeBody(self):
        body=self.d.getObject(self.bodyName) if self.bodyName else None
        if body and body.TypeId==M.BODY:return body
        bodies=M.bodies(self.d)
        return bodies[0] if len(bodies)==1 else None
    def pick(self,name,sub=None,panel=None):
        if name!=self.current:self.element=0
        self.face=None;self.pending=None
        if self.v.mode:self.v.cancel()
        if self.v.highlight and not sub:self.v.highlightFace()
        if name!=self.editName:self.editName=''
        self.current=name or ''
        s=self.item()
        body=(s if s.TypeId==M.BODY else M.owner(s)) if s else None
        if body:self.bodyName=body.Name
        self.v.notes.set(s if s and s.TypeId==M.SK else None)
        PIC.display(self.v,self.editing())
        if sub:
            self.face=(name,sub)
            face=self.faceIndex.hit if panel else s.Shape.getElement(sub)
            self.v.highlightFace(face,panel)
        else:self.v.draw()
        if name in self.nodes:self.tree.setCurrentItem(self.nodes[name])
        else:self.tree.clearSelection()
        self.populate()
        self.guideSelection()
        if not s:self.managerPage(False)
    def populate(self):
        f=self.fields;clear(f)
        o=self.item()
        heading=title(self.t('PropertyManager/مدير الخصائص'));heading.setObjectName('heading')
        f.addWidget(heading)
        self.inputs={}
        if not o:
            self.button(f,'Start sketch/ابدأ اسكتش',lambda:self.ribbon(1),'action')
            f.addStretch();return
        f.addWidget(W.QLabel(o.Label))
        if CM.fixed(o):f.addWidget(title(self.t('Fixed in assembly/ثابتة في التجميع')))
        if self.face:
            f.addWidget(title(self.t('Selected face/الوجه المحدد')+'   '+self.face[1]))
            self.button(f,'Convert face/تحويل الوجه',lambda:CP.convert(self),'action')
            self.button(f,'New body on face/جسم جديد على الوجه',lambda:RU.finish(self,RP.change(self.d,'Offset',[(o,self.face[1])],start=True)))
            self.button(f,RU.TITLE,lambda:RU.open_panel(self))
            self.button(f,'Import Vector/استيراد متجهي',lambda:VUI.editor(self),'action')
            self.button(f,'Import artwork/استيراد زخرفة',lambda:ARTUI.editor(self),'action')
            if wood.base(o):self.button(f,'Wood Bend/ثنية خشب',lambda:BU.start(self),'action')
            self.button(f,'Hole profile/ارسم دائرة للقطع',lambda:self.onFace(True,'Circle'),'action')
            self.button(f,'Boss profile/ارسم مستطيل للبثق',lambda:self.onFace(False,'Rectangle'))
        def field(k,label,val,angle=False):
            self.inputs[k]=UI.dimension_card(self,f,label,val,angle or k=='BendAngle',k=='KFactor')
        if RP.ours(o):
            f.addWidget(title(self.t(RU.MODES[list(RP.MODES).index(o.PlaneMode)])))
            if o.PlaneMode in ('Offset','Angle'):
                f.addWidget(title(f'{o.Parameter:g}'+('°' if o.PlaneMode=='Angle' else ' mm')))
            self.button(f,'Edit plane/تعديل المستوى',lambda:RU.open_panel(self,o),'action')
            self.button(f,'New body sketch/اسكتش في جسم جديد',lambda:RU.finish(self,RP.new_sketch(o)))
            for src,key in RP.links(o):
                self.button(f,src.Label+' · '+key,lambda src=src:self.pick(src.Name))
        elif o.TypeId==M.BODY:
            f.addWidget(title(self.t('Active body/الجسم النشط')))
            self.button(f,'Sketch/اسكتش',lambda:self.ribbon(1),'action')
            self.button(f,'Bodies/أجسام',lambda:self.ribbon(7))
        elif hasattr(o,'LapParts') or hasattr(o,'LapSource'):
            self.button(f,'Edit cross lap/تعديل التعشيق المتقاطع',lambda:AT.cross(self,getattr(o,'LapSource',o)))
        elif AO.ours(o):
            f.addWidget(title(o.ArrayMode+' · '+o.ArraySource.Label+' · '+str(o.ArrayIndex+1)))
            self.button(f,'Edit source/تعديل الأصل',lambda:AT.original(self))
        elif CM.ours(o):
            f.addWidget(title('XYZ   %.2f, %.2f, %.2f mm'%tuple(o.Translation)))
            f.addWidget(title('XYZ   %.2f°, %.2f°, %.2f°'%tuple(o.RotationXYZ)))
            self.button(f,motion_ui.MOVE,lambda:motion_ui.open_editor(self),'action')
            self.button(f,motion_ui.LOCK,lambda:motion_ui.open_editor(self,True))
        elif SJ.ours(o):
            joint=SJ.master(o)
            for src,key in SJ.refs(joint):f.addWidget(title(src.Label+' · '+key))
            f.addWidget(title(f'{joint.Count} × {joint.Width:g} mm   Δ {joint.Clearance:g} mm'))
            if joint.Suppressed:f.addWidget(title(self.t('Suppressed/متوقف')))
            self.button(f,'Edit joint/تعديل الوصلة',lambda:joint_ui.open_editor(self,[],joint),'action')
        elif getattr(o,'FollowBase',None):
            f.addWidget(title(o.FollowBase.Label))
            self.button(f,motion_ui.MOVE,lambda:motion_ui.open_editor(self),'action')
        elif slot_mate.ours(o):
            for obj,sub in FM.links(o):f.addWidget(title(obj.Label+' · '+sub))
            f.addWidget(title(self.t('Gap/خلوص')+f' {o.WidthGap:.4f} × {o.StockGap:.4f} mm'))
            f.addWidget(title(self.t('Side reach/بروز جانبي')+f' {o.SideReach:.4f} mm'))
            f.addWidget(title(self.t('Overlap/تداخل')+f' {o.Interference:.5f} mm³'))
            self.button(f,'Edit slot mate/تعديل تركيب اللسان',lambda:slot_mate_ui.show(self,o),'action')
        elif FM.ours(o):
            for obj,sub in FM.links(o):
                f.addWidget(title(obj.Label+' · '+sub))
            if not FM.axial(o):f.addWidget(title('U %.2f   V %.2f mm'%tuple(FM.params(o)[:2])))
            f.addWidget(title(self.t('Axial offset/إزاحة محورية' if FM.axial(o) else 'Gap/فاصل')+' %.2f mm   %.2f°'%(o.Gap,o.Twist)))
            self.button(f,'Edit mate/تعديل التركيب',lambda:mate_ui.open_editor(self,o),'action')
            if getattr(o,'DriveType',''):
                low,high,start,end=o.DriveLimits
                f.addWidget(title(f'{o.DriveType} · {low:g}…{high:g}° · {start:g}…{end:g} mm'))
            if MR.options(o)[0]=='Planar':self.button(f,'Drive joint/تحريك المفصل',lambda:drive_ui.show(self))
            elif o.RelationKind=='Angle':f.addWidget(title(self.t('Inclination/ميل')+' %.2f°'%o.Inclination))
        elif BP.ours(o):
            f.addWidget(title(self.t(PU.LABELS[o.PatternKind])))
            f.addWidget(W.QLabel(self.t('Solids/مجسمات')+'   × '+str(len(o.Shape.Solids))))
            self.button(f,'Edit operation/تعديل العملية',lambda:PU.open_editor(self,o.PatternKind,o),'action')
            self.button(f,o.Source.Label,lambda:self.pick(o.Source.Name))
        elif M.boolean(o):
            for operand in (o.Base,o.Tool):
                self.button(f,operand.Label,lambda obj=operand:self.pick(obj.Name))
        elif o.TypeId in M.FACE_OPS:
            kind='Draft' if o.TypeId==M.FACE_OPS[1] else 'Shell'
            f.addWidget(title('%.3f°'%o.Angle.Value if kind=='Draft' else '%.3f mm'%o.Value.Value))
            f.addWidget(title(', '.join(o.Base[1])))
            self.button(f,'Edit faces/تعديل الأوجه',lambda:EU.open_editor(self,kind,o),'action')
        elif J.root(self.d) and (o==J.root(self.d) or o in J.parts(self.d)):
            JU.properties(self,o)
        elif isinstance(getattr(o,'Proxy',None),WB.Bend):
            f.addWidget(title(self.t('Unfolded/مفرود') if o.Flat else self.t('Folded/مطوي')))
            f.addWidget(W.QLabel('%.2f°    •    %.2f mm'%(WB.normal(WB.spec(o)),o.Center.Value)))
            f.addWidget(W.QLabel('%.2f°    •    R %.2f mm'%(o.BendAngle,o.InnerRadius.Value)))
            self.button(f,'Edit bend/تعديل الثنية',lambda:BU.start(self),'action')
            style,pitch,*_=H.settings(o)
            if style!='Off':f.addWidget(title(self.t(HU.labels[H.PATTERNS.index(style)])+'   •   %.2f mm'%pitch))
            self.button(f,'Living Hinges/شقوق الثني',lambda:HU.edit(self))
            self.button(f,'Fold study/معاينة الطي',self.study)
            self.button(f,'Hinge lab/عينات الثني',self.lab)
            self.button(f,'Fold this bend/طي الثنية دي' if o.Flat else 'Unfold this bend/فرد الثنية دي',lambda:self.bend(not o.Flat,o))
            self.button(f,'Add bend/إضافة ثنية',lambda:BU.add(self))
        elif wood.tagged(o):
            self.boardFields(o)
        elif o.TypeId in M.DRESS:
            kind=o.TypeId.split('::')[-1]
            f.addWidget(title(self.t(EU.SIZES[kind])+'   %.3f mm'%getattr(o,EU.E.prop(kind)).Value))
            f.addWidget(title(', '.join(o.Base[1])))
            self.button(f,'Edit edges/تعديل الحواف',lambda:EU.open_editor(self,kind,o),'action')
            self.button(f,o.Base[0].Label,lambda:self.pick(o.Base[0].Name))
        elif o.TypeId in (M.SK,M.PAD,M.CUT):
            if o.TypeId==M.SK:
                state=E.state(o)
                status=self.t({'free':'Under Defined/غير مكتمل التقييد','fixed':'Fully Defined/مقيّد بالكامل','error':'Constraint error/تعارض قيود'}[state])
                if self.ar and state=='fixed':status+='  •  Fully Defined'
                indicator=W.QLabel(status+'   ·   '+str(o.DoF)+' DoF')
                indicator.setWordWrap(True)
                indicator.setStyleSheet('color:'+E.COLORS[state]+';font-weight:600;padding:5px;background:#102031')
                f.addWidget(indicator)
                import quick_relations
                quick_relations.panel(self,o,f)
                self.elementFields(o,f,field)
                self.button(f,'Edit sketch/تعديل الاسكتش',self.editSketch,'action')
                self.button(f,'Construction/إنشائي',lambda:self.erase(True))
                if o.Constraints:
                    self.button(f,'Manage constraints/إدارة القيود',lambda:self.manageRelations(o))
                hint=title(self.t('Drag points or labels. Double-click a value to edit./اسحب النقطة أو الرقم. دبل كليك على الرقم لتعديله.'))
                f.addWidget(hint)
                self.button(f,'Normal to sketch/عمودي على الرسم',lambda:self.align(o))
                self.button(f,'Smart Dimension/بُعد ذكي',self.pencil.smart,'action')
                rel=[c.Type for c in o.Constraints if c.Type in ('Coincident','Horizontal','Vertical')]
                if rel:f.addWidget(title('  ·  '.join(self.t(k)+' × '+str(rel.count(k.split('/')[0])) for k in ['Coincident/تطابق','Horizontal/أفقي','Vertical/رأسي'] if k.split('/')[0] in rel)))
            for i,n,v,ang in (M.dimensions(o) if o.TypeId!=M.SK else ()):
                field(i,{'Width':'Width/عرض','Height':'Height/ارتفاع','CenterX':'Center X/مركز X','CenterY':'Center Y/مركز Y','Diameter':'Diameter/قطر','Length':'Length/طول','Depth':'Depth/عمق'}.get(n,n),v)
                self.button(f,'Apply/تطبيق',lambda i=i,ang=ang:self.resizeDim(o,i,ang),'action')
            if o.TypeId==M.SK:
                self.button(f,'Extrude/بثق',lambda:self.solid(False),'action')
                self.button(f,'Cut/قطع',lambda:self.solid(True))
        elif VS.sketch(o) or VS.feature(o):
            VUI.properties(self,o)
        elif ART.ours(o):
            import json
            data=json.loads(o.Design)
            f.addWidget(title(data['filename']))
            f.addWidget(title('%.2f × %.2f mm'%(data['width'],data['height'])))
            self.button(f,'Edit artwork/تعديل الزخرفة',lambda:ARTUI.editor(self,o),'action')
            self.button(f,'Face DXF/تصدير الوجه DXF',self.dxf)
        elif O.linked(o):
            if not o.AllDepth:
                field('Depth','Depth/العمق',o.Depth.Value)
                self.button(f,'Apply/تطبيق',lambda:self.editDepth(o),'action')
            self.button(f,o.Section.Name,lambda:self.pick(o.Section.Name))
        elif F.ours(o):
            self.button(f,'Edit/تعديل',lambda:self.form(o.Operation,o),'action')
            for s in o.Sources:self.button(f,s.Name,lambda s=s:self.pick(s.Name))
        elif S.sheet(self.d):
            for k,label,v in zip(S.FIELDS,P.labels,S.values(o)):field(k,label,v)
            self.button(f,'Apply/تطبيق',lambda:self.bend(o.Flat),'action')
        elif self.d.getObject('BoxParameters'):
            p=self.d.BoxParameters
            for k in ('Width','Thickness','Kerf'):field(k,k,getattr(p,k).Value)
            self.button(f,'Apply/تطبيق',self.changeBox,'action')
        import vector_display
        cached=vector_display.current(o) if VS.feature(o) else None
        panel=self.v.panels.get(o.Name)
        if cached or (panel and panel[0].isEqual(o.Shape)):
            p,_,h=cached.prism if cached else panel[1]
            f.addWidget(title('%.2f mm²'%(2*p.area+abs(h)*p.length)))
            f.addWidget(title('%.2f mm³'%(p.area*abs(h))))
        elif hasattr(o,'Shape') and not o.Shape.isNull():
            shape=o.Shape
            stats=getattr(self,'vectorStats',None) if VS.feature(o) else None
            if stats and stats[0].isEqual(shape):
                _,area,volume=stats
            else:
                area=shape.Area
                solids=shape.Solids
                volume=(sum(s.Volume for s in solids) if BP.ours(o) else shape.Volume) if solids else None
                if VS.feature(o):self.vectorStats=shape,area,volume
            f.addWidget(title('%.2f mm²'%area))
            if volume is not None:f.addWidget(title('%.2f mm³'%volume))
        f.addStretch()
    def board(self):
        if len(M.bodies(self.d))>1:raise ValueError(self.t("Wood Base needs a single body/لوح الخشب يحتاج جسم واحد"))
        o=wood.source(self.item())
        self.showProperties(o.Name)
        if wood.tagged(o):return
        clear(self.fields)
        self.inputs={}
        self.fields.addWidget(title(self.t('WOOD BASE    •    mm/لوح خشب    •    مم')))
        self.fields.addWidget(W.QLabel(o.Label))
        self.boardFields(o)
        self.button(self.fields,'Cancel/إلغاء',lambda:(self.populate(),self.managerPage(False)))
        self.fields.addStretch()
    def boardFields(self,o):
        f=self.fields
        f.addWidget(title(self.t('Material/الخامة')))
        combo=W.QComboBox()
        for key,ar in zip(wood.materials,['إم دي إف','أبلكاش بتولا','بلوط','جوز']):
            chip=G.QPixmap(28,16)
            chip.fill(G.QColor.fromRgbF(*wood.materials[key]))
            combo.addItem(G.QIcon(chip),ar if self.ar else key,key)
        if wood.tagged(o):combo.setCurrentIndex(combo.findData(o.BoardMaterial))
        self.inputs['Material']=combo
        f.addWidget(combo)
        def spin(k,label,val,low,high):
            f.addWidget(title(self.t(label)))
            w=self.spin(val,low,k=='Grain')
            w.setMaximum(high)
            self.inputs[k]=w
            f.addWidget(w)
            return w
        thickness=spin('Thickness','Thickness/السُمك',o.Length.Value if o.TypeId==M.PAD else 3,.0001,1e6)
        angle=spin('Grain','Grain angle/زاوية العروق',getattr(o,'GrainAngle',0),0,180)
        def update():angle.setEnabled(combo.currentData()!='MDF')
        combo.currentIndexChanged.connect(update)
        update()
        kerf=spin('Kerf','Kerf   ·   DXF only/عرض القطع   ·   DXF فقط',o.ToolKerf.Value if wood.tagged(o) else 0,0,10)
        def apply():
            p=wood.apply(o,combo.currentData(),thickness.value(),angle.value(),kerf.value())
            self.changed(p)
            self.managerPage(False)
        self.boardApply=self.button(f,'Apply/تطبيق',apply,'action')
        if wood.tagged(o):
            self.button(f,self.t('Edit profile/تعديل المحيط'),lambda:self.pick(o.Profile[0].Name))
    def align(self,o):
        self.v.begin('Align',0,sketch_frame(o))
        self.v.cancel();self.v.notes.set(o)
        PIC.display(self.v,o,True)
        self.v.draw()
    def resizeDim(self,o,i,ang):
        M.resize(o,i,self.inputs[i].value(),ang);self.changed(o)
    def editDepth(self,o):
        n=self.inputs['Depth'].value()
        O.shape(o.Section,o.Target,o.Subtract,n,o.ReverseDir,False)
        with M.transaction(self.d,'Depth'):
            o.Depth=n;self.d.recompute();O.validate(self.d)
        self.changed(o)
    def focusElement(self,i):
        self.element=i
        self.populate()
        self.managerPage(True)
        self.inspector.verticalScrollBar().setValue(0)
    def elementFields(self,s,f,field):
        if not s.GeometryCount:return
        if self.element>=s.GeometryCount:self.element=0
        named=[(name,s.Constraints[idx].First) for idx,name,_,_ in M.dimensions(s)
               if idx>=0 and s.Constraints[idx].Name and 0<=s.Constraints[idx].First<s.GeometryCount]
        if named:
            jump=W.QComboBox()
            jump.setObjectName('namedDimensions')
            jump.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
            jump.addItem(self.t('Find dimension/اختار بُعد'),-1)
            for name,edge in named:jump.addItem(name,edge)
            jump.activated.connect(lambda index:self.focusElement(jump.itemData(index)) if index else None)
            f.addWidget(jump)
        i=self.element
        geom=s.Geometry[i]
        group=SS.pattern_for(s,i)
        if group:
            self.button(f,'Edit pattern/تعديل التكرار',lambda:SP.editor(self,None,group),'action')
            if i in SS.copies(s):
                f.addWidget(title(self.t('Linked copy. Edit the original./نسخة مرتبطة، عدّل العنصر الأصلي')))
                return
        if isinstance(geom,Part.BSplineCurve):
            f.addWidget(title(self.t('Curve • Drag amber control points/منحنى • اسحب نقط التحكم البرتقالي')))
            f.addWidget(title(self.t('Control points/نقط التحكم')+'   '+str(geom.NbPoles)))
            return
        kind='Circle/دائرة' if isinstance(geom,Part.Circle) else 'Arc/قوس' if isinstance(geom,Part.ArcOfCircle) else 'Line/خط'
        labels={'Width':'Width/عرض','Height':'Height/ارتفاع','CenterX':'Center X/مركز X','CenterY':'Center Y/مركز Y','Diameter':'Diameter/قطر','Radius':'Radius/نصف القطر','X':'X','Y':'Y'}
        labels.update(EdgeLeft='From left/من اليسار',EdgeRight='From right/من اليمين',
                      EdgeBottom='From bottom/من أسفل',EdgeTop='From top/من أعلى')
        indices={i}
        for c in s.Constraints:
            if c.Name.rstrip('0123456789')=='Width' and c.First<=i<c.First+4 and all(
                    isinstance(g,Part.LineSegment) for g in s.Geometry[c.First:c.First+4]):
                indices=set(range(c.First,c.First+4))
                kind='Rectangle/مستطيل'
                break
        f.addWidget(title(self.t(kind)))
        if isinstance(geom,Part.Circle) and any(c.First==i and c.Name.startswith('Center') for c in s.Constraints):
            self.button(f,'Link to nearest edges/ربط بأقرب حافتين',lambda:self.linkHoles(i),'LinkHole')
        for idx,name,value,angle in M.dimensions(s):
            edge=s.Constraints[idx].First if idx>=0 else -2-idx
            if edge not in indices:continue
            field(idx,labels.get(name.rstrip('0123456789'),name),value,angle)
        if self.inputs:self.button(f,'Apply/تطبيق',lambda:self.applySketch(s),'action')
    def applySketch(self,s):
        with M.transaction(s.Document,'Change sketch dimensions',s):
            for idx,_,v,angle in list(M.dimensions(s)):
                if idx not in self.inputs:continue
                value=self.inputs[idx].value()
                if abs(value-v)<.000051:continue
                if idx<0:
                    if value<=0:raise ValueError(self.t('Positive length required/المقاس لازم يكون أكبر من صفر'))
                    i=-idx-2
                    kind='Diameter' if isinstance(s.Geometry[i],Part.Circle) else 'Distance'
                    s.addConstraint(Sketcher.Constraint(kind,i,value))
                else:s.setDatum(idx,math.radians(value) if angle else value)
            X.check(s)
            M.check_cuts(M.owner(s))
        self.changed(s)
    def editing(self):
        return self.item() if self.editName and self.editName==self.current else None
    def editSketch(self):
        if CM.ours(self.item()) or getattr(self.item(),'FollowBase',None):return motion_ui.open_editor(self)
        if RP.ours(self.item()):return RU.open_panel(self,self.item())
        s=self.item()
        if hasattr(s,'LapParts') or hasattr(s,'LapSource'):return AT.cross(self,getattr(s,'LapSource',s))
        if SJ.ours(s):return joint_ui.open_editor(self,[],SJ.master(s))
        if FM.ours(s):return mate_ui.open_editor(self,s)
        if F.ours(s):return self.form(s.Operation,s)
        if VS.sketch(s):return VUI.editor(self,s)
        if VS.feature(s):return VUI.solid(self,s.VectorProfile,s.VectorCut,s)
        if not s:return
        self.managerPage(True)
        if s.TypeId!=M.SK:return
        self.editName=s.Name
        self.align(s)
        self.ribbon(1)
        self.statusBar().showMessage(self.t('Add profiles or select geometry or a badge and press Delete/أضف محيط أو اختار عنصر أو رمز قيد واضغط Delete'))
    def finishSketch(self):
        if self.pencil.active:return self.pencil.finish()
        PIC.display(self.v)
        self.v.cancel()
        self.editName=''
        self.managerPage(False)
        self.ribbon(0)
        self.v.view('iso')
    def drawComplete(self,s):
        keep=self.pending is None
        self.plane=''
        self.element=max(0,s.GeometryCount-1)
        self.changed(s)
        self.inspector.verticalScrollBar().setValue(0)
        if keep:self.editSketch()
        else:self.ribbon(0)
    def manageRelations(self,s):
        dlg=W.QDialog(self)
        dlg.setWindowTitle(self.t('Sketch constraints/قيود الاسكتش'))
        from workspace_ui import tool_layout
        lay=tool_layout(dlg,'Relations')
        rows=W.QListWidget()
        lay.addWidget(rows)
        for i,c in enumerate(s.Constraints):
            ids=[str(n+1) for n in (c.First,c.Second) if n>=0]
            kind='Concentric' if c.Type=='Coincident' and c.FirstPos==c.SecondPos==3 else c.Type
            label=next((self.t(k) for k in RELATIONS if k.startswith(kind+'/')),kind)
            rows.addItem('%d   %s   [%s]'%(i+1,c.Name or label,', '.join(ids)))
        def select(i):
            self.v.notes.selection=('Constraint',i)
            self.v.draw()
        rows.currentRowChanged.connect(select)
        rows.setCurrentRow(0)
        self.button(lay,'Delete constraint/مسح القيد',dlg.accept,'action')
        self.button(lay,'Cancel/إلغاء',dlg.reject)
        dlg.resize(320,400)
        try:
            if dlg.exec() and rows.currentRow()>=0:
                X.modify(s,'Constraint',rows.currentRow())
                self.changed(s)
        finally:
            self.v.notes.selection=None
            self.v.draw()
            dlg.deleteLater()
    def convertFace(self):
        if not self.face:raise ValueError(self.t('Select a planar body face/اختار وجه مستوٍ من الجسم'))
        obj=self.d.getObject(self.face[0])
        s=X.convert(obj,self.face[1])
        self.changed(s);self.editSketch()
    def linkHoles(self,index=None):
        s=self.item()
        if not s or s.TypeId!=M.SK:raise ValueError(self.t('Select the sketch/اختار الاسكتش'))
        count=X.link_holes(s,index)
        self.changed(s)
        self.statusBar().showMessage(self.t('Holes linked to edges/فتحات مرتبطة بالحواف')+'  '+str(count),5000)
    def modifyMenu(self):
        menu=W.QMenu(self)
        for label in ['Fillet/تدوير ركن','Chamfer/شطف ركن','Extend/تمديد','Separation/مسافة عمودية']:
            menu.addAction(self.t(label),lambda checked=False,k=label:self.run(lambda:self.pencil.smart(k.split('/')[0])))
        menu.addAction(self.t('Convert entities/تحويل حواف الوجه'),lambda:self.run(self.convertFace))
        menu.addAction(self.t('Link all holes to edges/ربط كل الفتحات بالحواف'),lambda:self.run(self.linkHoles))
        menu.exec(G.QCursor.pos())
        menu.deleteLater()
    def sketchMenu(self):
        menu=W.QMenu(self)
        for label in RELATIONS:
            menu.addAction(self.t(label),lambda checked=False,k=label:self.run(lambda:self.pencil.smart(k.split('/')[0])))
        menu.addSeparator()
        menu.addAction(self.t('Construction/إنشائي'),lambda:self.run(lambda:self.erase(True)))
        menu.addAction(self.t('Delete selection/مسح المحدد'),lambda:self.run(self.erase))
        menu.exec(G.QCursor.pos())
        menu.deleteLater()
    def erase(self,construction=False):
        hit=self.v.notes.selection
        s=self.item()
        if not hit or not s or s.TypeId!=M.SK or (construction and hit[0]!='Geometry'):
            self.statusBar().showMessage(self.t('Select geometry or a constraint/اختار عنصر أو علامة قيد'),4000)
            return
        ids=list(self.v.notes.selected) if len(self.v.notes.selected)>1 and hit[0]=='Geometry' else hit[1]
        X.modify(s,'Construction' if construction else hit[0],ids)
        if hit[0]=='Geometry' and not construction:self.element=0
        self.changed(s)
    def treeMenu(self,pos):
        if getattr(self,'edgeEditor',None):return
        n=self.tree.itemAt(pos)
        if not n or not n.data(0,Q.UserRole):return
        self.pick(n.data(0,Q.UserRole))
        menu=W.QMenu(self.tree)
        menu.addAction(self.t('Properties/الخصائص'),lambda:self.managerPage(True))
        if self.item().TypeId==M.SK:menu.addAction(self.t('Edit sketch/تعديل الاسكتش'),self.editSketch)
        if self.tab==6:
            for k,label in AT.VIEW.items():
                menu.addAction(self.t(label),lambda checked=False,k=k:self.run(lambda:AT.view(self,k)))
            menu.addAction(self.t('Edit source/تعديل الأصل'),lambda:self.run(lambda:AT.original(self)))
        menu.addAction(self.t('Delete/مسح'),lambda:self.run(self.deleteFeature))
        menu.exec(self.tree.viewport().mapToGlobal(pos))
        menu.deleteLater()
    def deleteFeature(self):
        n=self.tree.currentItem()
        if not n or not n.data(0,Q.UserRole):return
        o=self.d.getObject(n.data(0,Q.UserRole))
        o=getattr(o,'LapSource',o)
        if SJ.ours(o):o=SJ.master(o)
        def supported(f):
            if hasattr(f,'LapParts') or hasattr(f,'LapSource'):return True
            if AO.ours(f) or CM.ours(f) or getattr(f,'FollowBase',None):return True
            if RP.ours(f):return True
            if SJ.ours(f):return True
            if f.TypeId==CP.BINDER or getattr(f,'InsertedSolid',False):return True
            if FM.ours(f):return True
            if ART.ours(f) or VS.sketch(f) or VS.feature(f):return True
            return f.TypeId in (M.SK,)+M.SOLIDS or M.boolean(f) or BP.ours(f) or O.linked(f) or F.ours(f)
        items=FD.dependents(o)
        if not all(supported(f) for f in items):
            raise ValueError(self.t('Select a regular part feature/اختار عملية من قطعة عادية'))
        if len(items)>1:
            msg=self.t('Delete with dependent operations?/مسح العملية وكل العمليات التابعة؟')
            box=W.QMessageBox
            if box.question(self,o.Label,msg+'\n'+'\n'.join(f.Label for f in items[:-1]),box.Yes|box.Cancel,box.Cancel)!=box.Yes:return
        self.v.notes.set()
        FD.remove(items)
        self.current=self.editName=''
        self.changed()
    def normalTo(self):
        if self.face:
            obj,key=self.face
            frame=O.frame(self.d.getObject(obj).Shape.getElement(key))
        elif self.item() and self.item().TypeId==M.SK:
            frame=sketch_frame(self.item())
        else:frame=M.plane_frame(self.plane or 'XY')
        n=frame.Rotation.multVec(A.Vector(0,0,1))
        self.v.cam.SetFocalPoint(*frame.Base)
        self.v.cam.SetPosition(*(frame.Base+n*100))
        self.v.cam.SetViewUp(*frame.Rotation.multVec(A.Vector(0,1,0)))
        self.v.view('fit')
    def setPlane(self,index):
        self.picker.closePicker()
        self.plane=['','XY','XZ','YZ'][index]
        if self.plane:
            self.face=None
            self.editName=''
            self.v.highlightFace()
    def onFace(self,cut,mode):
        self.begin(mode)
        self.pending=cut
    def begin(self,mode):
        self.v.numeric.reset()
        if J.root(self.d) or S.sheet(self.d) or self.d.getObject('BoxParameters'):raise ValueError(self.t('Start a new part/افتح بارت جديد'))
        self.pending=None;self.support=None
        self.sketchBody=self.activeBody()
        if not self.face and not self.editing() and len(M.bodies(self.d))>1 and not self.sketchBody:
            raise ValueError(self.t('Select body/اختار جسم'))
        seq=M.features(self.sketchBody) if self.sketchBody else []
        if self.editing():
            s=self.item()
            cam=self.v.cam
            frame=sketch_frame(s)
            keep=getattr(self.v,'picture',None) and frame.Rotation.multVec(A.Vector(0,0,1)).dot(A.Vector(*cam.GetViewPlaneNormal()))>.999999
            if keep:focus,eye,scale=cam.GetFocalPoint(),cam.GetPosition(),cam.GetParallelScale()
            self.v.begin(mode,0,frame)
            self.v.notes.set(s)
            PIC.display(self.v,s,True)
            if keep:
                cam.SetFocalPoint(*focus)
                cam.SetPosition(*eye)
                cam.SetParallelScale(scale)
            self.v.draw()
            return
        if self.face:self.support=(self.d.getObject(self.face[0]),self.face[1])
        elif seq and not self.plane:self.support=M.topface(seq[-1])
        if self.support:
            obj,sub=self.support
            face=obj.Shape.getElement(sub)
            if not isinstance(face.Surface,Part.Plane):raise ValueError(self.t('Pick a flat face/اختار وجه مستوٍ'))
            self.v.highlightFace(face)
            self.v.begin(mode,0,O.frame(face))
        else:
            self.v.begin(mode,0,M.plane_frame(self.plane) if self.plane in ("XZ","YZ") else None)
            if self.sketchBody and len(M.bodies(self.d))>1:
                self.v.bodyHidden=list(self.v.items)
                for a in self.v.bodyHidden:a.VisibilityOff()
                self.v.draw()
    def createSketch(self):
        obj,sub=self.support or (None,None)
        external=obj and obj.TypeId not in M.SOLIDS
        if external:s=self.d.addObject(M.SK,'Sketch')
        else:
            body=self.sketchBody or self.d.addObject(M.BODY,'Body')
            s=body.newObject(M.SK,'Sketch')
        if obj:
            s.AttachmentSupport=[(obj,[sub])]
            s.MapMode='FlatFace';self.d.recompute()
            s.AttachmentOffset=s.Placement.inverse().multiply(self.v.frame)
        else:s.Placement=M.plane_frame(self.plane)
        return s
    def profile(self,mode,a,b):
        if mode=='BendLine':return BU.drawn(self,a,b)
        x,y=a;u,v=b
        if mode=='Rectangle' and min(abs(x-u),abs(y-v))<.01:return
        pending=self.pending
        with M.transaction(self.d,'Sketch profile'):
            s=self.editing() or self.createSketch()
            FD.append(s,mode,a,b)
            X.check(s)
        self.drawComplete(s)
        if pending is not None:self.solid(pending)
    def solid(self,cut,length=None):
        if WB.feature(self.d):raise ValueError(self.t('Create cuts before adding the bend/اعمل الفتحات قبل إضافة الثنية'))
        s=self.item()
        if VS.sketch(s):return VUI.solid(self,s,cut)
        if not s or s.TypeId!=M.SK:
            if self.face:return self.onFace(cut,'Circle' if cut else 'Rectangle')
            self.ribbon(1)
            self.statusBar().showMessage(self.t('Select a flat face or sketch first/اختار وجه مستوٍ أو اسكتش الأول'),8000)
            return
        bad=FD.problems(s)
        if bad:
            self.editSketch()
            self.v.notes.errors=[tuple(p) for p in bad]
            self.v.draw()
            self.statusBar().showMessage(self.t('Red crosses mark gaps or intersections/العلامات الحمراء عند الفتحات أو التقاطعات'))
            return
        reverse=through=False
        if length is None:
            dlg=Depth(self,s,cut)
            if not dlg.exec():return
            length,reverse,through=dlg.params()
        o=O.apply(s,cut,length,reverse,through);self.changed(o);self.managerPage(False)
        self.v.r.ResetCameraClippingRange();self.v.draw()
        if self.tab==1:self.ribbon(0)
    def moveSketch(self):
        from form_panel import MoveSection
        dlg=MoveSection(self)
        if dlg.exec():
            self.changed(dlg.section)
            self.v.view('iso')
    def form(self,m,o=None):
        if S.sheet(self.d) or self.d.getObject('BoxParameters'):raise ValueError(self.t('Start new part/افتح بارت جديد'))
        if m=='Guided patch':
            from guided_panel import GuidedPanel as FormPanel
        else:
            from form_panel import FormPanel
        dlg=FormPanel(self,m,o)
        if dlg.exec():
            self.changed(dlg.resultObject);self.v.view('iso')
    def changeBox(self):
        with M.transaction(self.d,'Box'):
            for k,w in self.inputs.items():
                if w.value()<0:raise ValueError(k)
                setattr(self.d.BoxParameters,k,w.value())
            self.d.recompute()
            list(B.contours(self.d))
        self.changed();self.v.view('fit')
    def lab(self):
        from hinge_lab import open_lab
        open_lab(self)
    def study(self):
        from flex_ui import study
        study(self)
    def bend(self,flat,target=None):
        bend=WB.feature(self.d)
        if bend:
            WB.fold(self.d,flat,target)
            self.changed(target or bend)
            self.v.view('top' if all(k.Flat for k in WB.features(self.d)) else 'iso')
            return
        o=S.sheet(self.d)
        if not o:raise ValueError(self.t('Open sheet/افتح صاج'))
        vals=[self.inputs[k].value() for k in S.FIELDS] if 'Gauge' in self.inputs else S.values(o)
        S.change(o,vals,flat);self.changed(o);self.v.view('top' if flat else 'iso')
    def price(self):
        if P.Pricing(self).exec():self.changed()
def main(test=False):
    w=Studio(test)
    w.resize(int(app.primaryScreen().availableGeometry().width()*.9),int(app.primaryScreen().availableGeometry().height()*.9))
    w.setEnabled(False)
    w.show()
    def maximize():
        w.showMaximized()
        w.v.Initialize()
    C.QTimer.singleShot(0,maximize)
    def start():
        try:
            w.new()
            w.ribbon(0)
            if not test and len(sys.argv)==2 and sys.argv[1]:
                project=Path(sys.argv[1])
                if project.suffix.lower()=='.fcstd':
                    w.run(lambda:w.load(project))
            w.v.view('iso')
            w.setEnabled(True)
            print('READY',w.windowTitle(),w.size(),w.v.size(),w.isVisible(),flush=True)
            if test:
                from foundation_test import run
                run(w)
        except Exception:traceback.print_exc()
    C.QTimer.singleShot(150,start)
    return app.exec()
