"""Procedural board finishes. Coordinates and thicknesses are in millimetres."""
from functools import lru_cache
import math
import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from vtkmodules.vtkCommonDataModel import vtkImageData
from vtkmodules.vtkRenderingCore import vtkTexture, vtkLight

def light_studio(renderer):
    # Camera-space soft key, cool fill and high rim. Do not change scene geometry.
    renderer.AutomaticLightCreationOff()
    for position,colour,power in [
        ((-.48,.8,1), (1,.96,.89), .92),
        ((.85,-.2,.8), (.82,.91,1), .48),
        ((.45,.9,-.8), (1,.93,.82), .42)]:
        lamp=vtkLight()
        lamp.SetLightTypeToCameraLight()
        lamp.SetPosition(*position)
        lamp.SetFocalPoint(0,0,0)
        lamp.SetColor(*colour)
        lamp.SetIntensity(power)
        renderer.AddLight(lamp)

@lru_cache(maxsize=4)
def texture(material):
    """Seamless growth rings with broad figure, fine fibres and scattered pores."""
    size=1024
    rng=np.random.default_rng(3487)
    x=np.arange(size,dtype=np.float32)[None,:]*(math.tau/size)
    y=x.T
    noise=rng.standard_normal((size,size),dtype=np.float32)
    if material=='MDF':
        tone=.94+.045*noise
    else:
        oak=material=='Oak'
        walnut=material=='Walnut'
        # Variable spacing keeps neighbouring rings from looking like stripes.
        bow=np.sin(x+1.4*np.sin(y))+.55*np.cos(2*x-y)+.17*np.cos(3*x+3*y)
        grain=y+(.165 if walnut else .097)*bow+.007*np.sin(5*x+7*y)
        # Small, elliptical knots divert fibres without breaking periodicity.
        knots=0
        for cx,cy in [(1.35,1.18),(4.72,5.19)]:
            r2=24*(1-np.cos(x-cx))+61*(1-np.cos(y-cy))
            grain=grain+.92*np.sin(y-cy)*np.exp(-r2)
            knots=knots+np.exp(-10*r2)+.33*np.exp(-2*r2)
        phase=(21 if walnut else 29)*grain+2.6*np.sin(7*grain)+.55*np.sin(2*x+13*grain)
        dark=(.5+.5*np.cos(phase))**8*(.72+.28*np.cos(5*grain+x))
        fibres=np.sin(213*grain+1.7*np.sin(11*x+4*y))+.6*np.cos(365*grain+2*np.sin(8*x))
        pores=np.maximum(noise-1.05,0)
        pores=(pores+np.roll(pores,1,1)+np.roll(pores,2,1))/3
        contrast=1.0 if oak else .84 if walnut else .63
        tone=.92+contrast*(.065*np.cos(3*grain)+.032*np.sin(phase)-.19*dark-.34*knots+
              .04*fibres+.029*noise-(.29 if oak else .12)*pores*(.45+dark))
    rgb=np.clip(tone[:,:,None]*np.array([256,251,243],dtype=np.float32),0,255).astype(np.uint8)
    tile=vtkImageData()
    tile.SetDimensions(size,size,1)
    tile.GetPointData().SetScalars(numpy_to_vtk(rgb.reshape(-1,3),deep=True))
    tex=vtkTexture()
    tex.SetInputData(tile)
    tex.RepeatOn()
    tex.InterpolateOn()
    tex.MipmapOn()
    return tex

def shade(actor,board,points,local=False,offset=0,folded=False):
    """For animated folds keep the original point buffer and its flat UVs."""
    material=board.BoardMaterial if board else 'Birch plywood'
    prop=actor.GetProperty()
    prop.SetAmbient(.23);prop.SetDiffuse(.73)
    prop.SetSpecular(.035 if material=='MDF' else .08);prop.SetSpecularPower(22)
    mapper=actor.GetMapper()
    if local:
        data=mapper.GetInputAlgorithm().GetInput()
        xyz=np.asarray(points)
    else:
        # Compute coordinates after vertex splitting so cut walls have their own UVs.
        mapper.Update()
        data=mapper.GetInput()
        xyz=vtk_to_numpy(data.GetPoints().GetData())
        normals=vtk_to_numpy(data.GetPointData().GetNormals())
        if board:
            frame=board.Profile[0].Placement.inverse().toMatrix()
            axes=np.asarray(frame.A).reshape(4,4)[:3,:]
            xyz=xyz@axes[:,:3].T+axes[:,3]
            normals=normals@axes[:,:3].T
        else:
            axis=np.ptp(xyz,axis=0).argmin()
            order=[i for i in range(3) if i!=axis]+[axis]
            xyz=xyz[:,order]
            normals=normals[:,order]
    x,y,z=xyz.T
    if folded:
        # A vertical flange is still a broad face. Project steep faces onto
        # their dominant plane instead of treating them as laser-cut edges.
        dominant=np.abs(normals).argmax(axis=1)
        x=np.where(dominant==0,z,x)
        y=np.where(dominant==1,z,y)
    a=math.radians(board.GrainAngle if board else 0)
    c,s=math.cos(a),math.sin(a)
    u=(c*x+s*y)/280+offset*.19
    v=(-s*x+c*y)/105+offset*.37
    if not local:
        colour=np.full((len(x),3),255,dtype=np.uint8)
        if not folded:
            edges=np.abs(normals[:,2])<.25
            v[edges]=z[edges]/65
            colour[edges]=[170,137,111]
        # Direct point colours replace diffuse tint, so include the species colour.
        colour[:]=colour*np.array(prop.GetColor())
        data.GetPointData().SetScalars(numpy_to_vtk(colour,deep=True))
        mapper.SetInputData(data)
        mapper.SetColorModeToDirectScalars()
    uv=np.column_stack((u,v)).astype(np.float32)
    data.GetPointData().SetTCoords(numpy_to_vtk(uv,deep=True))
    actor.SetTexture(texture(material))
