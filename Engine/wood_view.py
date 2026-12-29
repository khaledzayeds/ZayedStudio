from functools import lru_cache
import math
import wood
from vtkmodules.vtkCommonCore import vtkFloatArray, VTK_UNSIGNED_CHAR
from vtkmodules.vtkCommonDataModel import vtkImageData
from vtkmodules.vtkRenderingCore import vtkTexture

@lru_cache(maxsize=1)
def texture():
    tile=vtkImageData()
    tile.SetDimensions(256,256,1)
    tile.AllocateScalars(VTK_UNSIGNED_CHAR,3)
    rgb=tile.GetPointData().GetScalars()
    for j in range(256):
        for i in range(256):
            x,y=i*math.tau/256,j*math.tau/256
            ring=y*24+3*math.sin(x+2*math.cos(y))+math.sin(2*x-4*y)
            tone=235+9*math.sin(ring)+5*math.sin(3*ring)+5*math.cos(77*y+math.sin(x))
            rgb.SetTuple3(j*256+i,tone,tone,tone)
    tex=vtkTexture()
    tex.SetInputData(tile)
    tex.RepeatOn()
    tex.InterpolateOn()
    return tex

def shade(actor,board,points,local=False):
    actor.GetProperty().SetSpecular(.09)
    if board.BoardMaterial=='MDF':return
    uv=vtkFloatArray()
    uv.SetNumberOfComponents(2)
    a=math.radians(board.GrainAngle)
    c,s=math.cos(a),math.sin(a)
    inv=board.Profile[0].Placement.inverse()
    for xyz in points:
        p=wood.M.V(*xyz)
        if not local:p=inv.multVec(p)
        uv.InsertNextTuple2((c*p.x+s*p.y)/230,(-s*p.x+c*p.y)/86)
    source=actor.GetMapper().GetInputAlgorithm().GetInput()
    source.GetPointData().SetTCoords(uv)
    actor.SetTexture(texture())
