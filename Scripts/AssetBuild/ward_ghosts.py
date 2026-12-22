"""Create the two original weighted apparitions. Blender 5, centimetres.
blender -b --factory-startup --python-exit-code 1 -P Scripts/AssetBuild/ward_ghosts.py
"""
from math import sin, cos, pi, tau, atan2, exp
from pathlib import Path
from random import Random
import sys
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
sys.dont_write_bytecode=True
from create_asylum_ghosts import Sculpt, apparition, HAIR, LOCK, LINEN, GAUZE, SKIN, OUT

# Procedural, tileable combed flax. The warp, weft and fibres drive the
# normal, so they pick up light from a player's hand torch at grazing angles.
def weave():
    n=512
    g=np.random.default_rng(42)
    y,x=np.mgrid[0:n,0:n]/n*tau
    def noise(bands):
        a,b=g.normal(size=(2,n,n))
        q=np.fft.fftfreq(n)*n/bands
        layer=np.fft.ifft2((a+1j*b)*np.exp(-q[:,None]**2-q[None,:]**2)).real
        return layer/layer.std()
    warp=36*x+.5*noise(4)+.47*noise(14)+.13*noise(45)
    weft=38*y+.62*noise(3)+.46*noise(13)+.18*noise(40)
    fibres=g.normal(size=(n,n))
    twill=.5+.5*np.cos((warp+weft)/2)
    h=.5*twill*np.cos(warp)+.44*(1-twill)*np.cos(weft)+.11*fibres+.18*noise(80)+.28*noise(18)
    nx=np.roll(h,1,1)-np.roll(h,-1,1)
    ny=np.roll(h,1,0)-np.roll(h,-1,0)
    rgb=np.stack([nx*.72,ny*.72,np.ones_like(h)],axis=2)
    rgb=rgb/np.linalg.norm(rgb,axis=2,keepdims=True)
    # Patched fibres, wash marks, foxing and soot flecks in the linen.
    mask=noise(5)+.46*noise(12)+.27*noise(47)+.22*fibres
    grunge=np.clip(np.abs(mask)-1,0,1)
    value=np.clip(.72-.16*mask-.18*grunge+.15*h-.41*(fibres>2.34),.15,1.)
    def save(name,c):
        texture=bpy.data.images.new(name,n,n,alpha=False,float_buffer=False)
        texture.colorspace_settings.name='Non-Color'
        pixels=np.concatenate([c,np.ones((n,n,1))],axis=2)
        texture.pixels.foreach_set(np.float32(pixels).ravel())
        texture.file_format='PNG'
        texture.filepath_raw=str(OUT/(name+'.png'))
        texture.save()
    save('T_Shroud_N',rgb*.5+.5)
    save('T_Shroud_D',np.stack([value,value*(1-.12*grunge),value*(1-.23*grunge)],axis=2)**.4545)

def sat(x):return max(0.,min(x,1.))

class Patient(Sculpt):
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.centres=[]
        self.override=None
    def loft(self,rings,mat):
        first=len(self.verts)
        index=len(self.centres)
        self.centres.append([sum(map(Vector,r),Vector())/len(r) for r in rings])
        # Preserve the sweeping silhouette but pull out broken threads along
        # the torn edge and break up the cone of the old gown.
        if index==0:
            for j,ring in enumerate(rings):
                for i,(l,f,z) in enumerate(ring):
                    rag=(1-j/9)**2 if j<=9 else 0
                    notch=max(0.,sin(i*1.36)+sin(i*2.9)*.3)
                    t=max(0.,1-z/116)
                    ring[i]=(l+.65*t*sin(z*.46+i*.5),f+.82*t*cos(z*.31+i*.6),z+rag*notch**4*9)
        super().loft(rings,mat)
        self.parts.extend([index if self.override is None else self.override]*(len(self.verts)-first))

def skeleton(s,reach):
    bones=[]
    def bone(name,head,tail,parent=None):
        bones.append((name,head,tail,parent))
    lean=1 if reach else -1
    bone('root',(0,0,0),(0,0,24))
    bone('hips',(0,0,102),(0,0,112),'root')
    bone('ribcage',(0,0,112),(0,2,146),'hips')
    bone('neck',(0,2,146),(lean*2,5,157),'ribcage')
    bone('skull',(lean*2,5,157),(lean*3,6,175),'neck')
    for sign,side in ((1,'R'),(-1,'L')):
        arm=s.centres[34 if sign<0 else 44]
        shoulder,elbow,wrist=arm[0],arm[3],arm[-1]
        palm=s.centres[35 if sign<0 else 45][-1]
        bone('arm_'+side,shoulder,elbow,'ribcage')
        bone('elbow_'+side,elbow,wrist,'arm_'+side)
        bone('wrist_'+side,wrist,palm,'elbow_'+side)
        for k in range(5):
            f=s.centres[(36 if sign<0 else 46)+k]
            bone('finger%d_'%k+side,f[0],f[-1],'wrist_'+side)
        bone('locks_'+side,(8*sign,6,154),(8*sign,6,128),'skull')
        bone('tips_'+side,(8*sign,6,128),(8*sign,6,100),'locks_'+side)
        bone('skirt_'+side,(11*sign,0,89),(19*sign,-2,49),'hips')
        bone('hem_'+side,(19*sign,-2,49),(26*sign,-3,6),'skirt_'+side)
    return bones

def links(part,xyz,s):
    f,l,z=xyz
    if part<=23:
        thigh=sat((94-z)/33)
        hem=sat((60-z)/40)
        t=sat(.5+l/18)
        return {'hips':1-thigh,'skirt_R':t*(thigh-hem),'skirt_L':(1-t)*(thigh-hem),
                'hem_R':t*hem,'hem_L':(1-t)*hem}
    if part==24:
        t=sat((z-112)/19)
        return {'hips':1-t,'ribcage':t}
    if part<=27:return {'hips':1}
    if part==28:
        return {'neck':sat((z-141)/7)-sat((z-152)/7),'ribcage':1-sat((z-141)/7),'skull':sat((z-152)/7)}
    if part<31:return {'skull':1}
    if part<=50:
        side='L' if part<41 else 'R'
        i=(part-31)%10
        a,e,w='arm_'+side,'elbow_'+side,'wrist_'+side
        if i<=2:
            t=sat((abs(l)-12)/17)*sat((151-z)/14)
            return {'ribcage':1-t,a:t}
        if i==3:
            arm=s.centres[part]
            v=Vector((l,f,z))
            axis=(arm[-1]-arm[0]).normalized()
            t=sat(.5+(v-arm[3]).dot(axis)/10)
            hand=sat(.5+(v-arm[-1]).dot((arm[-1]-arm[3]).normalized())/8)
            return {a:1-t,e:t-hand,w:hand}
        if i==4:return {w:1}
        return {'finger%d_'%(i-5)+side:1}
    t=sat((160-z)/24)
    end=sat((139-z)/29)
    root=s.centres[part][min(5,len(s.centres[part])-1)].x
    side='R' if root>0 else 'L'
    return {'skull':1-t,'locks_'+side:t-end,'tips_'+side:end}

def garment(s,reach):
    # Old seam exposed below the sash, sewn-in shoulder binding, tufts,
    # loose gauze, stray hairs and a choker of rotten stitching.
    rng=Random(170 if reach else 239)
    for i in range(125):
        j=rng.randrange(152)
        f,l,z=s.verts[j]
        length=rng.uniform(3,14)
        s.override=0
        s.tube([(l,f,z+.8,.21),(l+.35,f+rng.uniform(-1,1),z-length*.45,.12),
                (l+rng.uniform(-1,1),f+.8,z-length,.026)],GAUZE,4)
    for i in range(52):
        part=rng.randrange(51,202)
        points=s.centres[part]
        strand=[]
        for j,q in enumerate(points):
            k=j/15
            strand.append((q.x*(1+.18*k)+.8*k*sin(j+i),q.y*(1+.19*k)+.8*k*cos(i-j),
                           q.z+sin(j*3+i)-k*k*(i%12),.19*(1-k*.93)))
        s.override=part
        s.tube(strand,LOCK,4)
    for k in range(110):
        a=k*tau/110
        s.override=26
        s.tube([(sin(a+.009*j)*16.2,.2+cos(a+.009*j)*12.86,110.8+.41*j,.16) for j in range(3)],SKIN,4)

def surface(obj,s):
    mesh=obj.data
    colors=mesh.color_attributes['Patina']
    uv=mesh.uv_layers['LinenUV']
    for p in mesh.polygons:
        angles=[]
        for i in p.loop_indices:
            v=mesh.vertices[mesh.loops[i].vertex_index]
            part=s.parts[v.index]
            f,l,z=v.co
            a=atan2(l,f+.1*max(0.,100-z))
            angles.append(a)
        unwrap=(max(angles)-min(angles)>pi)
        for i,a in zip(p.loop_indices,angles):
            v=mesh.vertices[mesh.loops[i].vertex_index]
            part=s.parts[v.index]
            f,l,z=v.co
            if unwrap and a<0:a+=tau
            if part<=28:
                uv.data[i].uv=(a*(9 if part<=23 else 5)/tau,z/21+.023*sin(a*22))
            else: uv.data[i].uv=((l+.52*f)/21,z/21)
            c=colors.data[i].color
            if p.material_index<=1:
                mud=sat((36+8*sin(a*4)+13*sin(a*9+z*.1)+6*cos(a*14)-z)/13)
                m=sin(l*.47+z*.28)+.66*sin(f*.71-l*.31)+.33*sin(l*1.41+z*.93)
                dirt=sat((m-.45)*.75)
                # Dried, rust-coloured marks spreading from fingers at the
                # lower ribs. Long irregular drips run into pleat valleys.
                blood=0.
                if f>0 and z>30:
                    for k in range(4):
                        x=-9+k*2.6
                        r=(l-x-.45*sin(z*.4+k))/(.99+.12*k)
                        edge=100-k*2
                        length=12+7*k
                        blood=max(blood,exp(-r*r)*sat((edge-z)*.8)*sat((z-edge+length)*.9))
                    blood=max(blood,sat(1-((l+5)/7)**2-((z-100)/6)**2+.21*m))
                v=(1-.59*mud)*(1-.55*dirt)
                colors.data[i].color=(c[0]*v*(1-.69*blood),c[1]*v*(1-.953*blood)*(1-.25*dirt),
                                      c[2]*v*(1-.954*blood)*(1-.38*dirt),1)
            elif p.material_index==SKIN:
                t=.39+.56*sat(.45+sin(z*1.51+l*.7)*.34+.48*cos(f+z*.44))
                colors.data[i].color=(c[0]*t,c[1]*t,c[2]*t,1.)
    mesh.update()

def preview_materials(obj):
    # Keep paint and stitch scale visible while editing the source in Blender.
    # Textures live beside the scene, with no machine-specific path on disk.
    diffuse=bpy.data.images.load(str(OUT/'T_Shroud_D.png'))
    normal=bpy.data.images.load(str(OUT/'T_Shroud_N.png'))
    normal.colorspace_settings.name='Non-Color'
    for m in obj.data.materials:
        tree=m.node_tree
        bsdf=tree.nodes.get('Principled BSDF')
        bsdf.location=(150,280)
        tree.nodes.get('Material Output').location=(490,280)
        def new(kind,x,y):
            node=tree.nodes.new('ShaderNode'+kind)
            node.location=(x,y)
            return node
        def product(x,y):
            node=new('MixRGB',x,y)
            node.blend_type='MULTIPLY'
            node.inputs[0].default_value=1
            return node
        patina=new('VertexColor',-980,390)
        patina.layer_name='Patina'
        linen=new('TexImage',-1050,215)
        linen.image=diffuse
        bump=new('TexImage',-1050,-130)
        bump.image=normal
        surface=product(-620,330)
        dye=product(-310,330)
        dye.inputs[2].default_value=m.diffuse_color
        weave=new('NormalMap',-310,30)
        weave.inputs['Strength'].default_value=1. if m.name in ('M_Linen','M_Gauze') else .18
        tree.links.new(patina.outputs[0],surface.inputs[1])
        tree.links.new(linen.outputs[0],surface.inputs[2])
        tree.links.new(surface.outputs[0],dye.inputs[1])
        tree.links.new(dye.outputs[0],bsdf.inputs['Base Color'])
        tree.links.new(bump.outputs[0],weave.inputs[1])
        tree.links.new(weave.outputs[0],bsdf.inputs['Normal'])
    for img in (diffuse,normal):
        img.filepath='//'+Path(img.filepath).name

def build(name,reach):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.01
    scene.unit_settings.length_unit='CENTIMETERS'
    s=Patient()
    apparition(s,reach)
    assert len(s.centres)==202, len(s.centres)
    garment(s,reach)
    obj=s.finish(name)
    surface(obj,s)
    sk=bpy.data.armatures.new('Patient')
    rig=bpy.data.objects.new('Armature',sk)
    scene.collection.objects.link(rig)
    rig.select_set(True)
    rig.show_in_front=True
    sk.display_type='STICK'
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    groups={}
    for bone,h,t,parent in skeleton(s,reach):
        b=sk.edit_bones.new(bone)
        b.head=(h[1],h[0],h[2])
        b.tail=(t[1],t[0],t[2])
        if parent: b.parent=sk.edit_bones[parent]
        groups[bone]=obj.vertex_groups.new(name=bone)
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.parent=rig
    obj.modifiers.new('Patient','ARMATURE').object=rig
    for v in obj.data.vertices:
        weights=links(s.parts[v.index],v.co,s)
        assert abs(sum(weights.values())-1)<.0001 and min(weights.values())>=-.0001,(v.index,weights)
        for bone,t in weights.items():
            if t>.0001:groups[bone].add([v.index],t,'REPLACE')
    bpy.ops.export_scene.fbx(filepath=str(OUT/(name+'.fbx')),use_selection=True,
        object_types={'MESH','ARMATURE'},bake_anim=False,add_leaf_bones=False,axis_forward='-Y',axis_up='Z',
        global_scale=1.,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='FACE')
    preview_materials(obj)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(name+'.blend')),check_existing=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(OUT/(name+'.fbx')))
    rig,= [o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    mesh,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(rig.pose.bones)==29 and all(v.groups for v in mesh.data.vertices)
    assert 1.7<mesh.dimensions.z<2.,tuple(mesh.dimensions)
    print('FBX verified',name,len(rig.pose.bones),tuple(mesh.dimensions),len(mesh.data.polygons))

if __name__=='__main__':
    assert bpy.app.background
    OUT.mkdir(exist_ok=True,parents=True)
    weave()
    build('SK_Mourner',False)
    build('SK_Wraith',True)
