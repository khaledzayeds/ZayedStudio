"""Run each *_engine.py check in its own CAD process and disposable workspace."""
import os, sys, subprocess, tempfile, time, shutil
from pathlib import Path

TESTS=Path(__file__).resolve().parent
ROOT=TESTS.parent
CAD=ROOT/'P1'/'cad'/'FreeCAD_26.3-Windows-x86_64'
PYTHON=CAD/'bin'/'python.exe'
LEGACY={'chain_engine':'PASS -1 ', 'direct_engine':'PASS redundant detected',
        'face_engine':'PASS cap and reopen','relations_engine':'PASS planes, constraints'}
INPUTS={'panel_engine':['Smart36.FCStd'],
        'coupon_engine':['Living-Hinges.FCStd'],'flex_engine':['Living-Hinges.FCStd'],
        'hinge_engine':['Multi-Bend.FCStd']}

def check(test):
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='.engine-') as tmp:
        work=Path(tmp)
        folder=work/'Tests'
        folder.mkdir()
        shutil.copy2(test,folder/test.name)
        for name in INPUTS.get(test.stem,[]):shutil.copy2(TESTS/name,folder/name)
        if test.stem=='face_engine':shutil.copy2(ROOT/'Loft.FCStd',work/'Loft.FCStd')
        env=os.environ.copy()
        env.pop('PYTHONHOME',None)
        env.pop('PYTHONOPTIMIZE',None)
        paths=[CAD/'bin',CAD/'lib',ROOT,ROOT/'Engine',ROOT/'P2',TESTS]
        paths.extend(CAD/'Mod'/m for m in ('Draft','PartDesign','Sketcher'))
        plugins=CAD/'lib'/'qt6'/'plugins'
        env.update(TEMP=tmp,TMP=tmp,TMPDIR=tmp,FREECAD_USER_HOME=str(work/'profile'),
                   PYTHONPATH=os.pathsep.join(map(str,paths)),PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',
                   PATH=str(CAD/'bin')+os.pathsep+env['PATH'],QT_PLUGIN_PATH=str(plugins),
                   QT_QPA_PLATFORM_PLUGIN_PATH=str(plugins/'platforms'))
        result=subprocess.run([str(PYTHON),'-u',str(folder/test.name)],cwd=work,env=env,
                              stderr=subprocess.STDOUT,stdout=subprocess.PIPE,timeout=600)
        out=result.stdout.decode('utf8','replace')
        if result.returncode or LEGACY.get(test.stem,'PASS END') not in out:
            print(out,flush=True)
            raise RuntimeError('exit %s or missing completion marker'%result.returncode)

def main(names):
    tests=sorted(TESTS.glob('*_engine.py'))
    if names:
        missing=set(names)-{p.stem for p in tests}
        if missing:raise SystemExit('Unknown tests '+str(missing))
        tests=[p for p in tests if p.stem in names]
    if not tests or not PYTHON.exists():raise SystemExit('Missing CAD runtime or tests')
    failed=[]
    for test in tests:
        t=time.perf_counter()
        print('RUN',test.stem,flush=True)
        try:check(test)
        except Exception as exc:
            failed.append(test.stem)
            print('FAIL',test.stem,exc,flush=True)
        else:print('PASS',test.stem,round(time.perf_counter()-t,2),'s',flush=True)
    print(len(tests)-len(failed),'/',len(tests),'passed',failed,flush=True)
    return int(bool(failed))

if __name__=='__main__':sys.exit(main(sys.argv[1:]))
