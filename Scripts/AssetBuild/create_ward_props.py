"""Rebuild Asylum props. Run Blender -b --factory-startup --python create_ward_props.py.

Dimensions are centimetres in UE coordinates. All parts use closed solids, a
single exported mesh per prop and material slots for runtime overrides.
"""
import sys
from math import sin, cos, pi, tau
from pathlib import Path
from random import Random
import bpy
import bmesh
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "SourceAssets" / "Ward"
COLORS = {
    "Paint": (.036,.132,.124), "Iron": (.085,.104,.11),
    "Brass": (.54,.288,.076), "Glass": (.28,.45,.43),
    "Hollow": (.005,.008,.01), "Enamel": (.67,.633,.5),
    "Indicator": (.69,.92,.79), "Rust": (.29,.075,.026),
}


class Model:
    def __init__(self):
        self.verts, self.faces, self.ids = [], [], []

    def loft(self, loops, mat):
        start = len(self.verts)
        n = len(loops[0])
        for loop in loops:
            self.verts.extend((x,-y,z) for x,y,z in loop)
        self.faces.append(tuple(range(start,start+n)))
        for layer in range(len(loops)-1):
            for i in range(n):
                a = start + i
                b = start + (i+1)%n
                self.faces.append((a,b,b+n,a+n))
            start += n
        self.faces.append(tuple(range(start,start+n)))
        self.ids.extend([mat]*(2+n*(len(loops)-1)))

    def box(self, mat, center, size, bevel=0., tilt=0.):
        x,y,z=center
        d,w,h=(v*.5 for v in size)
        b=min(bevel,d*.85,w*.85,h*.85)
        # Keep small parts and thin trim inexpensive on repeated doors.
        if b<.48 and max(size)>14:
            b=0.
        rings=[]
        layers=((-d,b),(-d+b,0),(d-b,0),(d,b)) if b else ((-d,0),(d,0))
        if b and max(size)<14 and bevel<.58:
            layers=((-d,0),(d,0))
        for t, inset in layers:
            r=b-inset*.76
            u,v=w-inset,h-inset
            outline = [(-u,-v+r),(-u+r,-v),(u-r,-v),(u,-v+r),
                       (u,v-r),(u-r,v),(-u+r,v),(-u,v-r)]
            if not b:
                outline=outline[::2]
            rings.append([(x+t*cos(tilt)-j*sin(tilt),y+i,z+j*cos(tilt)+t*sin(tilt))
                          for i,j in outline])
        self.loft(rings,mat)

    def bar(self,mat,a,b,r,n=8,r2=None):
        a,b=Vector(a),Vector(b)
        tangent=(b-a).normalized()
        side=tangent.orthogonal().normalized()
        up=tangent.cross(side)
        self.loft([[c+radius*(side*cos(tau*j/n)+up*sin(tau*j/n))
                    for j in range(n)] for c,radius in ((a,r),(b,r2 or r))], mat)

    def bolt(self,x,y,z,r=.48,side=1,mat="Brass"):
        self.bar(mat,(x-.1*side,y,z),(x+.25*side,y,z),r,6,r*.83)

    def wear(self,x,y,z,w,h,n,seed):
        # Chipped paint and thin, irregular streaks around the lower edges.
        rng=Random(seed)
        for i in range(n):
            a,b=y+rng.uniform(-w,w)*.47,z+rng.uniform(-h,h)*.47
            u,v=rng.uniform(.36,2.1),rng.uniform(.12,.67)
            self.loft([[(x+t,a-u,b),(x+t,a+u*.44,b-v),(x+t,a+u,b+v*.5),
                        (x+t,a+.1*u,b+v)] for t in (-.032,.032)],
                      "Rust" if i%3 else "Iron")

    def export(self,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts,[],self.faces)
        obj=bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(obj)
        keys=[key for key in COLORS if key in self.ids]
        for key in keys:
            mat=bpy.data.materials.new("M_"+key)
            c=(.125,.17,.085) if name=="SM_Locker" and key=="Paint" else COLORS[key]
            mat.diffuse_color=(*c,1.)
            mat.metallic=.55 if key in ("Brass","Iron") else .05
            mat.roughness=.36 if key in ("Brass","Enamel","Glass") else .7
            mesh.materials.append(mat)
        for f,mat in zip(mesh.polygons,self.ids):
            f.material_index=keys.index(mat)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        assert all(e.is_manifold for e in bm.edges)
        assert all(f.calc_area()>.000001 for f in bm.faces)
        uv=bm.loops.layers.uv.new("UV0")
        for f in bm.faces:
            axis=max(range(3),key=lambda j: abs(f.normal[j]))
            for corner in f.loops:
                v=corner.vert.co
                corner[uv].uv=(v[(axis+1)%3]/100.,v[(axis+2)%3]/100.)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.context.view_layer.update()
        destination=OUT/(name+".fbx")
        bpy.ops.export_scene.fbx(filepath=str(destination),use_selection=True,
            object_types={"MESH"},bake_anim=False,use_triangles=True,add_leaf_bones=False,
            axis_forward="-Y",axis_up="Z",global_scale=1.,apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(destination))
        model,=bpy.context.scene.objects
        assert model.type=="MESH" and model.location.length<.00001
        assert [slot.name for slot in model.material_slots]==["M_"+k for k in keys]
        coords=[model.matrix_world@v.co for v in model.data.vertices]
        bounds=[(round(min(c[i]*s for c in coords),2),round(max(c[i]*s for c in coords),2))
                for i,s in enumerate((100,-100,100))]
        expected={"SM_WardDoor":[(-9,9),(0,100),(0,210)],"SM_Switch":[(0,5),(-6.5,6.5),(-9.5,9.5)],
            "SM_Locker":[(-38,38),(-47,47),(0,210)], "SM_Fixture":[(-10,10),(-45,45),(-10,0)]}
        assert bounds==expected[name],(name,bounds)
        print("Verified",name,bounds,len(model.data.polygons),"tris",keys,flush=True)
        if "--preview" in sys.argv:
            preview(name,model)


def door(m):
    # Solid rails around an actual opening, glass set back on both sides.
    b=m.box
    for y,z,w,h in [(50,56,100,112),(50,198.5,100,23),(33,149.5,66,75),(93,149.5,14,75)]:
        b("Paint",(0,y,z),(5,w,h),.24)
    b("Glass",(0,76,149.5),(.9,20.2,75.2))
    for sign in (-1,1):
        def part(mat,x,y,z,d,w,h,bev=0.):
            b(mat,(sign*x,y,z),(d,w,h),bev)
        for y,z,w,h in [(64.8,149.5,3.8,81),(87.2,149.5,3.8,81),
                        (76,110.5,19,3.8),(76,188.5,19,3.8)]:
            part("Iron",2.5,y,z,1.9,w,h,.55)
        for y in (70,76,82):
            part("Iron",1.,y,149.5,1.3,.76,75)
        for z in range(119,187,10):
            part("Iron",1.,76,z,.81,20,.75)
        for y in (64.8,87.2):
            for z in (112,187):
                m.bolt(sign*3.46,y,z,.56,sign)
        for y,z,w,h in [(34,149,47,81),(46,60,71,66)]:
            part("Iron",2.51,y,z,.64,w,h,.22)
            part("Paint",2.9,y,z,1.4,w-2.6,h-2.6,.64)
            part("Paint",3.42,y,z,1.1,w-9.2,h-9.2,.46)
        part("Iron",2.52,50,12,.84,91,16,.24)
        for y in (8,50,92):
            for z in (6.6,17.4):
                m.bolt(sign*2.96,y,z,.46,sign)
        part("Brass",2.86,88,94,1.5,7.3,22,.55)
        for z in (85,103):
            m.bolt(sign*3.64,88,z,.48,sign,"Iron")
        m.bar("Hollow",(sign*3.6,88,90),(sign*3.9,88,90),1,8)
        part("Hollow",3.77,88,88.8,.29,.85,2.5)
        m.bar("Brass",(sign*3.5,88,98),(sign*5,88,98),3.,12,2.)
        m.bar("Brass",(sign*4,88,98),(sign*7.9,88,98),1.25,10)
        part("Brass",7.7,81.7,98,2.6,15.2,2.75,.8)
        part("Brass",6.8,74.9,98,2.6,2.,2.55,.65)
        for z in (26,105,182):
            part("Iron",2.5,4,z,1.1,7.6,10,.23)
            m.bar("Iron",(sign*3.1,1.3,z-6),(sign*3.1,1.3,z+6),1.18,8)
        m.wear(sign*2.95,50,10,78,10,9,47+sign)
        m.wear(sign*3.98,44,40,52,10,6,12+sign)


def locker(m):
    b=m.box
    b("Paint",(-2,0,105),(72,93,207),1.4)
    for z in (3,207):
        b("Iron",(-2,0,z),(72,94,6),.85)
    b("Hollow",(33.8,0,105),(.95,90,197))
    for sign in (-1,1):
        y=sign*22.2
        b("Paint",(34.4,y,105),(2.6,43.5,195.5),.64)
        for z in (22,30,38,161,169,177,185):
            b("Hollow",(35.71,y,z),(.34,31,3.6),.14)
            b("Paint",(36.18,y,z+1.19),(1.63,31.8,2.52),.41,-.49)
        b("Iron",(35.73,y,144),(.91,21,10),.28)
        b("Enamel",(36.23,y,144),(.36,18.3,7.6),.12)
        for i in range(3):
            b("Iron",(36.44,y+i-1,144),(.19,.42,3.5))
        for z in (20,103,188):
            m.bar("Iron",(35.55,sign*43.,z-5),(35.55,sign*43.,z+5),1.2,8)
        b("Iron",(35.76,sign*6.7,102),(.84,7.2,30),.33)
        for z in (94,112):
            b("Brass",(36.63,sign*6.7,z),(2.3,3.,2.7),.38)
        b("Brass",(37.11,sign*6.7,103),(1.78,2.68,19),.41)
        m.bolt(36.13,sign*6.7,90,1.35)
        for w,h in ((14,4.4),(4.4,14)):
            b("Enamel",(35.74+(w>h)*.03,sign*24,114),(.23,w,h))
        for z in (10,47,134,198):
            m.wear(35.71,y,z,37,5,4,103+z+sign)
        for x in (-30,25):
            b("Iron",(x,sign*46.5,105),(3,.78,188),.22)


def switch(m):
    b=m.box
    b("Iron",(.72,0,0),(1.44,13,19),.53)
    b("Enamel",(1.54,0,0),(1.18,12.3,18.3),.47)
    b("Brass",(2.22,0,-.8),(.55,8.9,10.6),.23)
    b("Hollow",(2.52,0,-.8),(.53,8.18,9.91),.22)
    b("Enamel",(3.21,0,-.82),(2.,6.96,8.56),.59,.219)
    b("Iron",(4.93,0,-4.15),(.14,4.8,.35))
    for z in (-7.3,7.3):
        for y in (-4.65,4.65):
            m.bolt(2.15,y,z,.54,1,"Iron")
            b("Hollow",(2.4,y,z),(.08,.72,.125))
    m.bar("Brass",(2.06,0,6.67),(2.55,0,6.67),1.36,16,1.24)
    m.bar("Indicator",(2.54,0,6.67),(3.1,0,6.67),1.03,16,.88)


def fixture(m):
    b=m.box
    b("Iron",(0,0,-1.7),(20,90,3.4),.84)
    b("Enamel",(0,0,-3.15),(18.7,88,2.1),.68)
    b("Indicator",(0,0,-5.62),(15.55,82.,4.7),1.89)
    for side in (-1,1):
        b("Iron",(0,42.4*side,-5.1),(19.2,4.05,7.4),.81)
        b("Iron",(side*8.46,0,-6.8),(1.32,84,1.3),.3)
        b("Iron",(side*3.67,0,-9.17),(.84,84,.82),.17)
        for x in (-6,6):
            m.bar("Brass",(x,42.4*side,-8.7),(x,42.4*side,-9.15),.62,6)
    for y in range(-38,39, 19):
        b("Iron",(0,y,-9.43),(17.65,1.21,1.14),.21)
        for side in (-1,1):
            b("Iron",(side*8.28,y,-6.64),(1.15,1.2,5.86),.25)


def preview(name,obj):
    scene=bpy.context.scene
    for mat in obj.data.materials:
        key=mat.name.removeprefix("M_")
        color=(.125,.17,.085) if name=="SM_Locker" and key=="Paint" else COLORS[key]
        node=mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value=(*color,1.)
        if key=="Indicator":
            node.inputs["Emission Color"].default_value=(*color,1.)
            node.inputs["Emission Strength"].default_value=2.
    center=sum((obj.matrix_world@Vector(c) for c in obj.bound_box),Vector())/8.
    radius=max(obj.dimensions)
    relative=Vector((1.95,-.84,.47 if name!="SM_Fixture" else -1.6))
    bpy.ops.object.camera_add(location=center+radius*relative)
    scene.camera=bpy.context.object
    scene.camera.rotation_euler=(-relative).to_track_quat("-Z","Y").to_euler()
    scene.camera.data.type="ORTHO"
    scene.camera.data.ortho_scale=radius*1.35
    scene.camera.data.clip_start=.001
    for pos,power in [((1.8,-1.7,-1.5 if name=="SM_Fixture" else 2.2),125.),
                      ((.2,1.3,1.5),75.)]:
        bpy.ops.object.light_add(type="AREA",location=center+radius*Vector(pos))
        lamp=bpy.context.object
        lamp.data.energy=power*radius*radius
        lamp.data.size=radius*.9
        lamp.rotation_euler=(-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    scene.world=bpy.data.worlds.new("Stage")
    scene.world.color=(.048,.057,.079)
    scene.render.engine="CYCLES"
    scene.cycles.samples=4
    scene.render.resolution_x=scene.render.resolution_y=640
    scene.render.resolution_percentage=100
    scene.render.filepath=str(ROOT.parent/"ghost-previews"/(name+".png"))
    bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    if not bpy.app.background:
        raise RuntimeError("Run as a new, background Blender process.")
    OUT.mkdir(parents=True,exist_ok=True)
    for name,build in [("SM_WardDoor",door),("SM_Locker",locker),
                       ("SM_Switch",switch),("SM_Fixture",fixture)]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.system="METRIC"
        bpy.context.scene.unit_settings.scale_length=.01
        model=Model()
        build(model)
        model.export(name)
