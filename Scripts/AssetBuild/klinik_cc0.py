"""Blender 5. Convert the separate CC0 models. Dimensions in cm, local pivot at floor."""
from pathlib import Path
import bpy
from mathutils import Vector

src = Path(__file__).resolve().parents[2]/'SourceAssets'/'Rotunde'/'CC0'/'Klinik'


def convert(source, name, rust=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src/(source+'_1k.gltf')))
    bpy.ops.object.select_all(action='DESELECT')
    parts = [o for o in bpy.context.scene.objects if o.type=='MESH' and ('_rust' in o.name)==rust]
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = obj.data.name = 'SM_Klinik_'+name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bbox = [Vector(v) for v in obj.bound_box]
    lo = Vector(min(v[i] for v in bbox) for i in range(3))
    hi = Vector(max(v[i] for v in bbox) for i in range(3))
    obj.location = -(lo+hi)/2
    obj.location.z = -lo.z
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    obj.scale = (100.,)*3
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=.01
    print(name,len(parts),obj.dimensions,len(obj.data.polygons))
    assert 20 < obj.dimensions.z < 125 and obj.data.uv_layers
    obj.data.materials.clear()
    obj.data.materials.append(bpy.data.materials.new('M_'+name))
    assert 'FINISHED' in bpy.ops.export_scene.fbx(
        filepath=str(src/(obj.name+'.fbx')),use_selection=True,
        object_types={'MESH'},bake_anim=False,use_triangles=True,add_leaf_bones=False,
        axis_forward='-Y',axis_up='Z',global_scale=1.,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='FACE')


convert('metal_trash_can','Tonne',True)
convert('metal_jerrycan_green','Kanister')
