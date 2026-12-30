"""Compare closed contour metrics independently of sheet position, flip and 90° turns."""
from math import dist
import sys
import ezdxf
from ezdxf.math import area


def metrics(path):
    doc=ezdxf.readfile(path)
    assert doc.units==4 and not doc.audit().errors
    result=[]
    for entity in doc.modelspace():
        assert entity.dxftype()=='LWPOLYLINE' and entity.closed
        points=list(entity.get_points('xy'))
        x,y=zip(*points)
        perimeter=sum(dist(a,b) for a,b in zip(points,points[1:]+points[:1]))
        result.append([area(points),perimeter,*sorted([max(x)-min(x),max(y)-min(y)])])
    return result


def compare(original,output):
    old,new=metrics(original),metrics(output)
    assert len(old)==len(new)>0
    changes=[]
    for a in old:
        b=min(new,key=lambda row:max(abs(x-y) for x,y in zip(a,row)))
        new.remove(b)
        changes.append([abs(x-y) for x,y in zip(a,b)])
    return len(old),list(map(max,zip(*changes)))


if __name__=='__main__':
    print(compare(*sys.argv[1:]))
