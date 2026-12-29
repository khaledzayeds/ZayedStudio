"""Open laser centerlines, in mm. x is across the bend and y runs along it."""
import math

PATTERNS=('Off','Straight','Serpentine','Morse','Hex','Zigzag','Stair')
DEFAULT=('Off',3.,18.,2.,1.5)
LIMIT=5000

def generate(zone,settings):
    half,left,right,kerf=zone
    style,pitch,length,bridge,margin=settings
    if style=='Off':return []
    if style not in PATTERNS or not all(math.isfinite(v) and v>0 for v in settings[1:]):
        raise ValueError('Check dimensions • راجع الأبعاد')
    if pitch<=kerf or length<=kerf:
        raise ValueError('Pitch and length must exceed kerf • المسافة والطول لازم يتعدّوا عرض القطع')
    amp=(pitch-kerf)*.28 if style in ('Serpentine','Hex','Zigzag') else 0.
    clear=margin+kerf/2
    count=1+math.floor(2*(half-clear-amp)/pitch)
    if count<2:raise ValueError('Need two rows. Reduce pitch or margin • قلل المسافة أو الهامش لصفّين على الأقل')
    gap=bridge+kerf
    period=length+gap
    if count>LIMIT:raise ValueError('Too many rows • عدد الصفوف كبير')
    lines=[]
    for i in range(count):
        x=(i-(count-1)/2)*pitch
        # The strip ends may be skew. Inset along their normals, including wave amplitude.
        slopes=[(r-l)/(2*half) for l,r in zip(left,right)]
        lo,hi=[l+(x+half)*s+sign*(clear*math.hypot(1,s)+amp*abs(s))
               for l,s,sign in zip(left,slopes,(1,-1))]
        if hi-lo<length:raise ValueError('Reduce slot length or margin • قلل طول الشق أو الهامش')
        if len(lines)+(hi-lo)/period>LIMIT:raise ValueError('Too many slots • زوّد المسافات بين الشقوق')
        sign=1 if i%2==0 else -1
        # Anchor phases to one common baseline, even on inclined strips.
        phases=3 if style=='Stair' else 2
        start=min(left[0],right[0])+clear+period*(i%phases)/phases
        start+=math.floor((lo-start)/period)*period
        previous=len(lines)
        while start<hi:
            y=max(start,lo)
            end=min(start+length,hi)
            start+=period
            size=end-y
            if size<max(kerf+.05,min(length*.22,2.)):continue
            def point(a,b):return (x+sign*amp*a,y+size*b)
            if style=='Serpentine':
                path=[point(math.sin(j*math.tau/32),j/32) for j in range(33)]
            elif style=='Hex':
                path=[point(a,b) for a,b in [(0,0),(1,.16),(1,.34),(0,.5),(-1,.66),(-1,.84),(0,1)]]
            elif style=='Zigzag':
                path=[point(0,0),point(1,.25),point(-1,.75),point(0,1)]
            elif style=='Morse' and size>gap+4*max(.3,kerf):
                short=(size-gap)/4
                cut=short if sign>0 else 3*short
                lines.append([(x,y),(x,y+cut)])
                path=[(x,y+cut+gap),(x,end)]
            else:path=[(x,y),(x,end)]
            lines.append(path)
            if len(lines)>LIMIT:raise ValueError('Too many slots • زوّد المسافات بين الشقوق')
        if previous==len(lines):raise ValueError('Empty row • قلل الطول أو المسافة')
    return lines
