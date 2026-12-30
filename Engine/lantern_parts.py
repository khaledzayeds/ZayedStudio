"""Hanging lantern study. Local coordinates are the actual laser profiles in mm."""
from math import cos, sin, pi, hypot

T = 3
SHEET = 400, 235


def box(x,y,w,h):
    return [(x+u*w/2,y+v*h/2) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]


def polar(x,y,n,r):
    return [(x+cos(i*2*pi/n)*r(i),y+sin(i*2*pi/n)*r(i)) for i in range(n)]


def petal(x,y,u,v,a,b):
    # Two quadratic sides meet at pointed ends.
    return [(x+a*t*u-b*s*(1-t*t)*v,y+a*t*v+b*s*(1-t*t)*u)
            for s in (1,-1) for t in [s*(i/4-1) for i in range(8)]]


def panel(front):
    def edge(i):
        return 23 if bool(i%2)==front else 20
    bottom = [(-edge(0),0)]
    for x in (-13,0,13):
        bottom += [(x-3,0),(x-3,-T),(x+3,-T),(x+3,0)]
    bottom.append((edge(0),0))
    side = [(edge(k),8*i) for i in range(1,9) for k in (i-1,i)]
    outline = bottom + side + [(x,72-y) for x,y in reversed(bottom)] + [(-x,y) for x,y in reversed(side)]
    holes = []
    for y in (18,36,54):
        holes.append(polar(0,y,16,lambda i:5.6 if i%2==0 else 3.75))
        for s in (-1,1):
            holes.append(polar(s*10.3,y,4,lambda i:1.32))
            # Open crescent with a diamond suspended between its ends.
            outer = [(-1.87+i*3.74/18) for i in range(19)]
            holes.append([(s*(10.4+5.3*cos(a)),y+5.3*sin(a)) for a in outer] +
                         [(s*(10.4+3.05*cos(a)),y+3.05*sin(a)) for a in reversed(outer)])
    for y in (9,27,45,63):
        holes.append(polar(0,y,4,lambda i:1.8))
        for s in (-1,1):
            holes.append(petal(s*10,y,1,0,6,1.35))
    return [outline]+holes


def plate(lid):
    holes = []
    for s in (-21.5,21.5):
        for x in (-13,0,13):
            holes.extend([box(x,s,6,T),box(s,x,T,6)])
    if lid:
        holes.extend([box(0,y,T,4) for y in (-4,4)])
    else:
        holes.append(polar(0,0,64,lambda i:10))
    return [box(0,0,54,54)]+holes


def curve(t,inner):
    x,a,b,h = (52,145,147,185) if inner else (67,155,158,210)
    u = 1-t
    return (x*u*u*(1+2*t)+3*(16 if inner else 20)*u*t*t,
            110*u**3+3*a*u*u*t+3*b*u*t*t+h*t**3)


def arch():
    outer = [curve(i/48,False) for i in range(49)]
    inner = [curve(i/48,True) for i in range(46)]
    right = [(52,8)]+inner
    hook = [(-6.5,158),(-5,156),(6,156),(7.5,158),
            (7.5,165),(4.5,165),(4.5,159),(-3,159),(-3,178)]
    foot = [(52,3),(58.5,3),(58.5,15),(61.5,15),(61.5,3),(67,3)]
    mirror = lambda pts:[(-x,y) for x,y in reversed(pts)]
    rail = []
    for x in range(-45,46,15):
        rail += [(x-5,3),(x-5,0),(x+5,0),(x+5,3)]
    left = [(-x,y) for x,y in right if x>6.5]
    outline = rail+foot+outer+mirror(outer)[1:]+mirror(foot)+left+hook+list(reversed(right))
    holes = []
    for s in (-1,1):
        holes.extend([box(s*x,61,0.85,76) for x in (57,62)])
        for t in (.01,.155,.32,.49,.66,.81):
            def center(z):
                p,q = curve(z,False),curve(z,True)
                return s*(p[0]+q[0])/2,(p[1]+q[1])/2
            x,y = center(t)
            dx,dy = center(t+.001)
            l = hypot(dx-x,dy-y)
            u,v = (dx-x)/l,(dy-y)/l
            holes.append(petal(x,y,u,v,3.6,1.15))
            for sign in (-1,1):
                holes.append(petal(x-4.2*u-sign*2.45*v,y-4.2*v+sign*2.45*u,u,v,1.6,.82))
    holes.append(petal(0,196,0,1,4.2,1.4))
    return [outline]+holes


def parts():
    base = [box(0,0,164,78)]+[box(x,0,10,T) for x in range(-45,46,15)]
    base += [box(x,y,T,10) for x in (-60,60) for y in (-12,12)]
    brace = [[(-21,3),(-17,3),(-17,0),(-7,0),(-7,3),(7,3),(7,0),(17,0),
              (17,3),(21,3),(21,22),(18,25),(1.5,25),(1.5,15),(-1.5,15),(-1.5,25),(-18,25),(-21,22)]]
    eye = [[(-7,147),(-6,147),(-6,144),(-2,144),(-2,147),(2,147),(2,144),(6,144),(6,147),(7,147),
            (7,159),(4,162),(-4,162),(-7,159)],
           [(-2,159),(2,159),(4.5,156.5),(4.5,152.5),(2,150),(-2,150),(-4.5,152.5),(-4.5,156.5)]]
    # label, profiles, world origin, plane, sheet translation, sheet turn
    yield 'Plinth',base,(0,0,0),'XY',(184,87),True
    yield 'Arch',arch(),(0,1.5,0),'XZ',(72,6),False
    for i,x in enumerate((-60,60)):
        yield 'Brace '+str(i+1),brace,(x-1.5,0,0),'YZ',(373,8+31*i),False
    yield 'Eye',eye,(-1.5,0,0),'YZ',(371,-72),False
    for i,(name,origin,plane) in enumerate([
            ('Front',(0,-20,72),'XZ'),('Back',(0,23,72),'XZ'),
            ('Left',(-23,0,72),'YZ'),('Right',(20,0,72),'YZ')]):
        yield name,panel(i<2),origin,plane,(254+52*(i%2),9+84*(i//2)),False
    yield 'Roof',plate(True),(0,0,144),'XY',(258,201),False
    yield 'Floor',plate(False),(0,0,69),'XY',(319,201),False
