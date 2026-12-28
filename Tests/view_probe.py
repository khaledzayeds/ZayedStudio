def probe():
    from PySide6 import QtWidgets as W
    from pathlib import Path
    import json
    app=W.QApplication([])
    import FreeCAD as A,Part,zayed_forms
    from studio_view import Canvas
    w=Canvas(None);w.resize(800,600);w.show();w.Initialize()
    app.processEvents()
    d=A.openDocument(str(Path('Loft.FCStd').resolve()))
    w.rebuild([d.ZLoft])
    print(len(w.scene[0]['points']),w.world(w.rect().center()),flush=True)
    Path('Tests/loft-mesh.json').write_text(json.dumps(w.scene))
    w.close()
probe()
