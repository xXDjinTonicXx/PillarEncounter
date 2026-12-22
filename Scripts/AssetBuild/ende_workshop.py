"""Blender 5.0 -b --factory-startup -P Scripts/AssetBuild/ende_workshop.py"""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ende_hof import courtyard, CLEARING

src=Path(__file__).resolve().parents[2]/'SourceAssets/Rotunde'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.name='Vorplatz'
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
scene.unit_settings.length_unit='CENTIMETERS'

def collection(name,parent):
    group=bpy.data.collections.new(name)
    parent.children.link(group)
    return group

library=collection('Vorlagen · Asset Browser',scene.collection)
assembly=collection('Vorplatz',scene.collection)
assets={}
materials={}
for fbx in sorted(src.glob('SM_Ende_*.fbx')):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.fbx(filepath=str(fbx),use_anim=False,colors_type='SRGB')
    ob,=bpy.context.selected_objects
    assert ob.type=='MESH' and ob.data.polygons
    ob.name=ob.data.name=fbx.stem
    for other in list(ob.users_collection):
        other.objects.unlink(ob)
    library.objects.link(ob)
    ob.asset_mark()
    ob.asset_data.tags.new('Vorplatz')
    for i,mat in enumerate(ob.data.materials):
        key=mat.name.split('.')[0]
        if key not in materials:
            materials[key]=mat
            tree=mat.node_tree
            shader=tree.nodes.get('Principled BSDF') if tree else None
            if shader:
                color=tree.nodes.new('ShaderNodeVertexColor')
                color.location=(-580,230)
                tree.links.new(color.outputs['Color'],shader.inputs['Base Color'])
                if key=='M_Fensterschein':
                    shader.inputs['Emission Color'].default_value=(1,.37,.11,1)
                    shader.inputs['Emission Strength'].default_value=.65
        ob.data.materials[i]=materials[key]
    assets[fbx.stem]=ob
bpy.ops.object.select_all(action='DESELECT')
library.hide_render=library.hide_viewport=True

groups={}
placed=set()
def place(level,folder,model,tag,x,y,z,yaw=0,scale=1,solid=False,label=None,**extra):
    name=folder.split('/')[-1]
    if name=='Torblick':return
    if name not in groups:
        groups[name]=collection(name,assembly)
    if model=='@point':
        light=bpy.data.lights.new(label,'POINT')
        light.energy=extra['power']*1e4
        light.color=extra['color']
        light.use_custom_distance=True
        light.cutoff_distance=extra['radius']
        light.shadow_soft_size=extra['radius']*.10
        ob=bpy.data.objects.new(label,light)
    else:
        ob=assets[model].copy()
        if ob.asset_data:
            ob.asset_clear()
        if name=='Villa':
            ob.data=ob.data.copy()
        ob.name=label or model.removeprefix('SM_Ende_')
        ob['Vorlage']=model
        placed.add(model)
    groups[name].objects.link(ob)
    # Kit writes FBX vertices with reflected Y. Origin here is the gate threshold.
    ob.location=(x-3500,CLEARING-y,z-6)
    ob.rotation_euler.z=-math.radians(yaw)
    ob.scale=(scale,)*3 if isinstance(scale,(int,float)) else scale

courtyard(place)
assert set(assets)-placed=={'SM_Ende_Titel'},set(assets)-placed
cam=bpy.data.objects.new('Blick vom Tor',bpy.data.cameras.new('Tor'))
assembly.objects.link(cam)
cam.location=(0,-370,164)
target=Vector((0,1810,410))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=20
cam.data.clip_end=40000
scene.camera=cam
scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_x=1920
scene.render.resolution_y=1080
scene.render.resolution_percentage=100

def style(shading):
    shading.color_type='VERTEX'
    shading.show_cavity=True
    shading.cavity_type='WORLD'
    shading.show_shadows=True
    shading.show_specular_highlight=False

style(scene.display.shading)
bpy.context.view_layer.objects.active=bpy.data.objects['Haupthaus']
for window in bpy.context.window_manager.windows:
    for area in window.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            style(view.shading)
            view.overlay.show_floor=False
            view.overlay.show_axis_x=False
            view.overlay.show_axis_y=False
            view.overlay.show_extras=False
            view.clip_end=cam.data.clip_end
            view.region_3d.view_distance=(target-cam.location).length
            view.region_3d.view_location=target
            view.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
            view.region_3d.view_perspective='CAMERA'

bpy.data.texts.new('Vorplatz · Liesmich').write(
    'Num 0 wechselt die Kameraansicht. Die Villa hat einzeln editierbare Bauteile.\n'
    'Bäume, Gräser und Zäune teilen ihre Meshes. Für Einzeländerungen U → Objekt und Daten.\n'
    'Die unveränderten FBX-Vorlagen inklusive Titel liegen im Asset Browser.\n'
    'Die Vorschau zeigt Vertexfarben. Beleuchtung und Nebel werden in Unreal abgestimmt.\n')
print('Vorlagen',len(assets),'Objekte',{k:len(v.objects) for k,v in groups.items()})
bpy.ops.wm.save_as_mainfile(filepath=str(src/'Vorplatz.blend'),compress=True)
