"""Linear driving relationships between existing sketch and feature dimensions."""
import model as M


def fields(d):
    for obj in d.Objects:
        if getattr(obj,'VectorProfile',None) and not obj.Through:
            yield obj,'Depth',obj.Label+' · '+obj.Name+' · Depth',obj.Depth.Value
        if obj.TypeId in (M.PAD,M.CUT) and obj.Type=='Length':
            yield obj,'Length',obj.Label+' · '+obj.Name+' · Length',obj.Length.Value
        elif obj.TypeId==M.SK:
            for i,c in enumerate(obj.Constraints):
                if c.Type in ('Distance','DistanceX','DistanceY','Radius','Diameter') and obj.getDriving(i):
                    path='Constraints.'+c.Name if c.Name else 'Constraints[%d]'%i
                    yield obj,path,obj.Name+' · '+(c.Name or c.Type+' '+str(i+1)),c.Value


def expression(field):
    obj,path,*_=field
    keys={path}
    if obj.TypeId==M.SK:
        for i,c in enumerate(obj.Constraints):
            if c.Name and path=='Constraints.'+c.Name:keys.add('Constraints[%d]'%i)
    return next((expr for k,expr in obj.ExpressionEngine if k.lstrip('.') in keys),'')


def set_link(target, source=None, scale=1, offset=0):
    obj,path,*_=target
    formula=None
    if source:
        parent,key,*_=source
        if parent==obj or parent in obj.InListRecursive or parent.Document!=obj.Document:
            raise ValueError('Circular dependency • ارتباط دائري')
        formula=f'{parent.Name}.{key} * ({scale:.10f}) + ({offset:.10f} mm)'
    with M.transaction(obj.Document,'Link dimension'):
        obj.setExpression(path,formula)
        obj.Document.recompute()
        for b in M.bodies(obj.Document):
            M.check(b)
            M.check_cuts(b)
        if 'Invalid' in obj.State:
            raise ValueError(obj.getStatusString())


def editor(w):
    from link_panel import show
    show(w)
