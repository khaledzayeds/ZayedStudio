"""Desktop export actions and lifetime of asynchronous Blender jobs."""
import json, os, re, tempfile
from pathlib import Path
from PySide6 import QtCore as C
import Part
import assembly as J, wood, wood_bend as WB, living_hinge as H
import zayed_sheet as S, zayed_panels as B

def version(path):
    return tuple(map(int,re.findall(r'\d+',path.parent.name)))

def start_blender(window,binary,fn):
    tmp=tempfile.TemporaryDirectory()
    job=C.QProcess(window)
    window.jobs.append(job)
    connected=False
    def cleanup():
        if job not in window.jobs:return
        if connected:C.QCoreApplication.instance().aboutToQuit.disconnect(shutdown)
        window.jobs.remove(job)
        job.deleteLater()
        tmp.cleanup()
    def done(code,*_):
        if job not in window.jobs:return
        try:
            msg=bytes(job.readAll()).decode('utf8','replace')
            ok=code==0 and 'BLEND PASS' in msg
            window.statusBar().showMessage(fn if ok else 'Blender error',15000)
            if not ok:print(job.errorString(),msg,flush=True)
        finally:cleanup()
    def error(reason):
        if reason==C.QProcess.FailedToStart:done(-1)
    def shutdown():
        if job in window.jobs:
            job.kill()
            job.waitForFinished(3000)
            cleanup()
    try:
        src=Path(tmp.name)/'mesh.json'
        src.write_text(json.dumps(window.v.scene),encoding='utf8')
        env=C.QProcessEnvironment.systemEnvironment()
        for k in ('PYTHONPATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM_PLUGIN_PATH','PYTHONHOME'):env.remove(k)
        job.setProcessEnvironment(env)
        job.setProcessChannelMode(C.QProcess.MergedChannels)
        job.finished.connect(done)
        job.errorOccurred.connect(error)
        C.QCoreApplication.instance().aboutToQuit.connect(shutdown)
        connected=True
        window.statusBar().showMessage('Blender …')
        job.start(str(binary),['--background','--factory-startup','--disable-autoexec','--python-exit-code','1',
                               '--python',str(Path(__file__).with_name('blend_export.py')),'--',str(src),fn])
    except Exception:
        cleanup()
        raise

class ExportActions:
    def dxf(self):
        import artwork
        designs=[o for o in self.d.Objects if artwork.ours(o)]
        if designs:
            import part_refs,flat_ui
            for item in self.visible_objects(self.d):
                source,_,joints=part_refs.trace(item)
                if joints and artwork.ours(source):
                    return flat_ui.show(self)
            o=self.item()
            if not artwork.ours(o):
                if len(designs)!=1:raise ValueError(self.t('Select artwork/اختار الزخرفة من الشجرة'))
                o=designs[0]
            fn=self.output('dxf')
            if fn:artwork.export_face(o,fn)
            return
        if J.root(self.d):
            fn=self.output('dxf')
            if fn:J.export(self.d,fn)
            return
        boards=[o for o in self.d.Objects if wood.tagged(o)]
        if len(boards)>1:raise ValueError(self.t('One board per part/لوح واحد لكل ملف'))
        if not boards and not self.d.getObject('BoxParameters') and not S.sheet(self.d):raise ValueError(self.t('Create a wood board, sheet or box first/أنشئ لوح خشب أو صاج أو علبة الأول'))
        if boards and any(H.settings(o)[0]!='Off' for o in WB.features(self.d)) and any(not o.Flat for o in WB.features(self.d)):
            raise ValueError(self.t('Unfold all bends before DXF/افرد كل الثنيات قبل تصدير DXF'))
        fn=self.output('dxf')
        if fn:
            if boards:wood.export(boards[0],fn)
            elif S.sheet(self.d):S.export(S.sheet(self.d),fn)
            else:B.export(self.d,fn)
    def export(self,ext):
        objects=[o.Shape for o in self.visible_objects(self.d) if o.Shape.Faces]
        if not objects:raise ValueError('No faces')
        fn=self.output(ext)
        if fn:
            sh=Part.makeCompound(objects)
            if ext=='STEP':sh.exportStep(fn)
            else:sh.exportStl(fn)
    def blend(self):
        if not self.v.scene:raise ValueError('No mesh')
        bins=Path(os.environ['ProgramFiles'],'Blender Foundation').glob('Blender */blender.exe')
        binary=max(bins,key=version,default=None)
        if not binary:raise ValueError('Blender missing')
        fn=self.output('blend')
        if fn:start_blender(self,binary,fn)
