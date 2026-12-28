"""Run only in an isolated Blender background process."""
import bpy, sys, json
from pathlib import Path
source,target=sys.argv[sys.argv.index('--')+1:]
data=json.loads(Path(source).read_text(encoding='utf8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.001
scene.unit_settings.length_unit='MILLIMETERS'
for item in data:
    mesh=bpy.data.meshes.new(item['name'])
    mesh.from_pydata(item['points'],[],item['triangles'])
    mesh.validate()
    mesh.update()
    if not mesh.polygons:raise ValueError('No triangles')
    ob=bpy.data.objects.new(item['name'],mesh)
    scene.collection.objects.link(ob)
    mat=bpy.data.materials.new('Studio finish')
    mat.diffuse_color=(*item['rgb'],1)
    mesh.materials.append(mat)
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
bpy.context.view_layer.update()
expected=[(o.name,len(o.data.polygons),tuple(o.dimensions)) for o in scene.objects]
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type=='VIEW_3D':
        view=area.spaces.active
        view.clip_end=100000
        view.region_3d.view_distance=max(max(o.dimensions) for o in scene.objects)*2
        view.region_3d.view_location=bpy.context.active_object.matrix_world @ (sum((v.co for v in mesh.vertices),mesh.vertices[0].co*0)/len(mesh.vertices))
        view.shading.color_type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=target,check_existing=False)
bpy.ops.wm.open_mainfile(filepath=target)
assert bpy.context.scene.unit_settings.length_unit=='MILLIMETERS'
for name,count,dims in expected:
    o=bpy.data.objects[name]
    assert len(o.data.polygons)==count and all(abs(x-y)<.001 for x,y in zip(o.dimensions,dims))
print('BLEND PASS',expected)
