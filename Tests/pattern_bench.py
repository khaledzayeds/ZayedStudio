"""Measure build only, excluding runtime startup and rendering."""
import statistics, time
from types import SimpleNamespace
import FreeCAD as A, Part
import body_pattern as P

for n,step in [(64,10),(256,12)]:
    src=SimpleNamespace(Shape=Part.makeBox(10,10,10),State=[])
    times=[]
    for _ in range(3):
        t=time.perf_counter()
        result=P.build(src,'Linear',dict(Count=n,Delta=A.Vector(step,0,0),RowStep=A.Vector(),Rows=1))
        times.append(time.perf_counter()-t)
        assert len(result.Solids)==n
    print(n,step,times,statistics.median(times))
