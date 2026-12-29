"""Full-span orthogonal boards. Each shared prism is partitioned just once."""
from itertools import combinations

def key(a,b):return '|'.join(sorted([a,b]))

def inner(panel):return 0<panel[1]<100

def types(a,b):
    if inner(a) and inner(b):return ('Lap','Reverse')
    return ('Finger','Tabs','Butt')

def plan(dims,t,pitch,boards,joints):
    if t<=0 or min(dims)<6*t or pitch<t:raise ValueError('Check dimensions and pitch • راجع المقاسات وخطوة الأسنان')
    pos={n:(dims[axis]-t)*pct/100 for n,(axis,pct) in boards.items()}
    if any(not 0<=pct<=100 for axis,pct in boards.values()):raise ValueError('Position outside assembly')
    if len({axis for axis,pct in boards.values() if 0<pct<100})==3:
        raise ValueError('Three internal dividers cross • تقاطع داخلي ثلاثي غير مدعوم')
    cuts={n:[] for n in boards}
    for a,b in combinations(boards,2):
        pa,pb=boards[a],boards[b]
        i,j=pa[0],pb[0]
        if i==j:
            if abs(pos[a]-pos[b])<2*t-1e-7:raise ValueError('Parallel boards too close • الألواح متقاربة')
            continue
        k=3-i-j
        length=dims[k]
        options=types(pa,pb)
        mode=joints.get(key(a,b),options[0])
        if mode not in options:raise ValueError('Incompatible joint • راجع الوصلة')
        # A continuous outer wall takes priority over a divider. Axis order breaks ties.
        main,other=sorted([a,b],key=lambda n:(inner(boards[n]),boards[n][0]))
        def notch(n,start,end):
            partner=b if n==a else a
            cuts[n].append((boards[partner][0],pos[partner],k,start,end))
        if mode in ('Lap','Reverse'):
            if mode=='Reverse':main,other=other,main
            notch(main,0,length/2)
            notch(other,length/2,length)
            continue
        if mode=='Butt':
            notch(other,0,length)
            continue
        # Leave all triple junctions unbroken. At corners the same board wins both pairs.
        zones=sorted((pos[n],pos[n]+t) for n,(axis,_) in boards.items() if axis==k)
        stops=[(0,0)]+zones+[(length,length)]
        cursor=0
        count=0
        for (_,lo),(hi,_) in zip(stops,stops[1:]):
            if hi-lo<3*t:continue
            teeth=max(1,int((hi-lo)/pitch/2))
            if mode=='Tabs':teeth=min(2,teeth)
            step=(hi-lo)/(2*teeth+1)
            while step<t and teeth>1:
                teeth-=1
                step=(hi-lo)/(2*teeth+1)
            for m in range(teeth):
                start=lo+(2*m+1)*step
                end=start+step
                notch(other,cursor,start)
                notch(main,start,end)
                cursor=end
                count+=1
        if not count:raise ValueError('No room for joint • مفيش مساحة للتعشيق')
        notch(other,cursor,length)
    return pos,cuts
