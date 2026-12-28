"""Nominal panel outline in millimetres. Axes 0,1,2 are X,Y,Z."""
from fractions import Fraction as F
from math import isfinite

NAMES=('Left','Right','Front','Back','Bottom','Top')
# Odd finger counts along width, depth, height. Same stations for each mating pair.
COUNT=(11,7,5)
def outline(index,width,depth,height,t):
    if not all(isfinite(x) and x>0 for x in [width,depth,height,t]):
        raise ValueError('All lengths must be positive')
    dims=[F(str(x)) for x in (width,depth,height)]
    t=F(str(t))
    if any(L/n<=t for L,n in zip(dims,COUNT)):
        raise ValueError('Finger pitch must exceed thickness')
    a=index//2
    u,v=[i for i in range(3) if i!=a]
    def stations(i):
        L,n=dims[i],COUNT[i]
        return sorted([t,L-t]+[L*j/n for j in range(n+1)])
    xs,ys=stations(u),stations(v)
    edges={}
    for x,X in zip(xs,xs[1:]):
        for y,Y in zip(ys,ys[1:]):
            midpoint={u:(x+X)/2,v:(y+Y)/2}
            touching=[i for i,p in midpoint.items() if min(p,dims[i]-p)<t]
            if len(touching)==2:
                # Each triple corner belongs to the lid or bottom.
                if a!=2:continue
            if len(touching)==1:
                b=touching[0]
                k=3-a-b
                j=int(midpoint[k]*COUNT[k]/dims[k])
                if a!=(max(a,b) if j%2==0 else min(a,b)):continue
            ring=[(x,y),(X,y),(X,Y),(x,Y),(x,y)]
            for p,q in zip(ring,ring[1:]):
                if (q,p) in edges:del edges[q,p]
                else:edges[p,q]=True
    follow={p:q for p,q in edges}
    if len(follow)!=len(edges):raise ValueError('Ambiguous perimeter')
    start=min(follow)
    p=start
    points=[]
    while p in follow:
        points.append(p)
        p=follow.pop(p)
    if follow or p!=start:raise ValueError('Disconnected panel')
    result=[]
    for i,(x,y) in enumerate(points):
        prev,nxt=points[i-1],points[(i+1)%len(points)]
        if prev[0]!=nxt[0] and prev[1]!=nxt[1]:result.append((float(x),float(y)))
    return result

def laser_path(points,kerf):
    # CCW external profile. Shift each supporting line half a kerf outward.
    if not isfinite(kerf) or kerf<0:raise ValueError('Invalid kerf')
    result=[]
    def sign(x):return (x>0)-(x<0)
    for i,(x,y) in enumerate(points):
        a,b=points[i-1],points[(i+1)%len(points)]
        result.append((x+sign(b[1]-a[1])*kerf/2,y-sign(b[0]-a[0])*kerf/2))
    return result
