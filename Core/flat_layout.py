"""Single-sheet rectangular nesting and nominal mm contour exchange."""
from math import isfinite
from pathlib import Path

class Contours(list):
    """Closed cut contours in machining order, with independent score paths."""
    def __init__(self,cuts,marks=()):
        super().__init__(cuts)
        self.marks=marks


def pack(parts,width,height,gap,rotate=True):
    if not all(map(isfinite,(width,height,gap))) or min(width,height)<=0 or gap<0:
        raise ValueError('Invalid sheet size')
    # Maximal empty rectangles. Each part reserves its right/top clearance.
    free=[(gap,gap,width,height)]
    placed=[]
    for label,loops,w,h in sorted(parts,key=lambda p:p[2]*p[3],reverse=True):
        fits=[]
        for x,y,r,t in free:
            for turn in ([False,True] if rotate else [False]):
                a,b=(h,w) if turn else (w,h)
                dw,dh=r-x-a-gap,t-y-b-gap
                if min(dw,dh)>=-1e-7:
                    fits.append((min(dw,dh),max(dw,dh),y,x,turn,a,b))
        if not fits:
            raise ValueError('No fit on sheet / لا توجد مساحة · '+label)
        _,_,y,x,turn,a,b=min(fits)
        right,top=x+a+gap,y+b+gap
        new=set()
        for l,d,r,t in free:
            if l>=right or d>=top or r<=x or t<=y:
                new.add((l,d,r,t))
                continue
            if l<x:new.add((l,d,x,t))
            if d<y:new.add((l,d,r,y))
            if r>right:new.add((right,d,r,t))
            if t>top:new.add((l,top,r,t))
        free=[p for p in new if not any(p!=q and p[0]>=q[0] and p[1]>=q[1]
              and p[2]<=q[2] and p[3]<=q[3] for q in new)]
        def transform(paths):
            return [[(x+h-v,y+u) if turn else (x+u,y+v) for u,v in loop] for loop in paths]
        contours=Contours(transform(loops),transform(getattr(loops,'marks',())))
        placed.append((label,contours,(x,y,x+a,y+b)))
    return placed


def write(path,placed,width,height):
    path=Path(path)
    loops=[loop for _,contours,_ in placed for loop in contours]
    marks=[line for _,contours,_ in placed for line in getattr(contours,'marks',())]
    if not loops:raise ValueError('Empty layout')
    if path.suffix.lower()=='.svg':
        lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}mm" height="{height}mm" viewBox="0 0 {width} {height}">',
               '<g id="ENGRAVE" fill="none" stroke="blue" stroke-width="0.05">']
        for line in marks:
            points=' '.join(f'{x:.6f},{height-y:.6f}' for x,y in line)
            lines.append(f'<polyline points="{points}"/>')
        lines.extend(['</g>','<g id="CUT" fill="none" stroke="black" stroke-width="0.05">'])
        for loop in loops:
            points=' '.join(f'{x:.6f},{height-y:.6f}' for x,y in loop)
            lines.append(f'<polygon points="{points}"/>')
        lines.extend(['</g>','</svg>'])
    elif path.suffix.lower()=='.dxf':
        if marks:
            from Core import vector_art  # Load the same optional dependencies as face DXF.
            import ezdxf
            doc=ezdxf.new('R2010',units=4)
            ms=doc.modelspace()
            for layer,color,paths in [('ENGRAVE',5,marks),('CUT',1,loops)]:
                doc.layers.add(layer,color=color)
                for pts in paths:
                    closed=pts[0]==pts[-1]
                    ms.add_lwpolyline(pts[:-1] if closed else pts,close=closed or layer=='CUT',
                                      dxfattribs={'layer':layer})
            doc.saveas(str(path))
            return
        lines=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1015','9','$INSUNITS','70','4',
               '0','ENDSEC','0','SECTION','2','ENTITIES']
        for loop in loops:
            lines.extend(['0','LWPOLYLINE','100','AcDbEntity','8','CUT','100','AcDbPolyline',
                          '90',str(len(loop)),'70','1'])
            for x,y in loop:lines.extend(['10',f'{x:.6f}','20',f'{y:.6f}'])
        lines.extend(['0','ENDSEC','0','EOF'])
    else:raise ValueError('Expected .svg or .dxf')
    path.write_text('\n'.join(lines)+'\n',encoding='ascii')


def pack_sheets(parts,width,height,gap,rotate=True):
    """Pack parts across as many rectangular sheets as needed.

    Returns a list of sheets; each sheet is a list of (label, Contours, box).
    Raises ValueError if any single part cannot fit on an empty sheet.
    """
    if not all(map(isfinite,(width,height,gap))) or min(width,height)<=0 or gap<0:
        raise ValueError('Invalid sheet size')
    remaining=sorted(parts,key=lambda p:p[2]*p[3],reverse=True)
    if not remaining:return []
    sheets=[]
    while remaining:
        free=[(gap,gap,width,height)]
        placed=[]
        leftover=[]
        for part in remaining:
            label,loops,w,h=part
            fits=[]
            for x,y,r,t in free:
                for turn in ([False,True] if rotate else [False]):
                    a,b=(h,w) if turn else (w,h)
                    dw,dh=r-x-a-gap,t-y-b-gap
                    if min(dw,dh)>=-1e-7:
                        fits.append((min(dw,dh),max(dw,dh),y,x,turn,a,b))
            if not fits:
                if not placed:
                    raise ValueError('Part exceeds sheet size / القطعة أكبر من اللوح · '+label)
                leftover.append(part)
                continue
            _,_,y,x,turn,a,b=min(fits)
            right,top=x+a+gap,y+b+gap
            new=set()
            for l,d,r,t in free:
                if l>=right or d>=top or r<=x or t<=y:
                    new.add((l,d,r,t))
                    continue
                if l<x:new.add((l,d,x,t))
                if d<y:new.add((l,d,r,y))
                if r>right:new.add((right,d,r,t))
                if t>top:new.add((l,top,r,t))
            free=[p for p in new if not any(p!=q and p[0]>=q[0] and p[1]>=q[1]
                  and p[2]<=q[2] and p[3]<=q[3] for q in new)]
            def transform(paths):
                return [[(x+h-v,y+u) if turn else (x+u,y+v) for u,v in loop] for loop in paths]
            contours=Contours(transform(loops),transform(getattr(loops,'marks',())))
            placed.append((label,contours,(x,y,x+a,y+b)))
        sheets.append(placed)
        remaining=leftover
    return sheets


def sheet_yield(placed,width,height):
    """Return rectangular bbox fill ratio percentage for a packed sheet."""
    total=width*height
    if total<=0:return 0.0
    used=sum((b[2]-b[0])*(b[3]-b[1]) for _,_,b in placed)
    return 100.0*used/total


def write_dxf_layered(path,placed,width=None,height=None):
    """Write pure-Python AC1015 DXF with CUT (red) and ENGRAVE (blue) layers."""
    path=Path(path)
    loops=[loop for _,contours,_ in placed for loop in contours]
    marks=[line for _,contours,_ in placed for line in getattr(contours,'marks',())]
    if not loops:raise ValueError('Empty layout')
    lines=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1015','9','$INSUNITS','70','4','0','ENDSEC',
           '0','SECTION','2','TABLES',
           '0','TABLE','2','LAYER','70',str(2 if marks else 1),
           '0','LAYER','2','CUT','70','0','62','1','6','CONTINUOUS']
    if marks:
        lines.extend(['0','LAYER','2','ENGRAVE','70','0','62','5','6','CONTINUOUS'])
    lines.extend(['0','ENDTAB','0','ENDSEC','0','SECTION','2','ENTITIES'])
    for loop in loops:
        lines.extend(['0','LWPOLYLINE','100','AcDbEntity','8','CUT','100','AcDbPolyline',
                      '90',str(len(loop)),'70','1'])
        for x,y in loop:lines.extend(['10',f'{x:.6f}','20',f'{y:.6f}'])
    for line in marks:
        if len(line)<2:continue
        lines.extend(['0','LWPOLYLINE','100','AcDbEntity','8','ENGRAVE','100','AcDbPolyline',
                      '90',str(len(line)),'70','0'])
        for x,y in line:lines.extend(['10',f'{x:.6f}','20',f'{y:.6f}'])
    lines.extend(['0','ENDSEC','0','EOF'])
    path.write_text('\n'.join(lines)+'\n',encoding='ascii')


def write_sheets(folder,stem,sheets,width,height,suffix='.dxf'):
    """Export one file per packed sheet using pure-Python layered DXF or SVG."""
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    outputs=[]
    for i,placed in enumerate(sheets,1):
        out=folder/f'{stem}-sheet-{i:02d}{suffix}'
        if suffix.lower()=='.dxf':
            write_dxf_layered(out,placed,width,height)
        else:
            write(out,placed,width,height)
        outputs.append(out)
    return outputs

