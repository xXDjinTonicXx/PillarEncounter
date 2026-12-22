"""Create the optional Blender source library from the individual Rotunde FBXs."""
from pathlib import Path
import bpy
import sys
import math
from mathutils import Quaternion
src=Path(__file__).resolve().parents[2]/'SourceAssets/Rotunde'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
scene.unit_settings.length_unit='CENTIMETERS'
cache={}
for group,models in [
        ('01 · Geschichte',['SM_Vess_'+n for n in ('Lotte','Sperre','Grimorium','Asche','Flamme')]),
        ('02 · Klinik',[f.stem for f in sorted(src.glob('SM_Klinik_*.fbx'))]),
        ('03 · Batterien',['SM_Batterie_Kamera','SM_Batterie_Lampe']),
        ('04 · Blutschrift',[f.stem for f in sorted(src.glob('SM_Spur_*.fbx'))])]:
    c=bpy.data.collections.new(group)
    scene.collection.children.link(c)
    for model in models:
        bpy.ops.object.select_all(action='DESELECT')
        bpy.ops.import_scene.fbx(filepath=str(src/(model+'.fbx')),use_anim=False,colors_type='SRGB')
        ob=bpy.context.selected_objects[0]
        assert ob.type=='MESH' and len(ob.data.polygons)>0
        ob.name=model
        for other in list(ob.users_collection):other.objects.unlink(ob)
        c.objects.link(ob)
        ob.hide_set(not model.endswith('Lotte'))
        ob.hide_render=not model.endswith('Lotte')
        ob.asset_mark()
        for i,mat in enumerate(ob.data.materials):
            key=mat.name.split('.')[0]
            if key not in cache:
                cache[key]=mat
                bsdf=mat.node_tree.nodes.get('Principled BSDF') if mat.node_tree else None
                if bsdf:
                    colors=mat.node_tree.nodes.new('ShaderNodeVertexColor')
                    colors.location=(-590,230)
                    mat.node_tree.links.new(colors.outputs['Color'],bsdf.inputs['Base Color'])
            ob.data.materials[i]=cache[key]
        print('Werkstatt',model,tuple(round(x,1) for x in ob.dimensions))
doll=bpy.data.objects['SM_Vess_Lotte']
assert 42<doll.dimensions.z<55
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=doll
doll.select_set(True)
for window in bpy.context.window_manager.windows:
    for area in window.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.shading.color_type='VERTEX'
            view.overlay.show_floor=False
            view.overlay.show_axis_x=False
            view.overlay.show_axis_y=False
            view.region_3d.view_distance=84
            view.region_3d.view_location=(0,5,11)
            view.region_3d.view_rotation=Quaternion((0,0,1),math.radians(171)) @ Quaternion((1,0,0),math.radians(82))
            view.clip_end=50000
bpy.ops.wm.save_as_mainfile(filepath=str(src/'Klinik.blend'),compress=True)
