"""Neutral surface kinematics in sketch coordinates, in mm and degrees."""
from dataclasses import dataclass
import math
import numpy as np

@dataclass(frozen=True)
class Crease:
    nx:float
    ny:float
    center:float
    angle:float
    length:float
    anchor:tuple

    def distance(self,p):
        return p[0]*self.nx+p[1]*self.ny-self.center

    def cuts(self,first,last):
        half=self.length/2
        if first>half or last< -half:return []
        count=max(4,math.ceil(abs(self.angle)/4))
        return [s for i in range(count+1) if first+1e-8<(s:=i*self.length/count-half)<last-1e-8]

def lerp(p,q,u):
    return tuple(a+(b-a)*u for a,b in zip(p,q))

def refine_line(points,creases):
    result=[points[0]]
    for p,q in zip(points,points[1:]):
        params=[]
        for c in creases:
            a,b=c.distance(p),c.distance(q)
            params.extend((s-a)/(b-a) for s in c.cuts(min(a,b),max(a,b)))
        result.extend(lerp(p,q,u) for u in sorted(params))
        result.append(q)
    return result

def split(poly,c,pos):
    left,right=[],[]
    p=poly[-1]
    a=c.distance(p)-pos
    for q in poly:
        b=c.distance(q)-pos
        if (a<-1e-8 and b>1e-8) or (b<-1e-8 and a>1e-8):
            hit=lerp(p,q,a/(a-b))
            left.append(hit)
            right.append(hit)
        if b<=1e-8:left.append(q)
        if b>=-1e-8:right.append(q)
        p,a=q,b
    return left,right

def refine_mesh(vertices,triangles,creases):
    """Split real source triangles at tangent lines and stations. Keep holes and side walls."""
    coords=[]
    indices={}
    faces=[]
    def vertex(p):
        key=tuple(round(x,7) for x in p)
        if key not in indices:
            indices[key]=len(coords)
            coords.append(p)
        return indices[key]
    for tri in triangles:
        polys=[[vertices[i] for i in tri]]
        for c in creases:
            parts=[]
            for poly in polys:
                ds=[c.distance(p) for p in poly]
                for pos in c.cuts(min(ds),max(ds)):
                    low,poly=split(poly,c,pos)
                    parts.append(low)
                parts.append(poly)
            polys=parts
        for poly in polys:
            ids=[vertex(p) for p in poly]
            for j in range(1,len(ids)-1):
                face=(ids[0],ids[j],ids[j+1])
                if len(set(face))==3:faces.append(face)
        if len(faces)>600000:raise ValueError('Preview mesh too large • تفاصيل كثيرة للمعاينة')
    return coords,faces

class Motion:
    """Bend a fixed width of stock, transporting downstream axes with the rigid wings."""
    def __init__(self,points,creases,mid):
        self.points=np.array(points,dtype=float)
        self.creases=creases
        self.maps=[]
        x,y,z=self.points.T
        for i,c in enumerate(creases):
            d=c.nx*x+c.ny*y-c.center+c.length/2
            idx=np.flatnonzero(d>0)
            u=np.minimum(d[idx],c.length)
            carry=[j for j in range(i+1,len(creases)) if c.distance(creases[j].anchor)>0]
            self.maps.append((idx,u,d[idx]-u,z[idx]-mid,carry))

    def pose(self,factors):
        if len(factors)!=len(self.maps):raise ValueError('Missing bend positions')
        out=self.points.copy()
        rotations=[np.eye(3) for _ in self.maps]
        for i,(c,amount) in enumerate(zip(self.creases,factors)):
            if not 0<=amount<=1:raise ValueError('Position outside slider')
            if amount==0:continue
            theta=math.radians(c.angle)*amount
            k=theta/c.length
            idx,u,tail,z,carry=self.maps[i]
            nx=rotations[i]@np.array([c.nx,c.ny,0.])
            nz=rotations[i][:,2]
            sine=np.sin(k*u)
            loss=2*np.sin(.5*k*u)**2
            dx=(1/k-z)*sine-u-tail*loss
            dz=(1/k-z)*loss+tail*sine
            out[idx]+=dx[:,None]*nx+dz[:,None]*nz
            if carry:
                turn=np.eye(3)+(math.cos(theta)-1)*(np.outer(nx,nx)+np.outer(nz,nz))
                turn+=math.sin(theta)*(np.outer(nz,nx)-np.outer(nx,nz))
                for j in carry:rotations[j]=turn@rotations[j]
        return out

def timeline(t,count,sequence):
    return [max(0.,min(1.,t*count-i)) if sequence else t for i in range(count)]
