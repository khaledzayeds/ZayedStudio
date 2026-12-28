def run():
    from pathlib import Path
    import FreeCAD as A, model as M, face_ops as O, zayed_forms
    for f in ['Side-and-Top','Cap']:
        d=A.openDocument(str(Path('Tests',f+'.FCStd').resolve()))
        target=d.Pocket001 if f=='Side-and-Top' else d.FaceCut
        old=target.Shape.Volume
        s=d.Sketch001 if f=='Side-and-Top' else target.Section
        M.resize(s,2,s.Constraints[2].Value+1)
        d.recompute();O.validate(d)
        assert target.Shape.isValid() and target.Shape.Volume<old
        print('PASS reopened and resized',f,old,target.Shape.Volume)
        A.closeDocument(d.Name)
run()
