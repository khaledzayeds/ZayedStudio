"""Test piece layout in flat millimetres. IDs are physical holes on the fixed grip."""
from dataclasses import dataclass
import math
from Core.hinges import PATTERNS,generate

GAP=6.
HOLE=3.

@dataclass
class Sample:
    number:int
    settings:tuple
    paths:list
    error:str=''

def variants(config,step=None):
    style,pitch,*rest=config
    if step is None:
        return [(key,pitch,*rest) for key in PATTERNS[1:]]
    if step<=0:raise ValueError('Positive pitch step required • زوّد خطوة المسافة')
    return [(style,round(pitch+i*step,4),*rest) for i in (-2,-1,0,1,2,3)]

def compare(zone,configs,height):
    half,_,_,kerf=zone
    if height<40 or kerf>=HOLE or kerf<0:raise ValueError('Check height and kerf • راجع الارتفاع وعرض القطع')
    samples=[]
    for number,config in enumerate(configs,1):
        try:
            # Require the same configuration to fit both the part and the test piece.
            generate(zone,config)
            paths=generate((half,(0,height),(0,height),kerf),config)
            samples.append(Sample(number,config,paths))
        except ValueError as exc:samples.append(Sample(number,config,[],str(exc)))
    return samples

def extent(count,half,height,grip,kerf):
    cols=min(count,3)
    rows=math.ceil(count/3)
    return (cols*(2*(half+grip)+kerf)+(cols-1)*GAP,rows*(height+kerf)+(rows-1)*GAP)

def layout(samples,half,height,grip,kerf):
    if not samples or any(s.error or not s.paths for s in samples):
        raise ValueError('Select valid samples • اختار عينات صالحة')
    if grip<16 or height<40 or not 0<=kerf<HOLE:raise ValueError('Check sample dimensions')
    width=2*(half+grip)+kerf
    total=height+kerf
    slots,ids,outer=[],[],[]
    for i,s in enumerate(samples):
        x=(i%3)*(width+GAP)
        y=(i//3)*(total+GAP)
        for line in s.paths:
            slots.append(('HINGE_%02d'%s.number,[(x+width/2+a,y+kerf/2+b) for a,b in line]))
        radius=(HOLE-kerf)/2
        for j in range(s.number):
            cx=x+grip/2+kerf/2
            cy=y+total/2+(j-(s.number-1)/2)*6
            ids.append(('CUT',[(cx+radius*math.cos(k*math.tau/48),cy+radius*math.sin(k*math.tau/48))
                              for k in range(48)]))
        outer.append(('CUT',[(x,y),(x+width,y),(x+width,y+total),(x,y+total)]))
    return slots,ids+outer
