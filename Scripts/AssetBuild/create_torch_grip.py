"""Bake the project's own right-hand grasp around the existing 32 mm rubber grip.

In Unreal export /Game/XRMannequins/Animations/A_MannequinsXR_Grasp_Right
with its preview mesh and no LODs. Pass the exported FBX after Blender's --.
The result is a fixed pose with the same pivot as SM_TacticalFlashlight.
"""
import bpy
import sys
import math
from mathutils import Matrix, Vector
from pathlib import Path

OUT=Path(__file__).resolve().parents[2]/'SourceAssets'/'Ward'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=.01
bpy.ops.import_scene.fbx(filepath=sys.argv[sys.argv.index('--')+1],use_anim=True)
sc.frame_set(1)
rig=next(o for o in sc.objects if o.type=='ARMATURE')
hand=next(o for o in sc.objects if o.type=='MESH')
# The template's grasp intentionally leaves the trigger finger extended.
# Curl the three phalanges around the end of the handle.
rig.animation_data_clear()
for joint,angle in [('index_01_r',52),('index_02_r',67),('index_03_r',38)]:
    bone=rig.pose.bones[joint]
    pivot=Matrix.Translation(bone.head)
    bone.matrix=pivot @ Matrix.Rotation(math.radians(angle),4,'X') @ pivot.inverted() @ bone.matrix
    bpy.context.view_layer.update()
ev=hand.evaluated_get(bpy.context.evaluated_depsgraph_get())
posed=ev.to_mesh()
verts=[]
faces=[]
tints=[]
for v in posed.vertices:
    a,b,c=ev.matrix_world@v.co
    # Reverse grip. Thumb rests on the tail cap with knuckles over the barrel.
    x,y,z=-a*.91,-c-1.91,-b-7.40
    r=math.hypot(y,z)
    radius=1.605 if x<3.12 else min(2.40,1.605+(x-3.12)*.39)
    if -4.58<x<5.5 and r<radius+.64 and r>.0001:
        fitted=radius-.035+.675*(r/(radius+.64))**4
        y,z=y*(fitted/r),z*(fitted/r)
    verts.append((x,y,z))
for poly in posed.polygons:
    faces.append(tuple(poly.vertices))
    tints.append((.19,.177,.145))
ev.to_mesh_clear()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# A rib-knit inner cuff, leather binding and two narrow stitched bands.
def cuff(rings,tint,rib=0,n=96):
    first=len(verts)
    for k,(z,rx,ry) in enumerate(rings):
        for i in range(n):
            angle=math.tau*i/n
            ridges=rib*math.cos(32*angle)
            x=.06+(z+7)*.23+(rx+ridges)*math.cos(angle)
            y=-1.98+(z+7)*.31+(ry+ridges)*math.sin(angle)
            verts.append((x,y,z+.10*math.sin(2*angle)))
        if k:
            j=first+(k-1)*n
            for i in range(n):
                a=j+i
                b=j+(i+1)%n
                faces.append((a,b,b+n,a+n))
                tints.append(tint)
    faces.append(tuple(reversed(range(first,first+n))))
    faces.append(tuple(range(len(verts)-n,len(verts))))
    tints.extend([tint,tint])

cuff([(-12.4,3.54,2.77),(-12.18,3.75,2.91),(-11.48,3.77,2.98),
      (-9.3,3.58,2.82),(-8.1,3.44,2.69),(-7.3,3.4,2.56),(-6.96,3.1,2.28)],(.083,.11,.102),.06)
cuff([(-10.66,3.72,2.93),(-10.48,3.87,3.08),(-9.13,3.73,2.97),(-8.97,3.52,2.79)],(.18,.129,.076))
for z,rx,ry in [(-10.33,3.87,3.1),(-9.23,3.78,3.)]:
    cuff([(z-.058,rx,ry),(z,rx+.035,ry+.035),(z+.058,rx,ry)],(.37,.29,.17),n=48)

name='SM_TorchGrip'
me=bpy.data.meshes.new(name)
me.from_pydata(verts,[],faces)
me.update()
ob=bpy.data.objects.new(name,me)
sc.collection.objects.link(ob)
me.materials.append(bpy.data.materials.new('M_Grip'))
color=me.color_attributes.new(name='Leather',type='BYTE_COLOR',domain='CORNER')
uv=me.uv_layers.new(name='Grain')
for poly,tint in zip(me.polygons,tints):
    poly.use_smooth=True
    axis=max(range(3),key=lambda j:abs(poly.normal[j]))
    for i in poly.loop_indices:
        x,y,z=me.vertices[me.loops[i].vertex_index].co
        a,b=(x,y) if axis==2 else (y if axis==0 else x,z)
        uv.data[i].uv=(a/8,b/8)
        color.data[i].color=(*tint,1.)
ob.select_set(True)
bpy.context.view_layer.objects.active=ob
OUT.mkdir(exist_ok=True,parents=True)
bpy.ops.export_scene.fbx(filepath=str(OUT/(name+'.fbx')),use_selection=True,
    object_types={'MESH'},bake_anim=False,use_triangles=True,add_leaf_bones=False,
    axis_forward='-Y',axis_up='Z',global_scale=1.,apply_unit_scale=True,
    apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='FACE')
print("Grip baked",len(verts),len(faces))
